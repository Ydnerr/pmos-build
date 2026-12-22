//! Aeri in Cheip's own compositor, without a phone: started as the shell starts
//! it, touched through the compositor, and photographed. build-aeri.yml adds
//! this file to the shell's sources as a test.
//!
//!   CHEIP_APP=ytm-rs CHEIP_SHOTS=/tmp/shots \
//!   CHEIP_STEPS="20 shot home;21 tap 45 590;25 shot explore" \
//!   cargo test --lib real_app -- --ignored --nocapture
//!
//! A step is a time in seconds, and one of: shot NAME, tap X Y, drag X Y X2 Y2,
//! text WORDS, key CODE, size W H, hide, show, opened N, closed N (how many
//! windows the shell has heard of opening and closing: stops when it differs).
use super::*;
use std::os::unix::process::CommandExt;

#[test]
#[ignore]
fn real_app() {
    let var = |name: &str| std::env::var(name).unwrap_or_default();
    let shots = std::path::PathBuf::from(var("CHEIP_SHOTS"));
    let script = var("CHEIP_STEPS");
    let mut steps: Vec<(f64, Vec<&str>)> = Vec::new();
    for step in script.split(';').map(str::trim).filter(|s| !s.is_empty()) {
        let mut words = step.split_whitespace();
        let at = words.next().and_then(|w| w.parse().ok()).unwrap_or_else(|| panic!("no time in {step:?}"));
        steps.push((at, words.collect()));
    }
    steps.sort_by(|a, b| a.0.total_cmp(&b.0));

    let (tx, from) = std::sync::mpsc::channel();
    let wl = start(move |ev| {
        let _ = tx.send(ev);
    })
    .expect("no compositor");
    // as spawn_app does it
    let app = var("CHEIP_APP");
    let mut words = app.split_whitespace();
    let mut c = std::process::Command::new(words.next().expect("CHEIP_APP is empty"));
    c.args(words)
        .env("WAYLAND_DISPLAY", &wl.socket)
        .env("XDG_SESSION_TYPE", "wayland")
        .env("XDG_CURRENT_DESKTOP", "cheip")
        .env("GDK_BACKEND", "wayland")
        .env("GTK_IM_MODULE", "wayland")
        .env("GTK_A11Y", "none")
        .env("NO_AT_BRIDGE", "1")
        .env_remove("DISPLAY")
        .process_group(0);
    let mut child = c.spawn().expect("the app does not start");
    crate::ctl_wl::PIDS.lock().unwrap().push(("linux.ytm-rs".into(), child.id()));

    let began = Instant::now();
    let say = |what: String| eprintln!("{:6.1} s  {what}", began.elapsed().as_secs_f64());
    let send = |m: ToWl| wl.tx.send(m).unwrap();
    let (mut shown, mut opened, mut closed, mut frames) = (None, 0, 0, 0);
    let mut picture: Option<slint::SharedPixelBuffer<slint::Rgba8Pixel>> = None;
    for (at, step) in steps {
        loop {
            let left = at - began.elapsed().as_secs_f64();
            if left <= 0.0 {
                break;
            }
            match from.recv_timeout(Duration::from_secs_f64(left)) {
                Ok(ToUi::Opened { id, app_id, .. }) => {
                    say(format!("window {id} opened, from {app_id:?}"));
                    opened += 1;
                    if shown.is_none() {
                        shown = Some(id);
                        send(ToWl::Show(shown));
                    }
                }
                Ok(ToUi::Closed { id }) => {
                    say(format!("window {id} closed"));
                    closed += 1;
                }
                Ok(ToUi::Title { id, title }) => say(format!("window {id} is called {title:?}")),
                Ok(ToUi::Keyboard(on)) => say(format!("keyboard {}", if on { "wanted" } else { "not wanted" })),
                Ok(ToUi::Frame { buf, .. }) => {
                    frames += 1;
                    picture = Some(buf);
                    send(ToWl::Presented);
                }
                _ => {}
            }
        }
        let id = shown.unwrap_or(0);
        let touch = |kind: u8, x: f64, y: f64| {
            send(ToWl::Touch { id, kind, slot: 0, x, y });
            std::thread::sleep(Duration::from_millis(30));
        };
        let n = |w: &str| w.parse::<f64>().unwrap_or_else(|_| panic!("not a number: {w}"));
        say(format!("{} ({frames} frames so far)", step.join(" ")));
        match step.as_slice() {
            ["shot", name] => match &picture {
                Some(p) => image::save_buffer(shots.join(format!("{name}.png")), p.as_bytes(), p.width(), p.height(), image::ColorType::Rgba8).unwrap(),
                None => say("nothing drawn yet".into()),
            },
            ["tap", x, y] => {
                touch(0, n(x), n(y));
                touch(2, n(x), n(y));
            }
            ["drag", x, y, x2, y2] => {
                let (x, y, x2, y2) = (n(x), n(y), n(x2), n(y2));
                touch(0, x, y);
                for i in 1..=10 {
                    let part = f64::from(i) / 10.0;
                    touch(1, x + (x2 - x) * part, y + (y2 - y) * part);
                }
                touch(2, x2, y2);
            }
            ["text", words @ ..] => send(ToWl::Text(words.join(" "))),
            ["key", code] => send(ToWl::Key(n(code) as u32)),
            ["size", w, h] => send(ToWl::Size { w: n(w) as i32, h: n(h) as i32 }),
            ["hide"] => send(ToWl::Show(None)),
            ["show"] => send(ToWl::Show(shown)),
            ["opened", count] => assert_eq!(opened, n(count) as i32, "windows the shell heard of"),
            ["closed", count] => assert_eq!(closed, n(count) as i32, "windows the shell heard closing"),
            other => panic!("no such step: {other:?}"),
        }
    }
    unsafe {
        libc::kill(-(child.id() as i32), libc::SIGTERM);
    }
    let _ = child.wait();
    assert!(frames > 0, "the app drew nothing");
}
