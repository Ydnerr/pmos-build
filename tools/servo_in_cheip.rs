//! Cheip OS' whole shell with Servo as its browser, without a phone. The shell
//! draws into memory; its compositor, its sandbox, its bar and its keyboard are
//! the real ones, and so are the taps. build-servo.yml adds this file to the
//! shell's programs (src/bin), servo-di-cheip.sh runs it where Servo is.
//!
//!   servo_in_cheip FOLDER_FOR_PICTURES [webkit]
//!
//! The pages come from servo_halaman.py. Ends with 1 when something was not as
//! it should be. With `webkit` the engine is Cheip Web, and only the shell's own
//! parts are looked at: the bar, the start page, the cards.
use std::io::{BufRead, BufReader, Write};
use std::os::unix::net::UnixStream;
use std::path::PathBuf;
use std::rc::Rc;
use std::sync::mpsc::{channel, Receiver, Sender};
use std::time::{Duration, Instant};

use cheip_shell::{controller, ctl_browser, ctl_wl, AppOpts, AppWindow, Kbd, Shell, Sys, Theme, WebG};
use serde_json::{json, Value};
use slint::platform::software_renderer::{MinimalSoftwareWindow, PremultipliedRgbaColor, RepaintBufferType};
use slint::platform::{EventLoopProxy, Platform, PointerEventButton, WindowAdapter, WindowEvent};
use slint::{ComponentHandle, EventLoopError, LogicalPosition, Model, PlatformError};

const SITE: &str = "http://127.0.0.1:8000";
const SERVO: &str = "/usr/lib/cheip-servo/cheip-servo";
/// The screen of the Redmi 4A
const WIDE: u32 = 720;
const HIGH: u32 = 1280;
/// The page begins under the status bar
const TOP: f32 = 28.0;

type Job = Box<dyn FnOnce() + Send>;

struct Stage {
    window: Rc<MinimalSoftwareWindow>,
    began: Instant,
    jobs: Sender<Job>,
}

impl Platform for Stage {
    fn create_window_adapter(&self) -> Result<Rc<dyn WindowAdapter>, PlatformError> {
        Ok(self.window.clone())
    }
    fn duration_since_start(&self) -> Duration {
        self.began.elapsed()
    }
    fn new_event_loop_proxy(&self) -> Option<Box<dyn EventLoopProxy>> {
        Some(Box::new(Proxy(self.jobs.clone())))
    }
}

struct Proxy(Sender<Job>);

impl EventLoopProxy for Proxy {
    fn quit_event_loop(&self) -> Result<(), EventLoopError> {
        Ok(())
    }
    fn invoke_from_event_loop(&self, job: Job) -> Result<(), EventLoopError> {
        self.0.send(job).map_err(|_| EventLoopError::EventLoopTerminated)
    }
}

/// A line of our own to the engine, beside the shell's: it says where things
/// are on the page (CHEIP_SERVO_TEST)
struct Page {
    line: UnixStream,
    heard: Receiver<Value>,
}

impl Page {
    fn open() -> Option<Page> {
        let line = UnixStream::connect(format!("{}/cheip-web.sock", std::env::var("XDG_RUNTIME_DIR").ok()?)).ok()?;
        let (tx, heard) = channel();
        let lines = BufReader::new(line.try_clone().ok()?).lines();
        std::thread::spawn(move || {
            for v in lines.map_while(Result::ok).filter_map(|l| serde_json::from_str(&l).ok()) {
                let _ = tx.send(v);
            }
        });
        Some(Page { line, heard })
    }
}

struct Phone {
    ui: AppWindow,
    window: Rc<MinimalSoftwareWindow>,
    jobs: Receiver<Job>,
    pixels: Vec<PremultipliedRgbaColor>,
    page: Option<Page>,
    shots: PathBuf,
    drawn: u32,
    wrong: u32,
}

impl Phone {
    /// The shell lives on until this is so. False: it never was, in that time
    fn until(&mut self, seconds: f32, mut so: impl FnMut(&AppWindow) -> bool) -> bool {
        let end = Instant::now() + Duration::from_secs_f32(seconds);
        loop {
            slint::platform::update_timers_and_animations();
            while let Ok(job) = self.jobs.try_recv() {
                job();
            }
            let pixels = &mut self.pixels;
            if self.window.draw_if_needed(|r| {
                r.render(pixels, WIDE as usize);
            }) {
                self.drawn += 1;
            }
            if so(&self.ui) {
                return true;
            }
            if Instant::now() >= end {
                return false;
            }
            if let Ok(job) = self.jobs.recv_timeout(Duration::from_millis(8)) {
                job();
            }
        }
    }

    fn wait(&mut self, seconds: f32) {
        self.until(seconds, |_| false);
    }

    /// The page in the shell's bar is this one, and it is there
    fn at(&mut self, title: &str) -> bool {
        self.until(20.0, |ui| {
            let g = ui.global::<WebG>();
            g.get_title() == title && !g.get_loading()
        })
    }

    fn check(&mut self, what: &str, well: bool) {
        self.wrong += u32::from(!well);
        if well {
            println!("ok     {what}");
        } else {
            let (g, s) = (self.ui.global::<WebG>(), self.ui.global::<Shell>());
            println!(
                "WRONG  {what}\n         app {:?} open {} outside {} frame {} keyboard {}; page {:?} {:?} loading {} tabs {}/{} selection {:?} list {} question {:?} full {}",
                s.get_app_id(), s.get_app_open(), s.get_wl_app(), s.get_wl_has_frame(), s.get_wl_kb(),
                g.get_title(), g.get_url(), g.get_loading(), g.get_cur(), g.get_tabs().row_count(), g.get_selection(), g.get_choosing(), g.get_ask(), g.get_full()
            );
        }
    }

    fn shot(&mut self, name: &str) {
        // whatever still moves comes to rest
        self.wait(0.7);
        let bytes: Vec<u8> = self.pixels.iter().flat_map(|p| [p.red, p.green, p.blue]).collect();
        image::save_buffer(self.shots.join(format!("cheip-{name}.png")), &bytes, WIDE, HIGH, image::ColorType::Rgb8).unwrap();
    }

    // ---- a finger, in points of the whole screen ----

    fn down(&mut self, x: f32, y: f32) {
        self.ui.window().dispatch_event(WindowEvent::PointerPressed { position: LogicalPosition::new(x, y), button: PointerEventButton::Left });
    }

    fn slide(&mut self, x: f32, y: f32) {
        self.ui.window().dispatch_event(WindowEvent::PointerMoved { position: LogicalPosition::new(x, y) });
    }

    fn up(&mut self, x: f32, y: f32) {
        self.ui.window().dispatch_event(WindowEvent::PointerReleased { position: LogicalPosition::new(x, y), button: PointerEventButton::Left });
        self.ui.window().dispatch_event(WindowEvent::PointerExited);
    }

    fn tap(&mut self, x: f32, y: f32) {
        self.down(x, y);
        self.wait(0.06);
        self.up(x, y);
        self.wait(0.05);
    }

    fn drag(&mut self, x: f32, from: f32, to: f32) {
        self.down(x, from);
        for i in 1..=12 {
            self.wait(0.016);
            self.slide(x, from + (to - from) * i as f32 / 12.0);
        }
        self.up(x, to);
    }

    /// The shell's keyboard
    fn typed(&mut self, text: &str) {
        for c in text.chars() {
            self.ui.global::<Kbd>().invoke_key(slint::SharedString::from(c));
            self.wait(0.05);
        }
    }

    // ---- the page ----

    /// What the script gives, as text
    fn js(&mut self, script: &str) -> String {
        let Some(mut page) = self.page.take().or_else(Page::open) else { return "no line to the engine".into() };
        while page.heard.try_recv().is_ok() {}
        if writeln!(page.line, "{}", json!({ "js": script })).is_err() {
            return "the line is broken".into();
        }
        let mut answer = None;
        self.until(10.0, |_| {
            while let Ok(v) = page.heard.try_recv() {
                if let Some(v) = v.get("js") {
                    answer = Some(v.as_str().map_or_else(|| v.to_string(), str::to_string));
                }
            }
            answer.is_some()
        });
        self.page = Some(page);
        answer.unwrap_or_else(|| "no answer".into())
    }

    /// The frames the engine has painted since the last time, in its own words
    fn frames(&mut self) -> Value {
        let Some(mut page) = self.page.take().or_else(Page::open) else { return Value::Null };
        while page.heard.try_recv().is_ok() {}
        let _ = writeln!(page.line, "{}", json!({ "frames": 1 }));
        let mut answer = Value::Null;
        self.until(5.0, |_| {
            while let Ok(mut v) = page.heard.try_recv() {
                if v.get("frames").is_some() {
                    answer = v["frames"].take();
                }
            }
            !answer.is_null()
        });
        self.page = Some(page);
        answer
    }

    /// The middle of it, on the screen
    fn place(&mut self, what: &str) -> (f32, f32) {
        let at = self.js(&format!("(() => {{ const b = document.querySelector('{what}').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2] }})()"));
        let mut n = at.split(',').filter_map(|n| n.trim_matches(['[', ']', ' ']).parse::<f32>().ok());
        let (Some(x), Some(y)) = (n.next(), n.next()) else {
            self.check(&format!("{what} is on the page: {at}"), false);
            return (180.0, 300.0);
        };
        (x, y + TOP)
    }

    fn touch(&mut self, what: &str) {
        let (x, y) = self.place(what);
        self.tap(x, y);
    }

    fn go(&mut self, path: &str, title: &str) {
        self.ui.global::<WebG>().invoke_go(format!("{SITE}{path}").into());
        self.at(title);
        // the page is there, its picture a moment later
        self.wait(0.4);
    }

    fn open_browser(&mut self) -> f32 {
        let began = Instant::now();
        self.page = None;
        self.ui.global::<Shell>().invoke_open_app("browser".into(), 152.0, 300.0, 56.0);
        self.until(40.0, |ui| ui.global::<Shell>().get_wl_has_frame());
        began.elapsed().as_secs_f32()
    }
}

/// What the engine's process is doing: 'S' and 'R' it runs, 'T' it is stopped.
/// None: it is not there any more
fn engine() -> Option<char> {
    std::fs::read_dir("/proc").ok()?.flatten().find_map(|e| {
        let cmd = std::fs::read(e.path().join("cmdline")).ok()?;
        let stat = std::fs::read_to_string(e.path().join("stat")).ok()?;
        cmd.starts_with(SERVO.as_bytes()).then(|| stat.rsplit(") ").next()?.chars().next())?
    })
}

/// Bubblewrap is around it
fn sandboxed() -> bool {
    let all = std::fs::read_dir("/proc").into_iter().flatten().flatten();
    let mut cmds = all.filter_map(|e| std::fs::read(e.path().join("cmdline")).ok());
    cmds.any(|c| c.starts_with(b"bwrap\0") && c.split(|b| *b == 0).any(|word| word == SERVO.as_bytes()))
}

/// Cheip Web (WebKit) is there
fn webkit() -> bool {
    let all = std::fs::read_dir("/proc").into_iter().flatten().flatten();
    let mut cmds = all.filter_map(|e| std::fs::read(e.path().join("cmdline")).ok());
    cmds.any(|c| !c.starts_with(b"bwrap") && c.split(|b| *b == 0).any(|word| word == b"/usr/bin/cheip-web"))
}

/// The shell's browser with the engine it has always had. That one answers no
/// scripts, so this looks at what the shell knows of the page
fn with_webkit(p: &mut Phone, data: &std::path::Path) {
    // where the bar is, as seen with Servo
    const BAR: f32 = 608.0;
    let ui = p.ui.clone_strong();
    let (web, shell) = (ui.global::<WebG>(), ui.global::<Shell>());
    let took = p.open_browser();
    p.check(&format!("WebKit: the browser opens ({took:.1} s to its first picture)"), shell.get_wl_has_frame() && webkit() && engine().is_none());
    let there = p.at("Satu");
    p.check("the tab of last time", there);
    p.wait(1.0);
    p.shot("w-1-page");
    p.tap(130.0, BAR);
    let open = p.until(3.0, |ui| ui.global::<WebG>().get_editing());
    p.check("the address field opens", open);
    p.typed("http://127.0.0.1:8000/dua\n");
    let there = p.at("Dua");
    p.check("an address typed in the shell", there && web.get_can_back());
    p.wait(0.8);
    ui.invoke_hw_back();
    let there = p.at("Satu");
    p.check("back", there);
    // it says so before the page is drawn
    p.wait(1.0);
    p.tap(360.0 - 122.0, BAR);
    let there = p.until(5.0, |ui| ui.global::<WebG>().get_blank());
    p.check("a new tab is the shell's start page", there && web.get_tabs().row_count() == 2);
    p.wait(1.0);
    p.shot("w-2-start-page");
    p.tap(360.0 - 74.0, BAR);
    let open = p.until(5.0, |ui| ui.global::<WebG>().get_tabs_open());
    let card = web.get_tabs().row_data(0).map(|t| t.shot.size().width).unwrap_or(0);
    p.check(&format!("the tabs are cards with a picture of the page ({card} wide)"), open && card > 0);
    p.shot("w-2-tabs");
    web.set_tabs_open(false);
    web.invoke_close(1);
    let there = p.at("Satu");
    p.check("a closed tab goes back to the one before", there && web.get_tabs().row_count() == 1 && !web.get_blank());
    p.go("/isian", "Isian");
    p.wait(1.0);
    p.tap(103.0, 130.0);
    let open = p.until(4.0, |ui| ui.global::<Shell>().get_wl_kb());
    p.check("a field brings up the keyboard", open);
    p.typed("halo dunia");
    p.wait(1.0);
    p.shot("w-3-keyboard");
    shell.set_wl_kb(false);
    p.wait(0.6);
    web.invoke_go("https://id.m.wikipedia.org/wiki/Indonesia".into());
    p.wait(2.0);
    p.until(40.0, |ui| !ui.global::<WebG>().get_loading());
    p.wait(6.0);
    p.shot("w-4-site");
    p.tap(26.0, BAR);
    let there = p.until(5.0, |ui| ui.global::<WebG>().get_blank());
    p.check("home is the start page", there);
    p.wait(1.0);
    p.shot("w-5-home");
    ui.global::<AppOpts>().invoke_show("browser".into());
    ui.global::<AppOpts>().invoke_pick("web_engine".into(), 1);
    let chosen = std::fs::read_to_string(data.join("engine")).unwrap_or_default();
    let ended = p.until(8.0, |_| !webkit());
    p.check(&format!("Servo from the options: {chosen:?}"), chosen == "servo" && ended);
    shell.invoke_close_app();
    p.wait(0.5);
    let took = p.open_browser();
    p.check(&format!("and it opens ({took:.1} s)"), engine().is_some() && !webkit() && shell.get_wl_has_frame());
}

fn main() {
    let shots = PathBuf::from(std::env::args().nth(1).expect("a folder for the pictures"));
    let old = std::env::args().nth(2).is_some_and(|a| a == "webkit");
    let window = MinimalSoftwareWindow::new(RepaintBufferType::ReusedBuffer);
    let (tx, jobs) = channel();
    slint::platform::set_platform(Box::new(Stage { window: window.clone(), began: Instant::now(), jobs: tx })).unwrap();
    let ui = AppWindow::new().unwrap();
    ui.global::<Theme>().set_lite(true);
    ui.global::<Shell>().set_show_splash(false);
    ui.show().unwrap();
    window.dispatch_event(WindowEvent::ScaleFactorChanged { scale_factor: 2.0 });
    window.set_size(slint::PhysicalSize::new(WIDE, HIGH));

    let data = PathBuf::from(std::env::var("HOME").unwrap()).join(".local/share/cheip-web");
    std::fs::create_dir_all(&data).unwrap();
    std::fs::write(data.join("engine"), if old { "webkit" } else { "servo" }).unwrap();
    std::fs::write(data.join("tabs.json"), json!({ "tabs": [{ "title": "", "url": format!("{SITE}/satu") }], "cur": 0 }).to_string()).unwrap();

    // a phone that has been set up: no welcome over everything
    let mut store = cheip_shell::demo::store();
    store.data.prefs.insert("setup_done".into(), "1".into());
    let st = controller::wire(&ui, store, chrono::Local::now().naive_local(), true);
    let _timers = controller::start_timers(&ui, &st);
    // no backlight here, and the shell darkens its picture instead
    ui.global::<Sys>().set_brightness(1.0);
    let mut p = Phone {
        ui: ui.clone_strong(),
        window,
        jobs,
        pixels: vec![PremultipliedRgbaColor::default(); (WIDE * HIGH) as usize],
        page: None,
        shots,
        drawn: 0,
        wrong: 0,
    };
    p.wait(1.5);
    ui.global::<Shell>().invoke_unlock();
    p.wait(1.0);
    if old {
        with_webkit(&mut p, &data);
        println!("{}", if p.wrong == 0 { "all is well".into() } else { format!("{} wrong", p.wrong) });
        std::process::exit(i32::from(p.wrong > 0));
    }
    let (web, shell) = (ui.global::<WebG>(), ui.global::<Shell>());

    // ---- open, and the bar ----
    let took = p.open_browser();
    p.check(&format!("the browser opens ({took:.1} s to its first picture)"), shell.get_wl_has_frame());
    let there = p.at("Satu");
    p.check("the tab of last time", there && web.get_host() == "127.0.0.1:8000");
    p.check("it is in the shell's sandbox", sandboxed());
    p.shot("1-page");
    p.touch("#ke-dua");
    let there = p.at("Dua");
    p.check("a tap on a link", there && web.get_can_back());
    ui.invoke_hw_back();
    let there = p.at("Satu");
    p.check("back", there);
    // the bar is under the page
    let bar = TOP + p.js("innerHeight").parse::<f32>().unwrap_or(0.0) + 32.0;
    p.tap(130.0, bar);
    let open = p.until(3.0, |ui| ui.global::<WebG>().get_editing());
    p.check("the address field opens", open);
    p.typed("http://127.0.0.1:8000/dua");
    p.shot("2-address");
    p.typed("\n");
    let there = p.at("Dua");
    p.check("an address typed in the shell", there);
    // the keyboard goes away, and the bar is at the bottom again
    p.wait(0.8);

    // ---- a new tab, the cards, the menu: from the right end of the bar ----
    p.tap(360.0 - 122.0, bar);
    let there = p.until(5.0, |ui| ui.global::<WebG>().get_blank());
    p.check("a new tab is the shell's start page", there && web.get_tabs().row_count() == 2);
    p.shot("2-start-page");
    p.tap(360.0 - 74.0, bar);
    let open = p.until(5.0, |ui| ui.global::<WebG>().get_tabs_open());
    let card = web.get_tabs().row_data(0).map(|t| t.shot.size().width).unwrap_or(0);
    p.check(&format!("the tabs are cards with a picture of the page ({card} wide)"), open && card > 0);
    p.shot("2-tabs");
    web.set_tabs_open(false);
    web.invoke_close(1);
    let there = p.at("Dua");
    p.check("a closed tab goes back to the one before", there && web.get_tabs().row_count() == 1 && !web.get_blank());
    p.tap(360.0 - 26.0, bar);
    let open = p.until(3.0, |ui| ui.global::<WebG>().get_menu_open());
    p.check("the menu", open);
    p.shot("2-menu");
    // beside it: closed
    p.tap(20.0, 200.0);
    p.check("a tap beside the menu closes it", !web.get_menu_open());

    // ---- a site without its scripts ----
    p.go("/skrip", "Skrip");
    let before = p.js("document.querySelector('#hasil').textContent");
    web.invoke_set_plain(true);
    p.until(10.0, |ui| ui.global::<WebG>().get_plain() && !ui.global::<WebG>().get_loading());
    let there = p.at("Skrip");
    let after = p.js("document.querySelector('#hasil').textContent");
    p.check(&format!("a site without its scripts: {before:?} then {after:?}"), there && web.get_plain() && before == "Skrip jalan" && after == "Tanpa skrip");
    web.set_menu_open(true);
    p.shot("2-plain");
    web.set_menu_open(false);
    web.invoke_set_plain(false);
    p.until(10.0, |ui| !ui.global::<WebG>().get_plain() && !ui.global::<WebG>().get_loading());
    let back = p.js("document.querySelector('#hasil').textContent");
    p.check("and with them again", back == "Skrip jalan" && !web.get_plain());

    // ---- typing in the page ----
    p.go("/tulis", "Tulis");
    p.touch("#tulis");
    let open = p.until(4.0, |ui| ui.global::<Shell>().get_wl_kb());
    p.typed("halo dunia");
    p.typed(&slint::SharedString::from(slint::platform::Key::Backspace));
    p.wait(0.4);
    let text = p.js("document.querySelector('#tulis').textContent");
    p.check(&format!("a chat field brings it up too: {text:?}"), open && text == "halo duni");
    shell.set_wl_kb(false);
    p.wait(0.6);
    p.go("/isian", "Isian");
    p.touch("#kolom");
    let open = p.until(4.0, |ui| ui.global::<Shell>().get_wl_kb());
    p.check("a field brings up the keyboard", open);
    p.typed("halo dunia");
    p.typed(&slint::SharedString::from(slint::platform::Key::Backspace));
    p.wait(0.4);
    let text = p.js("document.querySelector('#kolom').value");
    p.check(&format!("typing with the shell's keyboard: {text:?}"), text == "halo duni");
    p.shot("3-keyboard");
    shell.set_wl_kb(false);
    p.wait(0.6);

    // ---- what Servo has no window for ----
    p.touch("#pilih");
    let open = p.until(4.0, |ui| ui.global::<WebG>().get_choosing());
    p.check("a list of the page", open && web.get_choices().row_count() == 4);
    p.shot("4-list");
    web.invoke_choose(2);
    p.wait(0.5);
    let value = p.js("document.querySelector('#pilih').value");
    p.check(&format!("the choice reaches the page: {value:?}"), value == "Tiga" && !web.get_choosing());
    p.js("setTimeout(() => { window.said = confirm('Yakin mau dihapus?') + '|' + prompt('Siapa namanya?', 'Budi') }, 0)");
    let open = p.until(4.0, |ui| ui.global::<WebG>().get_ask() == "confirm");
    p.check("a question of the page", open);
    p.shot("5-question");
    web.invoke_answer(true, "".into());
    let open = p.until(4.0, |ui| ui.global::<WebG>().get_ask() == "prompt");
    p.check("one with a field", open);
    p.shot("6-question-field");
    p.typed("X");
    p.typed("\n");
    p.wait(0.5);
    let said = p.js("window.said");
    p.check(&format!("the answers reach the page: {said:?}"), said.starts_with("true|") && said.contains('X'));

    // ---- a finger ----
    p.go("/panjang", "Panjang");
    p.drag(180.0, 480.0, 200.0);
    p.wait(0.3);
    let first: f32 = p.js("scrollY").parse().unwrap_or(0.0);
    p.wait(1.5);
    let last: f32 = p.js("scrollY").parse().unwrap_or(0.0);
    p.check(&format!("scrolling, and it glides on after the finger: {first} then {last}"), first > 100.0 && last > first);
    p.frames();
    for _ in 0..4 {
        p.drag(180.0, 480.0, 160.0);
        p.wait(0.8);
    }
    let frames = p.frames();
    println!("       while it scrolls: {frames}");
    p.js("scrollTo(0, 1e6)");
    p.wait(0.3);
    p.touch("#bawah");
    p.until(4.0, |ui| ui.global::<Shell>().get_wl_kb());
    p.wait(1.2);
    let seen = p.js("(() => { const b = document.querySelector('#bawah').getBoundingClientRect(); return b.top >= 0 && b.bottom <= innerHeight })()");
    p.check("a field at the bottom stays in sight over the keyboard", shell.get_wl_kb() && seen == "true");
    p.shot("7-field-at-the-bottom");
    shell.set_wl_kb(false);
    p.go("/satu", "Satu");
    let (x, y) = p.place("#teks");
    p.down(x, y);
    let held = p.until(3.0, |ui| ui.global::<WebG>().get_selection() != "");
    p.slide(x + 6.0, y + 28.0);
    p.wait(0.5);
    p.up(x + 6.0, y + 28.0);
    p.wait(0.5);
    p.check(&format!("a held word is selected, and more: {:?}", web.get_selection()), held && web.get_selection().contains(' '));
    p.shot("8-selection");
    let chosen = web.get_selection();
    web.invoke_sel_copy();
    let copied = p.until(4.0, |ui| ui.global::<Kbd>().get_clips().row_data(0).is_some_and(|c| c.trim() == chosen.trim()));
    p.check("copied to the shell's clipboard", copied);
    p.go("/isian", "Isian");
    p.touch("#penuh");
    let full = p.until(5.0, |ui| ui.global::<WebG>().get_full());
    p.wait(1.0);
    let high = p.js("innerHeight");
    p.check(&format!("the whole screen for a page: {high} points"), full && high.parse::<f32>().unwrap_or(0.0) > bar);
    ui.invoke_hw_back();
    let back = p.until(5.0, |ui| !ui.global::<WebG>().get_full());
    let there = p.at("Isian");
    p.check("back leaves it", back && there);

    // ---- away and back, another address, closed ----
    p.js("window.kept = 'yes'");
    shell.invoke_close_app();
    p.wait(1.5);
    p.check(&format!("in the background it is stopped: {:?}", engine()), engine() == Some('T'));
    let took = p.open_browser();
    let kept = p.js("window.kept");
    p.check(&format!("back in {:.0} ms with the page as it was", took * 1000.0), kept == "yes");
    shell.invoke_close_app();
    p.wait(1.0);
    ctl_wl::open_url(&ui, &format!("{SITE}/dua"));
    let there = p.at("Dua");
    p.check("an address from another app, in a tab of its own", there && web.get_tabs().row_count() == 2);
    p.go("/kue", "Kue");
    let was_there = engine().is_some();
    let began = Instant::now();
    ctl_wl::kill_app("browser");
    let ended = p.until(8.0, |_| engine().is_none());
    p.check(&format!("closed in {:.1} s", began.elapsed().as_secs_f32()), was_there && ended);
    p.wait(0.5);
    shell.invoke_close_app();
    p.wait(0.5);
    let took = p.open_browser();
    // the bar still says what it said before, until the new engine speaks up
    p.wait(1.5);
    let there = p.at("Kue");
    let cookie = p.js("document.cookie");
    p.check(&format!("open again ({took:.1} s): the tabs and the cookies are there: {cookie:?}"), there && web.get_tabs().row_count() == 2 && cookie.contains("kue=enak"));

    // ---- how it looks with real sites (only pictures: they change every day) ----
    web.invoke_close(0);
    let sites = ["https://id.m.wikipedia.org/wiki/Indonesia", "https://github.com/cheipstudio-cmyk/cheip-os", "https://cheipstudio-cmyk.github.io/cheip-os/", "https://servo.org/", "https://www.tokopedia.com/", "https://www.kompas.com/"];
    for (i, site) in sites.iter().enumerate() {
        if i > 0 {
            web.invoke_new_tab();
            p.until(5.0, |ui| ui.global::<WebG>().get_blank());
        }
        web.invoke_go((*site).into());
        p.wait(1.0);
        p.until(30.0, |ui| !ui.global::<WebG>().get_loading());
        // the rest of the pictures, and the icon of the site
        p.wait(5.0);
        if i == 0 {
            // none of the pages above on the start page
            ctl_browser::clear_history();
        }
        p.shot(&format!("9-site-{i}"));
    }
    web.invoke_show_tabs();
    p.shot("9-site-tabs");
    web.set_tabs_open(false);
    web.invoke_new_tab();
    p.until(5.0, |ui| ui.global::<WebG>().get_blank());
    p.shot("9-site-start");

    // ---- where words are looked up, and which engine ----
    ui.global::<AppOpts>().invoke_show("browser".into());
    p.shot("9-options");
    ui.global::<AppOpts>().invoke_pick("web_search".into(), 1);
    web.invoke_go("nasi goreng".into());
    let there = p.until(20.0, |ui| ui.global::<WebG>().get_url().starts_with("https://www.google.com/search?q=nasi%20goreng"));
    p.check(&format!("words go to the search engine that was chosen: {:?}", web.get_url()), there);
    ui.global::<AppOpts>().invoke_pick("web_engine".into(), 0);
    let chosen = std::fs::read_to_string(data.join("engine")).unwrap_or_default();
    let ended = p.until(8.0, |_| engine().is_none());
    p.check(&format!("WebKit again, from the options: {chosen:?}"), chosen == "webkit" && ended);

    println!("{} pictures of the shell drawn", p.drawn);
    println!("{}", if p.wrong == 0 { "all is well".into() } else { format!("{} wrong", p.wrong) });
    // the compositor and its threads go with the process
    std::process::exit(i32::from(p.wrong > 0));
}
