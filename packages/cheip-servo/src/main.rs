/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Servo for the browser of Cheip OS, in the place of Cheip Web (WebKit).
//!
//!   cheip-servo [ADDRESS]   an address goes to the browser that is open, if
//!                           there is one
//!
//! From the shell:
//!   CHEIP_WEB_DESK=1        a tablet: the pages made for computers
//!   CHEIP_WEB_STANDBY=1     no page before the first command
//! For tests:
//!   CHEIP_SERVO_TEST=1      more commands (engine.rs), and what pages log
//!   CHEIP_SERVO_PREFS="layout_threads=1|user_agent=..."   Servo's settings
mod address;
mod download;
mod engine;
mod finger;
mod keys;
mod lite;
mod measure;
mod memory;
mod pace;
mod plain;
mod settings;
mod shell;
mod tabs;

use std::error::Error;
use std::fs::File;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::time::{Duration, Instant};

// jemalloc: musl's own allocator is slow with as many threads as Servo has
use servo_allocator as _;
use winit::application::ApplicationHandler;
use winit::event::WindowEvent;
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop};
use winit::window::WindowId;

use crate::engine::{Engine, Wake, Waker};
use crate::shell::Shell;

/// Servo has so long to write everything down when it is told to end
const PATIENCE: Duration = Duration::from_secs(4);

struct App {
    waker: Waker,
    folder: PathBuf,
    address: Option<String>,
    /// Until there is a window
    shell: Option<Shell>,
    early: Vec<Wake>,
    engine: Option<Rc<Engine>>,
    failed: bool,
}

impl ApplicationHandler<Wake> for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        let Some(shell) = self.shell.take() else {
            return;
        };
        let address = self.address.as_deref();
        match Engine::open(event_loop, &self.waker, shell, self.folder.clone(), address) {
            Ok(engine) => {
                self.early.drain(..).for_each(|wake| engine.heard(wake));
                self.engine = Some(engine);
            }
            Err(e) => {
                eprintln!("cheip-servo: {e}");
                self.failed = true;
                event_loop.exit();
            }
        }
    }

    fn user_event(&mut self, _: &ActiveEventLoop, wake: Wake) {
        match &self.engine {
            Some(engine) => engine.heard(wake),
            None => self.early.push(wake),
        }
    }

    fn window_event(&mut self, _: &ActiveEventLoop, _: WindowId, event: WindowEvent) {
        if let Some(engine) = &self.engine {
            engine.window_event(event);
        }
    }

    fn about_to_wait(&mut self, event_loop: &ActiveEventLoop) {
        let Some(engine) = &self.engine else { return };
        match engine.turn() {
            Some(next) => {
                event_loop.set_control_flow(next.map_or(ControlFlow::Wait, ControlFlow::WaitUntil));
            }
            None => event_loop.exit(),
        }
    }
}

/// There is one browser at a time, whoever holds the lock file. None: another
/// one is open, and has the address now
fn only_one(socket: &Path, address: Option<&str>) -> Result<Option<File>, Box<dyn Error>> {
    let file = File::create(socket.with_extension("lock"))?;
    let began = Instant::now();
    loop {
        if file.try_lock().is_ok() {
            return Ok(Some(file));
        }
        if shell::hand_over(socket, address) {
            return Ok(None);
        }
        // it is still on its way, or about to end: then it is our turn
        if began.elapsed() > Duration::from_secs(20) {
            return Err("the browser that is open does not answer".into());
        }
        std::thread::sleep(Duration::from_millis(50));
    }
}

/// SIGTERM is how the shell closes us. A thread takes it: Servo writes the
/// cookies down when it ends, and only then
fn when_told_to_end(then: impl Fn() + Send + 'static) {
    // SAFETY: a set of our own. There is no other thread yet, so that all of
    // them leave these signals to the one below
    let signals = unsafe {
        // The shell's signal reaches bubblewrap, around us, as well. It is gone
        // first, and has asked the system to kill us at once when it goes
        // (--die-with-parent): we want to be told instead
        libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGTERM);
        let mut set: libc::sigset_t = std::mem::zeroed();
        libc::sigemptyset(&mut set);
        for signal in [libc::SIGTERM, libc::SIGINT, libc::SIGHUP] {
            libc::sigaddset(&mut set, signal);
        }
        libc::pthread_sigmask(libc::SIG_BLOCK, &set, std::ptr::null_mut());
        set
    };
    std::thread::spawn(move || {
        let mut signal = 0;
        // SAFETY: both are ours
        unsafe { libc::sigwait(&signals, &mut signal) };
        then();
        std::thread::sleep(PATIENCE);
        std::process::exit(0);
    });
}

fn main() -> Result<(), Box<dyn Error>> {
    let address = std::env::args().skip(1).find(|a| !a.starts_with('-'));
    let socket = shell::path();
    let Some(_only_one) = only_one(&socket, address.as_deref())? else {
        return Ok(());
    };
    // Servo takes desktop GL 3.2 unless told otherwise. The Adreno 308 has no
    // such thing, and GLES 3.0 is all Servo needs
    if std::env::var_os("SURFMAN_FORCE_GLES").is_none() {
        // SAFETY: there is no other thread yet
        unsafe { std::env::set_var("SURFMAN_FORCE_GLES", "1") };
    }
    let event_loop = EventLoop::<Wake>::with_user_event().build()?;
    let proxy = event_loop.create_proxy();
    let (told, name) = (proxy.clone(), socket.clone());
    when_told_to_end(move || {
        // whoever looks for a browser from now on wants the next one
        let _ = std::fs::remove_file(&name);
        let _ = told.send_event(Wake::Quit);
    });

    // the same folder as Cheip Web's: the tabs are there, and the shell keeps
    // the history and the bookmarks in it
    let home = PathBuf::from(std::env::var_os("HOME").unwrap_or_else(|| "/tmp".into()));
    let data = std::env::var_os("XDG_DATA_HOME").filter(|d| !d.is_empty());
    let folder = data.map_or_else(|| home.join(".local/share"), PathBuf::from).join("cheip-web");
    std::fs::create_dir_all(&folder)?;

    let heard = proxy.clone();
    let shell = Shell::listen(socket, move |what| {
        let _ = heard.send_event(Wake::Shell(what));
    })?;
    let mut app = App {
        waker: Waker {
            proxy,
            called: Default::default(),
        },
        folder,
        address,
        shell: Some(shell),
        early: Vec::new(),
        engine: None,
        failed: false,
    };
    let ran = event_loop.run_app(&mut app);
    if let Err(e) = &ran {
        eprintln!("cheip-servo: {e}");
    }
    std::thread::spawn(|| {
        std::thread::sleep(PATIENCE);
        eprintln!("cheip-servo: Servo did not end in time");
        std::process::exit(1);
    });
    if let Some(engine) = &app.engine {
        engine.close();
    }
    // the page and the window hold each other: nothing more to take down
    std::process::exit(i32::from(app.failed || ran.is_err()));
}
