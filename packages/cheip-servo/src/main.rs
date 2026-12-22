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
use std::cell::{Cell, RefCell};
use std::error::Error;
use std::path::PathBuf;
use std::rc::Rc;
use std::time::Instant;

use euclid::Scale;
use gleam::gl;
use servo::{
    ConsoleLogLevel, DevicePoint, EventLoopWaker, InputEvent, LoadStatus, RenderingContext, Servo,
    ServoBuilder, TouchEvent, TouchEventType, TouchId, TouchPointerType, WebView, WebViewBuilder,
    WebViewDelegate, WindowRenderingContext,
};
// jemalloc: musl's own allocator is slow with as many threads as Servo has
use servo_allocator as _;
use url::Url;
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{TouchPhase, WindowEvent};
use winit::event_loop::{ActiveEventLoop, EventLoop, EventLoopProxy};
use winit::platform::wayland::WindowAttributesExtWayland;
use winit::raw_window_handle::{HasDisplayHandle, HasWindowHandle};
use winit::window::{Window, WindowId};

/// Servo has something to do on this thread
#[derive(Debug)]
struct Wake;

#[derive(Clone)]
struct Waker(EventLoopProxy<Wake>);

impl EventLoopWaker for Waker {
    fn clone_box(&self) -> Box<dyn EventLoopWaker> {
        Box::new(self.clone())
    }

    fn wake(&self) {
        // the window is closing when nobody listens any more
        let _ = self.0.send_event(Wake);
    }
}

struct Page {
    window: Window,
    servo: Servo,
    context: Rc<WindowRenderingContext>,
    view: RefCell<Option<WebView>>,
    began: Instant,
    frames: Cell<u32>,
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

    fn notify_load_status_changed(&self, view: WebView, status: LoadStatus) {
        self.say(&format!("{status:?}, {} frames, {}", self.frames.get(), memory()));
        if !matches!(status, LoadStatus::Complete) || self.asked.get() {
            return;
        }
        let Some(path) = self.shot.clone() else { return };
        self.asked.set(true);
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

    fn notify_crashed(&self, _: WebView, reason: String, _: Option<String>) {
        self.say(&format!("the page crashed: {reason}"));
        self.ended.set(Some(false));
    }

    fn show_console_message(&self, _: WebView, level: ConsoleLogLevel, message: String) {
        self.say(&format!("console {level:?}: {message}"));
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

    fn user_event(&mut self, event_loop: &ActiveEventLoop, _: Wake) {
        self.step(event_loop);
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _: WindowId, event: WindowEvent) {
        let Some(page) = self.page.clone() else { return };
        let Some(view) = page.view.borrow().clone() else { return };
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

/// What this process holds in memory, now and at its highest
fn memory() -> String {
    let status = std::fs::read_to_string("/proc/self/status").unwrap_or_default();
    let mb = |name: &str| {
        let line = status.lines().find_map(|l| l.strip_prefix(name));
        let kb = line.and_then(|l| l.split_whitespace().next()?.parse::<u64>().ok());
        kb.unwrap_or(0) / 1024
    };
    format!("{} MB (highest {} MB)", mb("VmRSS:"), mb("VmHWM:"))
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
