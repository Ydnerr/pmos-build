/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! The page engine of Cheip OS' browser, with Servo: one window that shows the
//! page of the tab the shell has chosen, and does what the shell's bar says.
//! The lines it takes and sends are those of Cheip Web (system/cheip-web), so
//! the shell needs to know nothing of which one runs.
use std::cell::{Cell, RefCell};
use std::collections::HashMap;
use std::error::Error;
use std::path::{Path, PathBuf};
use std::rc::{Rc, Weak};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::Sender;
use std::time::{Duration, Instant};

use content_security_policy::Destination;
use euclid::Scale;
use gleam::gl;
use http::header::{self, HeaderMap, HeaderValue};
use serde_json::{Value, json};
use servo::user_contents::{UserScript, UserStyleSheet};
use servo::{
    ClipboardDelegate, ConsoleLogLevel, CookieSource, CreateNewWebViewRequest, DevicePoint,
    EmbedderControl, EmbedderControlId, EventLoopWaker, FilePicker, ImeEvent, InputEvent,
    InputEventId, InputEventResult, InputMethodType, JSValue, LoadStatus, MediaSessionEvent,
    MediaSessionPlaybackState, NavigationRequest, Opts,
    PixelFormat, RenderingContext, SelectElement, SelectElementOptionOrOptgroup, Servo,
    ServoBuilder, SimpleDialog, StringRequest, Theme, UserContentManager, WebResourceLoad,
    WebResourceResponse, WebView, WebViewBuilder, WebViewDelegate, WebViewId, WindowRenderingContext,
};
use servo_base::generic_channel::GenericCallback;
use smithay_clipboard::Clipboard;
use url::Url;
use winit::dpi::{LogicalSize, PhysicalPosition, PhysicalSize};
use winit::event::{ElementState, Ime, KeyEvent, TouchPhase, WindowEvent};
use winit::event_loop::{ActiveEventLoop, EventLoopProxy};
use winit::keyboard::{Key, ModifiersState, NamedKey};
use winit::platform::wayland::WindowAttributesExtWayland;
use winit::raw_window_handle::{HasDisplayHandle, HasWindowHandle, RawDisplayHandle};
use winit::window::{ImePurpose, Window};

use crate::address::{self, HOME};
use crate::download::{self, Told, Wanted};
use crate::finger::Finger;
use crate::pace::Pace;
use crate::plain::Plain;
use crate::shell::{Heard, Shell};
use crate::tabs::{Tab, Tabs};
use crate::{keys, lite, measure, pace, settings};

/// What reaches the window's thread from the others
pub enum Wake {
    /// Servo has something to do here
    Servo,
    Shell(Heard),
    Download(Told),
    /// The memory report is written (only in tests)
    Measured,
    /// The system wants us to end
    Quit,
}

#[derive(Clone)]
pub struct Waker {
    pub proxy: EventLoopProxy<Wake>,
    /// Called and not heard yet: Servo calls a thousand times a second
    pub called: Arc<AtomicBool>,
}

impl EventLoopWaker for Waker {
    fn clone_box(&self) -> Box<dyn EventLoopWaker> {
        Box::new(self.clone())
    }

    fn wake(&self) {
        if !self.called.swap(true, Ordering::AcqRel) {
            // nobody listens any more once the window is gone
            let _ = self.proxy.send_event(Wake::Servo);
        }
    }
}

/// Something to do in a while
#[derive(Clone, Copy, PartialEq)]
pub enum Alarm {
    /// A finger may be holding a word by now
    Hold,
    /// The selection may be gone
    Selection,
    /// No field wants text any more
    Keyboard,
    /// The field that is typed in may be behind the keyboard
    Field,
    /// A site may never answer, or have nothing to say (204)
    NoAnswer,
    /// Nobody has said where a download goes
    Folder(u64),
}

/// Pages open other pages, and ask for files, only right after a touch
const JUST_NOW: Duration = Duration::from_secs(3);
/// So long the bar shows that something is on its way when no site answers
const SITE: Duration = Duration::from_secs(20);
/// So long the shell has to say where a download goes, then it is Downloads
const ANSWER: Duration = Duration::from_secs(60);

/// What pages count on and Servo does not have
const MISSING: &str = include_str!("missing.js");

/// What Servo writes where it cannot show a file (servoparser/mod.rs)
const NOT_SHOWN: &str = r#"(function () {
  const all = document.body;
  if (!all || all.children.length !== 1 || all.children[0].tagName !== "P") return "";
  const about = /^(Unknown content type|Unable to load font with content type) \(.*\)\.$/;
  if (!about.test(all.textContent)) return "";
  window.stop();
  return "yes";
})()"#;

/// The field that is typed in, back into sight when the keyboard has taken half
/// of the page
const SHOW_FIELD: &str = r#"(function () {
  let field = document.activeElement;
  while (field && field.shadowRoot && field.shadowRoot.activeElement) field = field.shadowRoot.activeElement;
  if (!field || field === document.body) return "";
  const box = field.getBoundingClientRect();
  if (box.top < 0 || box.bottom > innerHeight) field.scrollIntoView({ block: "center" });
  return "";
})()"#;

type Job = Box<dyn FnOnce(&Engine)>;

pub struct Engine {
    this: Weak<Engine>,
    waker: Waker,
    shell: Shell,
    folder: PathBuf,
    /// Commands for tests are taken
    test: bool,

    clipboard: RefCell<Option<Clipboard>>,
    window: Window,
    context: Rc<WindowRenderingContext>,
    /// How often a page that moves by itself is drawn
    pub(crate) pace: Rc<Pace>,
    servo: RefCell<Option<Servo>>,
    rules: RefCell<Option<Rc<UserContentManager>>>,
    hide: Rc<UserStyleSheet>,
    user_agent: String,

    tabs: RefCell<Tabs<WebView>>,
    /// So many pages stay loaded
    live: usize,
    lite: Cell<bool>,
    /// Sites that open without scripts
    plain: Plain,
    frames: RefCell<measure::Frames>,
    /// A page has the whole screen (a video)
    full: Cell<bool>,
    /// Started ahead of time: no page until the browser is opened
    asleep: Cell<bool>,
    ended: Cell<bool>,

    /// The state has changed since the shell was told
    changed: Cell<bool>,
    told: RefCell<Value>,
    saved: RefCell<String>,
    /// What the shell of this phone has a screen for: "choose", "dialog"
    can: RefCell<Vec<String>>,

    last_id: Cell<u64>,
    asking: RefCell<HashMap<u64, Sender<Option<PathBuf>>>>,
    picking: RefCell<Option<(u64, FilePicker)>>,
    choosing: RefCell<Option<(u64, SelectElement)>>,
    dialog: RefCell<Option<(u64, SimpleDialog)>>,
    /// A page whose icon is wanted, and the file for it
    icon_for: RefCell<Option<(WebViewId, PathBuf)>>,

    pub(crate) finger: Cell<Finger>,
    pub(crate) selection: RefCell<String>,
    last_tap: Cell<Option<Instant>>,
    held_keys: Cell<ModifiersState>,
    /// The field that is typed in
    typing: Cell<Option<EmbedderControlId>>,

    alarms: RefCell<Vec<(Instant, Alarm)>>,
    /// Work that has to wait until Servo has returned
    jobs: RefCell<Vec<Job>>,
}

impl Engine {
    pub fn open(
        event_loop: &ActiveEventLoop,
        waker: &Waker,
        shell: Shell,
        folder: PathBuf,
        address: Option<&str>,
    ) -> Result<Rc<Engine>, Box<dyn Error>> {
        let window = event_loop.create_window(
            Window::default_attributes()
                .with_title("Browser")
                // the shell knows its browser by this name
                .with_name("org.cheipos.web", "cheip-servo")
                .with_decorations(false)
                .with_inner_size(LogicalSize::new(360.0, 560.0)),
        )?;
        let pace = Rc::new(Pace::default());
        let context = WindowRenderingContext::new_with_refresh_driver(
            window.display_handle()?,
            window.window_handle()?,
            window.inner_size(),
            pace.clone(),
        )
        .map_err(|e| format!("no window with OpenGL ES 3.0: {e:?}"))?;
        let _ = context.make_current();
        let gl = context.gleam_gl_api();
        eprintln!("GL: {}, {}", gl.get_string(gl::RENDERER), gl.get_string(gl::VERSION));

        // SAFETY: the connection stays open until the program ends
        let clipboard = match window.display_handle()?.as_raw() {
            RawDisplayHandle::Wayland(display) => {
                Some(unsafe { Clipboard::new(display.display.as_ptr()) })
            }
            _ => None,
        };

        let desk = std::env::var_os("CHEIP_WEB_DESK").is_some_and(|v| v == "1");
        let preferences = settings::preferences(desk);
        let user_agent = preferences.user_agent.clone();
        let own = folder.join("servo");
        std::fs::create_dir_all(&own)?;
        let servo = ServoBuilder::default()
            .opts(Opts {
                // cookies, logins and what sites store
                config_dir: Some(own),
                // a page that breaks is a page less, not the browser
                hard_fail: false,
                ..Opts::default()
            })
            .preferences(preferences)
            .event_loop_waker(Box::new(waker.clone()))
            .build();
        servo.setup_logging();
        eprintln!("Servo is up, {}", measure::now());

        let rules = Rc::new(UserContentManager::new(&servo));
        let hide = Rc::new(UserStyleSheet::new(lite::HIDE.into(), Url::parse("about:cheip-lite")?));
        rules.add_stylesheet(hide.clone());
        let look = UserStyleSheet::new(settings::LOOK.into(), Url::parse("about:cheip-look")?);
        rules.add_stylesheet(Rc::new(look));
        rules.add_script(Rc::new(UserScript::new(MISSING.into(), None)));
        let plain = Plain::load(folder.join("plain"));
        plain.tell(&servo, &rules);

        let (memory, _) = measure::of_the_phone();
        let engine = Rc::new_cyclic(|this| Engine {
            this: this.clone(),
            waker: waker.clone(),
            shell,
            test: std::env::var_os("CHEIP_SERVO_TEST").is_some(),
            clipboard: RefCell::new(clipboard),
            window,
            context: Rc::new(context),
            pace,
            servo: RefCell::new(Some(servo)),
            rules: RefCell::new(Some(rules)),
            hide,
            user_agent,
            tabs: RefCell::new(Tabs::load(&folder.join("tabs.json"))),
            folder,
            // a second page is a second of everything: not with 738 MB
            live: if memory < 1024 { 1 } else { 2 },
            lite: Cell::new(true),
            plain,
            frames: RefCell::default(),
            full: Cell::default(),
            asleep: Cell::new(
                address.is_none() && std::env::var_os("CHEIP_WEB_STANDBY").is_some_and(|v| v == "1"),
            ),
            ended: Cell::default(),
            changed: Cell::new(true),
            told: RefCell::default(),
            saved: RefCell::default(),
            can: RefCell::default(),
            last_id: Cell::default(),
            asking: RefCell::default(),
            picking: RefCell::default(),
            choosing: RefCell::default(),
            dialog: RefCell::default(),
            icon_for: RefCell::default(),
            finger: Cell::default(),
            selection: RefCell::default(),
            last_tap: Cell::default(),
            held_keys: Cell::default(),
            typing: Cell::default(),
            alarms: RefCell::default(),
            jobs: RefCell::default(),
        });
        // the window is there at once, a page takes its time
        engine.blank();
        match address {
            Some(address) => engine.new_tab(address),
            None if engine.asleep.get() => {}
            None => {
                let cur = engine.tabs.borrow().cur();
                engine.show_tab(cur);
            }
        }
        Ok(engine)
    }

    fn servo(&self) -> Option<Servo> {
        self.servo.borrow().clone()
    }

    pub(crate) fn scale(&self) -> f32 {
        self.window.scale_factor() as f32
    }

    fn next_id(&self) -> u64 {
        self.last_id.set(self.last_id.get() + 1);
        self.last_id.get()
    }

    /// Do it once Servo has returned: from inside of its calls much of it is
    /// locked
    fn soon(&self, job: impl FnOnce(&Engine) + 'static) {
        self.jobs.borrow_mut().push(Box::new(job));
        self.waker.wake();
    }

    pub(crate) fn wake_after(&self, time: Duration, alarm: Alarm) {
        let mut alarms = self.alarms.borrow_mut();
        alarms.retain(|(_, other)| *other != alarm);
        alarms.push((Instant::now() + time, alarm));
    }

    /// One turn of the loop. Gives the time of the next alarm, or None: end
    pub fn turn(&self) -> Option<Option<Instant>> {
        loop {
            if self.ended.get() {
                return None;
            }
            self.pace.turn();
            if let Some(servo) = self.servo() {
                servo.spin_event_loop();
            }
            let jobs = self.jobs.take();
            let now = Instant::now();
            let due: Vec<Alarm> = {
                let mut alarms = self.alarms.borrow_mut();
                let due = alarms.iter().filter(|(at, _)| *at <= now).map(|(_, a)| *a).collect();
                alarms.retain(|(at, _)| *at > now);
                due
            };
            if jobs.is_empty() && due.is_empty() {
                break;
            }
            jobs.into_iter().for_each(|job| job(self));
            due.into_iter().for_each(|alarm| self.ring(alarm));
        }
        if self.changed.take() {
            self.tell_state();
        }
        Some(self.alarms.borrow().iter().map(|(at, _)| *at).chain(self.pace.next()).min())
    }

    fn ring(&self, alarm: Alarm) {
        match alarm {
            Alarm::Hold => self.held(),
            Alarm::Selection if !self.selection.borrow().is_empty() => {
                self.read_selection(&self.view(), "text");
            }
            Alarm::Selection => {}
            Alarm::Keyboard => self.window.set_ime_allowed(self.typing.get().is_some()),
            Alarm::Field if self.typing.get().is_some() => {
                self.ask_page(&self.view(), SHOW_FIELD.into(), |_, _, _| {});
            }
            Alarm::Field => {}
            Alarm::NoAnswer => {
                let mut tabs = self.tabs.borrow_mut();
                if tabs.current().asked {
                    tabs.current_mut().rest();
                    self.changed.set(true);
                }
            }
            Alarm::Folder(id) => self.answer_folder(id, Some(downloads())),
        }
    }

    pub fn heard(&self, wake: Wake) {
        match wake {
            Wake::Servo => self.waker.called.store(false, Ordering::Release),
            Wake::Shell(Heard::Hello) => self.tell_again(),
            Wake::Shell(Heard::Bye) if !self.shell.listening() => self.nobody_there(),
            Wake::Shell(Heard::Bye) => {}
            Wake::Shell(Heard::Command(command)) => self.command(&command),
            Wake::Download(told) => self.download_told(told),
            Wake::Measured => self.tell(json!({ "measured": measure::now() })),
            Wake::Quit => self.ended.set(true),
        }
    }

    /// End in order: Servo writes the cookies down when it stops, and not before
    pub fn close(&self) {
        self.shell.close();
        self.nobody_there();
        self.save_tabs();
        self.jobs.take();
        drop(self.tabs.borrow_mut().take_all());
        self.clipboard.take();
        self.rules.take();
        // the last of its handles: this waits until all of its threads are done
        self.servo.take();
    }

    // ---- the window ----

    pub fn window_event(&self, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => self.ended.set(true),
            WindowEvent::RedrawRequested => self.paint(),
            WindowEvent::Resized(size) => self.resize(size),
            WindowEvent::ScaleFactorChanged { scale_factor, .. } => {
                if let Some(view) = self.shown() {
                    view.set_hidpi_scale_factor(Scale::new(scale_factor as f32));
                }
            }
            WindowEvent::Focused(focused) => {
                if let Some(view) = self.shown() {
                    view.set_focused(focused);
                }
            }
            WindowEvent::Touch(touch) => {
                let at = DevicePoint::new(touch.location.x as f32, touch.location.y as f32);
                self.touch(touch.phase, touch.id as i32, at);
            }
            WindowEvent::ModifiersChanged(held) => self.held_keys.set(held.state()),
            WindowEvent::KeyboardInput { event, is_synthetic: false, .. } => self.key(&event),
            // the shell's keyboard types words, not letters
            WindowEvent::Ime(Ime::Commit(text)) => self.type_text(text),
            _ => {}
        }
    }

    fn paint(&self) {
        let Some(view) = self.shown() else {
            return self.blank();
        };
        let began = Instant::now();
        view.paint();
        let painted = Instant::now();
        // the next one when the shell has shown this one: out of sight nothing
        // is drawn at all
        self.window.pre_present_notify();
        self.context.present();
        self.pace.drew(began.elapsed());
        self.frames.borrow_mut().add(began, painted);
    }

    fn blank(&self) {
        let _ = self.context.make_current();
        self.context.prepare_for_rendering();
        let gl = self.context.gleam_gl_api();
        gl.clear_color(1.0, 1.0, 1.0, 1.0);
        gl.clear(gl::COLOR_BUFFER_BIT);
        self.window.pre_present_notify();
        self.context.present();
    }

    fn resize(&self, size: PhysicalSize<u32>) {
        match self.shown() {
            Some(view) => view.resize(size),
            None => self.context.resize(size),
        }
        self.window.request_redraw();
        // the keyboard has opened, most likely
        if self.typing.get().is_some() {
            self.wake_after(Duration::from_millis(300), Alarm::Field);
        }
    }

    fn key(&self, event: &KeyEvent) {
        self.pace.touched();
        let held = self.held_keys.get();
        let alt = held.alt_key() && !held.control_key();
        match event.logical_key {
            Key::Named(NamedKey::ArrowLeft) if alt => self.on_press(event, Engine::back),
            Key::Named(NamedKey::ArrowRight) if alt => self.on_press(event, Engine::forward),
            Key::Named(NamedKey::BrowserBack) => self.on_press(event, Engine::back),
            Key::Named(NamedKey::BrowserForward) => self.on_press(event, Engine::forward),
            Key::Named(NamedKey::BrowserRefresh | NamedKey::F5) => self.on_press(event, Engine::reload),
            _ => {
                self.tapped();
                self.view().notify_input_event(InputEvent::Keyboard(keys::for_servo(event, held)));
            }
        }
    }

    fn on_press(&self, event: &KeyEvent, what: fn(&Engine)) {
        if event.state == ElementState::Pressed {
            what(self);
        }
    }

    fn type_text(&self, text: String) {
        self.tapped();
        self.pace.touched();
        self.view().notify_input_event(InputEvent::Ime(ImeEvent::Commit(text)));
    }

    /// The user is doing something: what a page does next may be their wish
    pub(crate) fn tapped(&self) {
        self.last_tap.set(Some(Instant::now()));
    }

    fn just_tapped(&self) -> bool {
        self.last_tap.get().is_some_and(|at| at.elapsed() < JUST_NOW)
    }

    // ---- pages and tabs ----

    /// The page on screen, if it is loaded
    fn shown(&self) -> Option<WebView> {
        self.tabs.borrow().current().view.clone()
    }

    /// The page on screen: loaded now if it is not
    pub(crate) fn view(&self) -> WebView {
        if let Some(view) = self.shown() {
            return view;
        }
        let address = self.tabs.borrow().current().address.clone();
        let url = Url::parse(&address).unwrap_or_else(|_| address::from_typed("", self.lite.get()));
        let servo = self.servo().expect("a page while the browser ends");
        let view = self.prepare(WebViewBuilder::new(&servo, self.context.clone()).url(url)).build();
        view.notify_theme_change(Theme::Dark);
        let mut tabs = self.tabs.borrow_mut();
        let tab = tabs.current_mut();
        tab.view = Some(view.clone());
        tab.ask();
        let old = tabs.let_go(self.live);
        drop(tabs);
        drop(old);
        self.wake_after(SITE, Alarm::NoAnswer);
        view
    }

    fn prepare(&self, builder: WebViewBuilder) -> WebViewBuilder {
        let this = self.this.upgrade().expect("an engine that is there");
        let builder = builder.delegate(this.clone()).clipboard_delegate(this);
        let builder = builder.hidpi_scale_factor(Scale::new(self.scale()));
        match self.rules.borrow().clone() {
            Some(rules) => builder.user_content_manager(rules),
            None => builder,
        }
    }

    fn show_tab(&self, at: usize) {
        let hidden = self.tabs.borrow_mut().select(at);
        self.typing.set(None);
        self.wake_after(Duration::ZERO, Alarm::Keyboard);
        self.finger.take();
        self.selected("");
        self.full.set(false);
        let view = self.view();
        for other in hidden.iter().filter(|other| **other != view) {
            other.set_focused(false);
            other.hide();
        }
        view.show();
        view.set_focused(true);
        self.window.request_redraw();
        self.changed.set(true);
    }

    fn new_tab(&self, typed: &str) {
        let url = address::from_typed(typed, self.lite.get());
        let at = self.tabs.borrow_mut().open(Tab::new(url.as_str()));
        self.show_tab(at);
    }

    fn close_tab(&self, at: usize) {
        let closed = self.tabs.borrow_mut().close(at);
        if let Some((page, next)) = closed {
            drop(page);
            self.show_tab(next);
        }
    }

    fn go(&self, typed: &str) {
        let url = address::from_typed(typed, self.lite.get());
        if address::is_file(&url) {
            return self.download(url, true);
        }
        self.load(url);
    }

    fn load(&self, url: Url) {
        let shown = self.shown();
        let mut tabs = self.tabs.borrow_mut();
        let tab = tabs.current_mut();
        match shown {
            Some(view) => {
                if !view.url().is_some_and(|now| same_page(&now, &url)) {
                    tab.going = Some(url.to_string());
                    tab.ask();
                    self.wake_after(SITE, Alarm::NoAnswer);
                }
                drop(tabs);
                view.load(url);
            }
            None => {
                (tab.address, tab.title) = (url.into(), String::new());
                let at = tabs.cur();
                drop(tabs);
                self.show_tab(at);
            }
        }
    }

    fn back(&self) {
        let view = self.view();
        if self.full.get() {
            view.exit_fullscreen();
        } else if view.can_go_back() {
            view.go_back(1);
        }
    }

    fn forward(&self) {
        let view = self.view();
        if view.can_go_forward() {
            view.go_forward(1);
        }
    }

    fn reload(&self) {
        let view = self.view();
        view.reload();
        self.with_tab(&view, Tab::ask);
        self.wake_after(SITE, Alarm::NoAnswer);
    }

    fn stop(&self) {
        let view = self.view();
        self.ask_page(&view, "window.stop()".into(), |_, _, _| {});
        self.with_tab(&view, Tab::rest);
    }

    /// The pages of the site on screen, with their scripts or without
    fn set_scripts(&self, run: bool) {
        let site = site_of(&self.tabs.borrow().current().address).unwrap_or_default();
        if !self.plain.set(&site, !run) {
            return;
        }
        if let (Some(servo), Some(rules)) = (self.servo(), &*self.rules.borrow()) {
            self.plain.tell(&servo, rules);
        }
        self.reload();
    }

    fn set_lite(&self, on: bool) {
        if self.lite.replace(on) == on {
            return;
        }
        if let Some(rules) = &*self.rules.borrow() {
            match on {
                true => rules.add_stylesheet(self.hide.clone()),
                false => rules.remove_stylesheet(self.hide.clone()),
            }
        }
        self.reload();
    }

    /// Run a script in a page and go on with the text it gives, if the page is
    /// still there by then
    pub(crate) fn ask_page(
        &self,
        view: &WebView,
        script: String,
        then: impl FnOnce(&Engine, &WebView, String) + 'static,
    ) {
        let (this, id) = (self.this.clone(), view.id());
        view.evaluate_javascript(script, move |given| {
            let Some(engine) = this.upgrade() else { return };
            let text = match given {
                Ok(JSValue::String(text)) => text,
                Ok(_) => String::new(),
                Err(e) => return eprintln!("a script of ours: {e:?}"),
            };
            engine.soon(move |engine| {
                let view = engine.tabs.borrow().find(|view| view.id() == id);
                if let Some(view) = view {
                    then(engine, &view, text);
                }
            });
        });
    }

    // ---- the shell ----

    pub(crate) fn tell(&self, message: Value) {
        self.shell.send(&message);
    }

    fn tell_again(&self) {
        self.told.take();
        self.changed.set(true);
    }

    fn state(&self) -> Value {
        let tabs = self.tabs.borrow();
        let tab = tabs.current();
        let url = tab.going.as_ref().unwrap_or(&tab.address);
        let page = tab.view.as_ref();
        json!({
            "url": url,
            "title": if tab.going.is_some() { "" } else { tab.title.as_str() },
            "progress": tab.progress,
            "loading": tab.loading,
            "can_back": page.is_some_and(WebView::can_go_back),
            "can_forward": page.is_some_and(WebView::can_go_forward),
            "secure": url.starts_with("https://"),
            "tabs": tabs.rows(),
            "cur": tabs.cur(),
            "lite": self.lite.get(),
            // of this site; null where there is none
            "scripts": site_of(url).map(|site| !self.plain.holds(&site)),
            "full": self.full.get(),
        })
    }

    fn tell_state(&self) {
        let state = self.state();
        if *self.told.borrow() != state {
            self.tell(json!({ "state": state }));
            self.told.replace(state);
        }
        // not while a page is loading: fewer writes
        if !self.tabs.borrow().current().loading {
            self.save_tabs();
        }
    }

    fn save_tabs(&self) {
        let tabs = self.tabs.borrow();
        let now = format!("{} {:?}", tabs.cur(), tabs.rows());
        if *self.saved.borrow() != now {
            match tabs.save(&self.folder.join("tabs.json")) {
                Ok(()) => drop(self.saved.replace(now)),
                Err(e) => eprintln!("tabs.json: {e}"),
            }
        }
    }

    fn command(&self, m: &Value) {
        let has = |name: &str| m.get(name).is_some();
        let text = |name: &str| m[name].as_str().unwrap_or_default();
        let number = |name: &str| m[name].as_u64().map_or(usize::MAX, |n| n as usize);
        if has("can") {
            // what this shell is like: nothing to do for it
            let can = m["can"].as_array().into_iter().flatten();
            let can = can.filter_map(|c| c.as_str().map(str::to_owned));
            self.can.replace(can.collect());
            return;
        }
        if self.asleep.replace(false) && !["go", "new_tab", "select"].into_iter().any(has) {
            let cur = self.tabs.borrow().cur();
            self.show_tab(cur);
        }
        // the shell is waiting for an answer, even if nothing has changed
        self.tell_again();
        if has("go") {
            self.go(text("go"));
        } else if has("back") {
            self.back();
        } else if has("forward") {
            self.forward();
        } else if has("reload") {
            self.reload();
        } else if has("stop") {
            self.stop();
        } else if has("new_tab") {
            self.new_tab(text("new_tab"));
        } else if has("select") {
            self.show_tab(number("select"));
        } else if has("close") {
            self.close_tab(number("close"));
        } else if has("lite") {
            self.set_lite(m["lite"].as_bool().unwrap_or(true));
        } else if has("scripts") {
            self.set_scripts(m["scripts"].as_bool().unwrap_or(true));
        } else if has("copy") {
            self.copy_selection();
        } else if has("select_all") {
            self.read_selection(&self.view(), "all");
        } else if has("unselect") {
            self.read_selection(&self.view(), "none");
        } else if has("picked") {
            self.answer_picked(&m["picked"]);
        } else if has("dest") {
            self.answer_dest(&m["dest"]);
        } else if has("chosen") {
            self.answer_chosen(&m["chosen"]);
        } else if has("answered") {
            self.answer_dialog(&m["answered"]);
        } else if has("save_icon") {
            self.save_icon(Path::new(text("save_icon")));
        } else if has("frames") {
            // for tools/servo-hp.sh: how smooth it is on this phone
            let frames = self.frames.take();
            self.tell(json!({ "frames": frames.report() }));
        } else if self.test {
            self.test_command(m);
        }
    }

    /// The shell is gone: what it was asked is answered with a no
    fn nobody_there(&self) {
        self.picking.take();
        self.choosing.take();
        self.dialog.take();
        for (_, answer) in self.asking.take() {
            let _ = answer.send(Some(downloads()));
        }
    }

    // ---- files up ----

    fn answer_picked(&self, m: &Value) {
        let mut picking = self.picking.borrow_mut();
        let Some((_, mut picker)) = picking.take_if(|(id, _)| m["id"].as_u64() == Some(*id)) else {
            return;
        };
        let files = m["files"].as_array().into_iter().flatten();
        let files: Vec<PathBuf> = files.filter_map(|f| Some(f.as_str()?.into())).collect();
        let files: Vec<PathBuf> = files.into_iter().filter(|f| f.is_file()).collect();
        if files.is_empty() {
            picker.dismiss();
        } else {
            picker.select(&files);
            picker.submit();
        }
    }

    // ---- files down ----

    fn download(&self, url: Url, guessed: bool) {
        let id = self.next_id();
        let from = self.shown().and_then(|view| view.url());
        let proxy = self.waker.proxy.clone();
        let user_agent = self.user_agent.clone();
        download::start(Wanted { id, url, from, user_agent, guessed }, move |told| {
            let _ = proxy.send_event(Wake::Download(told));
        });
    }

    fn download_told(&self, told: Told) {
        match told {
            Told::Cookies(url, answer) => {
                let cookies = self.servo().map(|servo| {
                    let all = servo.site_data_manager().cookies_for_url(url, CookieSource::HTTP);
                    let all = all.iter().map(|c| format!("{}={}", c.name(), c.value()));
                    all.collect::<Vec<_>>().join("; ")
                });
                let _ = answer.send(cookies.unwrap_or_default());
            }
            Told::Where(id, name, answer) => {
                if !self.shell.listening() {
                    let _ = answer.send(Some(downloads()));
                    return;
                }
                self.asking.borrow_mut().insert(id, answer);
                self.tell(json!({ "ask_dest": { "id": id, "name": name } }));
                self.wake_after(ANSWER, Alarm::Folder(id));
            }
            Told::Page(url) => self.load(url),
            Told::Started { id, name } => {
                self.tell(json!({ "download": { "id": id, "name": name, "done": false } }));
            }
            Told::Progress { id, name, part, bytes } => {
                self.tell(json!({ "download": { "id": id, "name": name, "progress": part, "bytes": bytes } }));
            }
            Told::Done { id, path } => {
                let name = path.file_name().unwrap_or_default().to_string_lossy();
                let path = path.to_string_lossy();
                self.tell(json!({ "download": { "id": id, "name": name, "path": path, "done": true } }));
            }
            Told::Failed { id, why } => {
                let why: String = why.chars().take(80).collect();
                self.tell(json!({ "download": { "id": id, "name": "", "failed": why } }));
            }
        }
    }

    fn answer_dest(&self, m: &Value) {
        let Some(id) = m["id"].as_u64() else { return };
        // only into the user's own folders. No folder: they closed the picker
        let folder = m["folder"].as_str().and_then(|f| std::fs::canonicalize(f).ok());
        let home = std::env::var_os("HOME").and_then(|h| std::fs::canonicalize(h).ok());
        let folder = folder.filter(|f| home.is_some_and(|home| f.starts_with(home)));
        self.answer_folder(id, folder);
    }

    fn answer_folder(&self, id: u64, folder: Option<PathBuf>) {
        if let Some(answer) = self.asking.borrow_mut().remove(&id) {
            let _ = answer.send(folder);
        }
    }

    /// The page turned out to be a file that Servo has no picture of: keep it,
    /// and go back to where it was asked for
    fn is_no_page(&self, view: &WebView) {
        let Some(url) = view.url() else { return };
        self.download(url, false);
        if view.can_go_back() {
            view.go_back(1);
            return;
        }
        let (at, tabs) = (self.tabs.borrow().position(view), self.tabs.borrow().len());
        match at {
            Some(at) if tabs > 1 => self.close_tab(at),
            _ => view.load(address::from_typed(HOME, true)),
        }
    }

    // ---- choices and questions of a page ----

    fn shell_can(&self, what: &str) -> bool {
        self.shell.listening() && self.can.borrow().iter().any(|can| can == what)
    }

    /// The choices of a `<select>`, with the number Servo knows each by
    fn choices(select: &SelectElement) -> Vec<(usize, Value)> {
        let chosen = select.selected_options();
        let mut all = Vec::new();
        let mut add = |option: &servo::SelectElementOption, group: &str| {
            let on = chosen.contains(&option.id);
            let label = option.label.trim();
            all.push((option.id, json!({ "label": label, "on": on, "off": option.is_disabled, "group": group })));
        };
        for option in select.options() {
            match option {
                SelectElementOptionOrOptgroup::Option(option) => add(option, ""),
                SelectElementOptionOrOptgroup::Optgroup { label, options } => {
                    options.iter().for_each(|option| add(option, label));
                }
            }
        }
        all
    }

    fn choose(&self, select: SelectElement) {
        if !self.shell_can("choose") {
            // it keeps what it has
            return;
        }
        let id = self.next_id();
        let choices: Vec<Value> = Self::choices(&select).into_iter().map(|(_, c)| c).collect();
        let multiple = select.allow_select_multiple();
        self.choosing.replace(Some((id, select)));
        self.tell(json!({ "choose": { "id": id, "multiple": multiple, "options": choices } }));
    }

    fn answer_chosen(&self, m: &Value) {
        let mut choosing = self.choosing.borrow_mut();
        let Some((_, mut select)) = choosing.take_if(|(id, _)| m["id"].as_u64() == Some(*id)) else {
            return;
        };
        let Some(picked) = m["options"].as_array() else {
            return;
        };
        let choices = Self::choices(&select);
        let picked = picked.iter().filter_map(|i| choices.get(i.as_u64()? as usize));
        let picked = picked.map(|(id, _)| *id).collect();
        select.select(picked);
        select.submit();
    }

    fn ask(&self, dialog: SimpleDialog) {
        if !self.shell_can("dialog") {
            // an alert is read, everything else is a no
            return;
        }
        let (kind, value) = match &dialog {
            SimpleDialog::Alert(_) => ("alert", String::new()),
            SimpleDialog::Confirm(_) => ("confirm", String::new()),
            SimpleDialog::Prompt(prompt) => ("prompt", prompt.current_value().to_owned()),
        };
        let text: String = dialog.message().chars().take(2000).collect();
        let site = self.shown().and_then(|view| Some(view.url()?.host_str()?.to_owned()));
        let id = self.next_id();
        self.dialog.replace(Some((id, dialog)));
        self.tell(json!({ "dialog": { "id": id, "kind": kind, "text": text, "value": value, "site": site } }));
    }

    fn answer_dialog(&self, m: &Value) {
        let mut dialog = self.dialog.borrow_mut();
        let Some((_, mut dialog)) = dialog.take_if(|(id, _)| m["id"].as_u64() == Some(*id)) else {
            return;
        };
        if let (SimpleDialog::Prompt(prompt), Some(value)) = (&mut dialog, m["value"].as_str()) {
            prompt.set_current_value(value);
        }
        match m["ok"].as_bool() {
            Some(true) => dialog.confirm(),
            _ => dialog.dismiss(),
        }
    }

    // ---- small things ----

    /// The icon of the page as a PNG, for the home screen. It comes some time
    /// after the page, and is saved then if it is not there yet
    fn save_icon(&self, path: &Path) {
        let view = self.view();
        let saved = view.favicon().map(|icon| {
            write_icon(icon.format, (icon.width, icon.height), icon.data(), path)
        });
        match saved {
            Some(Ok(())) => {}
            Some(Err(e)) => eprintln!("the icon of the page: {e}"),
            None => drop(self.icon_for.replace(Some((view.id(), path.into())))),
        }
    }

    pub(crate) fn copy(&self, text: String) {
        if let Some(clipboard) = &*self.clipboard.borrow() {
            clipboard.store(text);
        }
    }

    /// Commands only tests give (CHEIP_SERVO_TEST=1)
    fn test_command(&self, m: &Value) {
        let view = self.view();
        if let Some(script) = m["js"].as_str() {
            self.ask_page(&view, format!("String({script})"), |engine, _, text| {
                engine.tell(json!({ "js": text }));
            });
        } else if let Some(finger) = m["finger"].as_array() {
            let number = |i: usize| finger.get(i).and_then(Value::as_f64).unwrap_or_default() as f32;
            let at = DevicePoint::new(number(1) * self.scale(), number(2) * self.scale());
            let phase = match finger.first().and_then(Value::as_str) {
                Some("down") => TouchPhase::Started,
                Some("move") => TouchPhase::Moved,
                _ => TouchPhase::Ended,
            };
            self.touch(phase, number(3) as i32, at);
        } else if let Some(text) = m["type"].as_str() {
            self.type_text(text.into());
        } else if let Some(path) = m["shot"].as_str().map(PathBuf::from) {
            let this = self.this.clone();
            view.take_screenshot(None, move |picture| {
                let saved = match picture {
                    Ok(picture) => picture.save(&path).map_err(|e| e.to_string()),
                    Err(e) => Err(format!("{e:?}")),
                };
                if let Some(engine) = this.upgrade() {
                    engine.tell(json!({ "shot": saved.err() }));
                }
            });
        } else if m.get("measure").is_some() {
            let proxy = self.waker.proxy.clone();
            let print = move |report| {
                if let Ok(report) = report {
                    measure::print(&report);
                }
                let _ = proxy.send_event(Wake::Measured);
            };
            match (GenericCallback::new(print), self.servo()) {
                (Ok(callback), Some(servo)) => servo.create_memory_report(callback),
                _ => self.heard(Wake::Measured),
            }
        }
    }

    fn with_tab(&self, view: &WebView, change: impl FnOnce(&mut Tab<WebView>)) {
        if let Some(tab) = self.tabs.borrow_mut().of(view) {
            change(tab);
            self.changed.set(true);
        }
    }

    fn is_shown(&self, view: &WebView) -> bool {
        self.tabs.borrow().current().view.as_ref() == Some(view)
    }
}

/// Only another place on the page that is there: nothing is loaded for it
fn same_page(now: &Url, next: &Url) -> bool {
    let bare = |url: &Url| {
        let mut url = url.clone();
        url.set_fragment(None);
        url
    };
    next.fragment().is_some() && bare(now) == bare(next)
}

/// The site an address is on, where it is one of the web
fn site_of(address: &str) -> Option<String> {
    let url = Url::parse(address).ok()?;
    let host = url.host_str().filter(|_| matches!(url.scheme(), "http" | "https"))?;
    Some(host.to_owned())
}

fn downloads() -> PathBuf {
    Path::new(&std::env::var_os("HOME").unwrap_or_else(|| "/tmp".into())).join("Downloads")
}

impl WebViewDelegate for Engine {
    fn notify_new_frame_ready(&self, view: WebView) {
        if self.is_shown(&view) {
            self.window.request_redraw();
        }
    }

    fn notify_url_changed(&self, view: WebView, url: Url) {
        self.with_tab(&view, |tab| (tab.address, tab.going) = (url.into(), None));
        if self.is_shown(&view) {
            self.selected("");
        }
    }

    fn notify_history_changed(&self, _: WebView, _: Vec<Url>, _: usize) {
        self.changed.set(true);
    }

    fn notify_page_title_changed(&self, view: WebView, title: Option<String>) {
        self.with_tab(&view, |tab| tab.title = title.unwrap_or_default());
    }

    fn notify_load_status_changed(&self, view: WebView, status: LoadStatus) {
        self.with_tab(&view, |tab| match status {
            LoadStatus::Started => (tab.asked, tab.loading, tab.progress) = (false, true, 0.2),
            LoadStatus::HeadParsed => (tab.asked, tab.loading, tab.progress) = (false, true, 0.5),
            LoadStatus::Complete | LoadStatus::Stopped => tab.rest(),
        });
        pace::pages_go_last();
        match status {
            LoadStatus::Started => {
                self.pace.plays.set(false);
                self.icon_for.take();
                self.remember_pages();
                // what was touched was the page before this one
                if self.is_shown(&view) {
                    self.last_tap.set(None);
                }
            }
            LoadStatus::HeadParsed => self.ask_page(&view, NOT_SHOWN.into(), |engine, view, no_page| {
                if !no_page.is_empty() {
                    engine.is_no_page(view);
                }
            }),
            _ => {}
        }
    }

    fn notify_media_session_event(&self, _: WebView, event: MediaSessionEvent) {
        if let MediaSessionEvent::PlaybackStateChange(state) = event {
            self.pace.plays.set(matches!(state, MediaSessionPlaybackState::Playing));
        }
    }

    fn notify_fullscreen_state_changed(&self, view: WebView, full: bool) {
        if self.is_shown(&view) {
            self.full.set(full);
            self.changed.set(true);
        }
    }

    fn notify_closed(&self, view: WebView) {
        self.soon(move |engine| {
            let at = engine.tabs.borrow().position(&view);
            if let Some(at) = at {
                engine.close_tab(at);
            }
        });
    }

    fn notify_favicon_changed(&self, view: WebView) {
        let wanted = self.icon_for.borrow_mut().take_if(|(page, _)| *page == view.id());
        if let Some((_, path)) = wanted {
            self.soon(move |engine| engine.save_icon(&path));
        }
    }

    fn notify_crashed(&self, view: WebView, reason: String, _: Option<String>) {
        eprintln!("a page broke: {reason}");
        self.with_tab(&view, Tab::rest);
    }

    fn notify_input_event_handled(&self, view: WebView, event: InputEventId, result: InputEventResult) {
        self.event_done(&view, event, result);
    }

    fn request_navigation(&self, view: WebView, request: NavigationRequest) {
        // a frame in the page may go somewhere too, and is not told apart here.
        // It does so by itself
        if !self.just_tapped() {
            return;
        }
        if address::is_file(&request.url) {
            let url = request.url.clone();
            request.deny();
            return self.download(url, true);
        }
        self.with_tab(&view, Tab::ask);
        self.wake_after(SITE, Alarm::NoAnswer);
    }

    fn request_create_new(&self, _: WebView, request: CreateNewWebViewRequest) {
        if !self.just_tapped() {
            return eprintln!("a page wanted to open a window by itself");
        }
        let view = self.prepare(request.builder(self.context.clone())).build();
        let at = self.tabs.borrow_mut().open(Tab::opened(view));
        self.soon(move |engine| {
            engine.show_tab(at);
            // the page that opened it has to stay until it has gone somewhere
            let old = engine.tabs.borrow_mut().let_go(engine.live.max(2));
            drop(old);
        });
    }

    fn load_web_resource(&self, view: WebView, load: WebResourceLoad) {
        let request = load.request();
        if request.is_for_main_frame {
            return;
        }
        let host = request.url.host_str().unwrap_or_default();
        let page = view.url();
        let page = page.as_ref().and_then(Url::host_str).unwrap_or_default();
        // (a page without scripts asks for them all the same, ahead of time or in a frame)
        let unwanted = request.destination.is_script_like() && self.plain.holds(page);
        if unwanted || self.lite.get() && lite::blocked(host, page) {
            let nothing = WebResourceResponse::new(request.url.clone().into_url());
            // a page waits for its frames for ever: these get an empty one
            if matches!(request.destination, Destination::Frame | Destination::IFrame) {
                let html = (header::CONTENT_TYPE, HeaderValue::from_static("text/html"));
                return load.intercept(nothing.headers(HeaderMap::from_iter([html]))).finish();
            }
            return load.intercept(nothing).cancel();
        }
        // each thing the page asks for is a little further along
        self.with_tab(&view, |tab| {
            if tab.loading {
                tab.progress += (0.9 - tab.progress).max(0.0) * 0.04;
            }
        });
    }

    fn show_embedder_control(&self, _: WebView, control: EmbedderControl) {
        match control {
            EmbedderControl::InputMethod(field) => {
                self.typing.set(Some(field.id()));
                let purpose = match field.input_method_type() {
                    InputMethodType::Password => ImePurpose::Password,
                    _ => ImePurpose::Normal,
                };
                self.window.set_ime_purpose(purpose);
                let place = field.position();
                self.window.set_ime_cursor_area(
                    PhysicalPosition::new(place.min.x, place.min.y),
                    PhysicalSize::new(place.width(), place.height()),
                );
                self.window.set_ime_allowed(true);
            }
            EmbedderControl::FilePicker(picker) => {
                if self.shell.listening() && !picker.select_directory() {
                    let (id, multiple) = (self.next_id(), picker.allow_select_multiple());
                    self.picking.replace(Some((id, picker)));
                    self.tell(json!({ "pick": { "id": id, "multiple": multiple } }));
                }
            }
            EmbedderControl::SelectElement(select) => self.choose(select),
            EmbedderControl::SimpleDialog(dialog) => self.ask(dialog),
            // a menu for a mouse, colors, tooltips: not here
            _ => {}
        }
    }

    fn hide_embedder_control(&self, _: WebView, id: EmbedderControlId) {
        if self.typing.get() == Some(id) {
            self.typing.set(None);
            // from one field to the next the keyboard stays
            self.wake_after(Duration::from_millis(80), Alarm::Keyboard);
        }
        let gone = self.choosing.borrow_mut().take_if(|(_, select)| select.id() == id);
        if let Some((id, select)) = gone {
            drop(select);
            self.tell(json!({ "choose": { "id": id, "gone": true } }));
        }
    }

    fn show_console_message(&self, _: WebView, level: ConsoleLogLevel, message: String) {
        if self.test {
            eprintln!("console {level:?}: {}", message.chars().take(300).collect::<String>());
        }
    }
}

impl Engine {
    /// How many pages stay whole behind the back button: one, and none when
    /// memory is short. The others load again
    fn remember_pages(&self) {
        let (_, left) = measure::of_the_phone();
        if let Some(servo) = self.servo() {
            settings::keep_pages(&servo, if left > 350 { 1 } else { 0 });
        }
    }
}

/// "Copy" on a page goes to the shell's clipboard. The other way a page gets
/// nothing: pasting is the keyboard's, and a page that asks by itself has no
/// business with what was copied elsewhere
impl ClipboardDelegate for Engine {
    fn clear(&self, _: WebView) {}

    fn get_text(&self, _: WebView, request: StringRequest) {
        request.failure("Not allowed".into());
    }

    fn set_text(&self, _: WebView, text: String) {
        self.copy(text);
    }
}

fn write_icon(format: PixelFormat, size: (u32, u32), bytes: &[u8], path: &Path) -> Result<(), Box<dyn Error>> {
    let rgba: Vec<u8> = match format {
        PixelFormat::RGBA8 => bytes.to_vec(),
        PixelFormat::BGRA8 => bytes.chunks_exact(4).flat_map(|p| [p[2], p[1], p[0], p[3]]).collect(),
        PixelFormat::RGB8 => bytes.chunks_exact(3).flat_map(|p| [p[0], p[1], p[2], 255]).collect(),
        PixelFormat::KA8 => bytes.chunks_exact(2).flat_map(|p| [p[0], p[0], p[0], p[1]]).collect(),
        PixelFormat::K8 => bytes.iter().flat_map(|p| [*p, *p, *p, 255]).collect(),
    };
    let picture = image::RgbaImage::from_raw(size.0, size.1, rgba).ok_or("it is broken")?;
    if let Some(folder) = path.parent() {
        std::fs::create_dir_all(folder)?;
    }
    picture.save(path)?;
    Ok(())
}
