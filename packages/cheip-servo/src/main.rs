/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! One page, drawn by Servo in a window of its own, for Cheip OS.
//!
//! The first step of the port: does Servo build for musl, does it open a
//! GLES 3.0 window, does it draw, and what does that cost in time and memory.
//! It began as Servo's own example, components/servo/examples/winit_minimal.rs.
//!
//!   cheip-servo URL
//!   CHEIP_SERVO_SHOT=page.png cheip-servo URL   a picture of the page once it
//!                                               is complete, and then it ends
//!   CHEIP_SERVO_WAIT=10     seconds between complete and the picture
//!   CHEIP_SERVO_REPORT=1    what the memory is used for, before the picture
//!   CHEIP_SERVO_PREFS="layout_threads=1|user_agent=..."   Servo's settings
use std::cell::{Cell, RefCell};
use std::error::Error;
use std::path::PathBuf;
use std::rc::Rc;
use std::time::Instant;

use euclid::Scale;
use gleam::gl;
use servo::profile_traits::mem::{MemoryReportResult, ReportKind};
use servo::{
    ConsoleLogLevel, DevicePoint, EventLoopWaker, InputEvent, LoadStatus, PrefValue, Preferences,
    RenderingContext, Servo, ServoBuilder, TouchEvent, TouchEventType, TouchId, TouchPointerType,
    UserAgentPlatform, WebView, WebViewBuilder, WebViewDelegate, WindowRenderingContext,
};
// jemalloc: musl's own allocator is slow with as many threads as Servo has
use servo_allocator as _;
use servo_base::generic_channel::GenericCallback;
use url::Url;
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{TouchPhase, WindowEvent};
use winit::event_loop::{ActiveEventLoop, EventLoop, EventLoopProxy};
use winit::platform::wayland::WindowAttributesExtWayland;
use winit::raw_window_handle::{HasDisplayHandle, HasWindowHandle};
use winit::window::{Window, WindowId};

/// jemalloc for a small memory: two arenas and not four for every core, and what
/// is freed goes back to the system at once
#[unsafe(export_name = "_rjem_malloc_conf")]
pub static MALLOC_CONF: &[u8; 45] = b"narenas:2,dirty_decay_ms:0,muzzy_decay_ms:0\0\0";

#[derive(Debug)]
enum Wake {
    /// Servo has something to do on this thread
    Servo,
    /// the page has had its time after it was complete
    Waited,
    /// the memory report is there
    Reported,
}

#[derive(Clone)]
struct Waker(EventLoopProxy<Wake>);

impl EventLoopWaker for Waker {
    fn clone_box(&self) -> Box<dyn EventLoopWaker> {
        Box::new(self.clone())
    }

    fn wake(&self) {
        // the window is closing when nobody listens any more
        let _ = self.0.send_event(Wake::Servo);
    }
}

struct Page {
    window: Window,
    servo: Servo,
    context: Rc<WindowRenderingContext>,
    view: RefCell<Option<WebView>>,
    began: Instant,
    frames: Cell<u32>,
    waker: Waker,
    shot: Option<PathBuf>,
    /// the picture was asked for
    asked: Cell<bool>,
    /// and this is how it went
    ended: Rc<Cell<Option<bool>>>,
}

impl Page {
    fn open(
        event_loop: &ActiveEventLoop,
        waker: &Waker,
        url: Url,
        began: Instant,
    ) -> Result<Rc<Self>, Box<dyn Error>> {
        let window = event_loop.create_window(
            Window::default_attributes()
                .with_title("Servo")
                .with_name("org.cheipos.servo", "cheip-servo")
                .with_inner_size(LogicalSize::new(360.0, 612.0)),
        )?;
        let context = WindowRenderingContext::new(
            window.display_handle()?,
            window.window_handle()?,
            window.inner_size(),
        )
        .map_err(|e| format!("no window with GLES 3.0: {e:?}"))?;
        let context = Rc::new(context);
        let _ = context.make_current();
        let api = context.gleam_gl_api();
        say(
            began,
            &format!(
                "GL: {}, {}",
                api.get_string(gl::RENDERER),
                api.get_string(gl::VERSION)
            ),
        );

        let servo = ServoBuilder::default()
            .preferences(settings())
            .event_loop_waker(Box::new(waker.clone()))
            .build();
        servo.setup_logging();
        say(began, &format!("Servo is up, {}", memory()));

        let scale = window.scale_factor() as f32;
        let page = Rc::new(Page {
            window,
            servo,
            context,
            view: RefCell::new(None),
            began,
            frames: Cell::new(0),
            waker: waker.clone(),
            shot: std::env::var_os("CHEIP_SERVO_SHOT").map(PathBuf::from),
            asked: Cell::new(false),
            ended: Rc::new(Cell::new(None)),
        });
        let view = WebViewBuilder::new(&page.servo, page.context.clone())
            .url(url)
            .hidpi_scale_factor(Scale::new(scale))
            .delegate(page.clone())
            .build();
        *page.view.borrow_mut() = Some(view);
        Ok(page)
    }

    fn say(&self, what: &str) {
        say(self.began, what);
    }

    /// A finger, as Servo wants it: it scrolls and clicks from these by itself
    fn touch(&self, view: &WebView, touch: winit::event::Touch) {
        let kind = match touch.phase {
            TouchPhase::Started => TouchEventType::Down,
            TouchPhase::Moved => TouchEventType::Move,
            TouchPhase::Ended => TouchEventType::Up,
            TouchPhase::Cancelled => TouchEventType::Cancel,
        };
        let at = DevicePoint::new(touch.location.x as f32, touch.location.y as f32);
        view.notify_input_event(InputEvent::Touch(TouchEvent::new(
            kind,
            TouchId(touch.id as i32),
            at.into(),
            TouchPointerType::Touch,
        )));
    }
}

impl WebViewDelegate for Page {
    fn notify_new_frame_ready(&self, _: WebView) {
        self.window.request_redraw();
    }

    fn notify_page_title_changed(&self, _: WebView, title: Option<String>) {
        self.say(&format!("title: {}", title.unwrap_or_default()));
    }

    fn notify_load_status_changed(&self, _: WebView, status: LoadStatus) {
        self.say(&format!(
            "{status:?}, {} frames, {}",
            self.frames.get(),
            memory()
        ));
        if !matches!(status, LoadStatus::Complete)
            || self.shot.is_none()
            || self.asked.replace(true)
        {
            return;
        }
        let wait = std::env::var("CHEIP_SERVO_WAIT")
            .ok()
            .and_then(|s| s.parse().ok())
            .unwrap_or(0);
        let waker = self.waker.clone();
        std::thread::spawn(move || {
            std::thread::sleep(std::time::Duration::from_secs(wait));
            let _ = waker.0.send_event(Wake::Waited);
        });
    }

    fn notify_crashed(&self, _: WebView, reason: String, _: Option<String>) {
        self.say(&format!("the page crashed: {reason}"));
        self.ended.set(Some(false));
    }

    fn show_console_message(&self, _: WebView, level: ConsoleLogLevel, message: String) {
        self.say(&format!("console {level:?}: {message}"));
    }
}

impl Page {
    /// The picture of the page, and what it costs
    fn finish(&self) {
        self.say(&format!(
            "waited, {} frames, {}",
            self.frames.get(),
            memory()
        ));
        if std::env::var_os("CHEIP_SERVO_REPORT").is_none() {
            return self.picture();
        }
        let waker = self.waker.clone();
        let print = move |report| {
            if let Ok(report) = report {
                print_report(&report);
            }
            let _ = waker.0.send_event(Wake::Reported);
        };
        match GenericCallback::new(print) {
            Ok(callback) => self.servo.create_memory_report(callback),
            Err(_) => self.picture(),
        }
    }

    fn picture(&self) {
        let Some(view) = self.view.borrow().clone() else {
            return;
        };
        let Some(path) = self.shot.clone() else {
            return;
        };
        let ended = self.ended.clone();
        view.take_screenshot(None, move |picture| {
            let saved = match picture {
                Ok(picture) => picture.save(&path).map_err(|e| e.to_string()),
                Err(e) => Err(format!("{e:?}")),
            };
            if let Err(e) = &saved {
                eprintln!("no picture: {e}");
            }
            ended.set(Some(saved.is_ok()));
        });
    }
}

struct App {
    waker: Waker,
    url: Url,
    began: Instant,
    page: Option<Rc<Page>>,
    code: i32,
}

impl App {
    /// Let Servo do its work, and end when the picture has been taken
    fn step(&mut self, event_loop: &ActiveEventLoop) {
        let Some(page) = &self.page else { return };
        page.servo.spin_event_loop();
        if let Some(good) = page.ended.get() {
            page.say(&format!("done, {} frames, {}", page.frames.get(), memory()));
            self.code = i32::from(!good);
            event_loop.exit();
        }
    }
}

impl ApplicationHandler<Wake> for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.page.is_some() {
            return;
        }
        match Page::open(event_loop, &self.waker, self.url.clone(), self.began) {
            Ok(page) => self.page = Some(page),
            Err(e) => {
                eprintln!("cheip-servo: {e}");
                self.code = 1;
                event_loop.exit();
            }
        }
    }

    fn user_event(&mut self, event_loop: &ActiveEventLoop, wake: Wake) {
        match (wake, &self.page) {
            (Wake::Waited, Some(page)) => page.finish(),
            (Wake::Reported, Some(page)) => page.picture(),
            _ => {}
        }
        self.step(event_loop);
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _: WindowId, event: WindowEvent) {
        let Some(page) = self.page.clone() else {
            return;
        };
        let Some(view) = page.view.borrow().clone() else {
            return;
        };
        match event {
            WindowEvent::CloseRequested => event_loop.exit(),
            WindowEvent::RedrawRequested => {
                view.paint();
                page.context.present();
                page.frames.set(page.frames.get() + 1);
                if page.frames.get() == 1 {
                    page.say(&format!("first frame, {}", memory()));
                }
            }
            WindowEvent::Resized(size) => view.resize(size),
            WindowEvent::ScaleFactorChanged { scale_factor, .. } => {
                view.set_hidpi_scale_factor(Scale::new(scale_factor as f32));
            }
            WindowEvent::Touch(touch) => page.touch(&view, touch),
            _ => {}
        }
        self.step(event_loop);
    }
}

fn say(began: Instant, what: &str) {
    eprintln!("{:6.2} s  {what}", began.elapsed().as_secs_f64());
}

/// What this process holds in memory, now and at its highest. "Its own" is what
/// the system cannot take back without swap: the rest is the program's file
fn memory() -> String {
    let kb = |file: &str, name: &str| {
        let text = std::fs::read_to_string(file).unwrap_or_default();
        let line = text
            .lines()
            .find_map(|l| l.strip_prefix(name).map(str::to_owned));
        line.and_then(|l| l.split_whitespace().next()?.parse::<u64>().ok())
            .unwrap_or(0)
    };
    let (status, smaps) = ("/proc/self/status", "/proc/self/smaps_rollup");
    format!(
        "{} MB, its own {} MB (highest {} MB)",
        kb(status, "VmRSS:") / 1024,
        (kb(smaps, "Pss_Anon:") + kb(smaps, "Pss_Shmem:")) / 1024,
        kb(status, "VmHWM:") / 1024
    )
}

/// The memory report by its first two names, the biggest first
fn print_report(result: &MemoryReportResult) {
    let mut sums = std::collections::BTreeMap::<String, usize>::new();
    for r in result.results.iter().flat_map(|p| &p.reports) {
        let whole = matches!(r.kind, ReportKind::NonExplicitSize);
        let names = if whole {
            r.path.len()
        } else {
            r.path.len().min(3)
        };
        let name = r.path[..names].join(" / ");
        *sums
            .entry(if whole { format!("= {name}") } else { name })
            .or_default() += r.size;
    }
    let mut sums: Vec<_> = sums
        .into_iter()
        .filter(|(_, size)| *size > 1 << 20)
        .collect();
    sums.sort_by_key(|(_, size)| std::cmp::Reverse(*size));
    for (name, size) in sums.iter().take(40) {
        eprintln!("  memory {:5} MB  {name}", size >> 20);
    }
}

/// Servo's settings, with those in CHEIP_SERVO_PREFS over them
fn settings() -> Preferences {
    let mut prefs = Preferences::default();
    // a phone: sites send their small pages for this name, and say in them how
    // wide they want to be
    prefs.user_agent = UserAgentPlatform::Android.to_user_agent_string();
    prefs.viewport_meta_enabled = true;
    // every page behind the back button stays in memory whole, twenty of them
    // unless told otherwise
    prefs.session_history_max_length = 1;
    // the screen is held in every direction: no colors on the edges of letters
    prefs.gfx_subpixel_text_antialiasing_enabled = false;
    // What Servo has and leaves off, because it is not finished. Without these
    // the scripts of many sites stop, or their pages come out wrong
    prefs.dom_exec_command_enabled = true;
    prefs.dom_fontface_enabled = true;
    prefs.dom_indexeddb_enabled = true;
    prefs.dom_intersection_observer_enabled = true;
    prefs.layout_css_aspect_ratio_enabled = true;
    prefs.layout_css_columns_enabled = true;
    prefs.layout_css_container_queries_enabled = true;
    prefs.layout_css_font_variations_enabled = true;
    prefs.layout_css_writing_mode_enabled = true;
    // icons (patches/0009)
    stylo_static_prefs::set_pref!("layout.css.masking.enabled", true);
    let given = std::env::var("CHEIP_SERVO_PREFS").unwrap_or_default();
    for pair in given.split('|').filter(|p| !p.is_empty()) {
        let (name, value) = pair.split_once('=').unwrap_or((pair, "true"));
        prefs.set_value(name, PrefValue::from_booleanish_str(value));
    }
    prefs
}

fn main() -> Result<(), Box<dyn Error>> {
    let began = Instant::now();
    let url = std::env::args().nth(1).ok_or("cheip-servo URL")?;
    let url = Url::parse(&url)?;
    // Servo takes desktop GL 3.2 unless told otherwise. The Adreno 308 has no
    // such thing, and GLES 3.0 is all Servo needs
    if std::env::var_os("SURFMAN_FORCE_GLES").is_none() {
        // SAFETY: there is no other thread yet
        unsafe { std::env::set_var("SURFMAN_FORCE_GLES", "1") };
    }
    let event_loop = EventLoop::<Wake>::with_user_event().build()?;
    let mut app = App {
        waker: Waker(event_loop.create_proxy()),
        url,
        began,
        page: None,
        code: 0,
    };
    event_loop.run_app(&mut app)?;
    // the page and its view hold each other, so nothing is taken down in order:
    // there is nothing to save yet
    std::process::exit(app.code);
}
