//! Aeri in Cheip's own compositor, without a phone: started by the shell's own
//! spawn_app, sandbox and all, touched through the compositor, and
//! photographed. build-aeri.yml adds this file to the shell's sources as a
//! test, with a way in to spawn_app (ctl_wl::start_app).
//!
//!   CHEIP_APP=ytm-rs CHEIP_SHOTS=/tmp/shots \
//!   CHEIP_STEPS="20 shot home;21 tap 45 590;25 shot explore" \
//!   cargo test --lib real_app -- --ignored --nocapture
//!
//! A step is a time in seconds, and one of: shot NAME, tap X Y, drag X Y X2 Y2,
//! text WORDS, key CODE, back (as the shell sends it), size W H, hide, show,
//! opened N, closed N, away N (how often the shell has heard of a window
//! opening, closing, or asking to be put away: stops when it differs), and
//! player (the app is on the session bus as a music player, as the player card
//! of the shell needs it; what it plays is written down when it says so).
use super::*;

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
    let app = format!("linux.{}", var("CHEIP_APP"));
    crate::ctl_wl::start_app(&app, &var("CHEIP_APP"), &wl.socket);
    let group = crate::ctl_wl::app_pids().into_iter().find(|(a, _)| *a == app).map(|(_, g)| g as i32).expect("the app does not start");

    // what the player card would hear of it (ctl_mpris)
    let heard = std::sync::Arc::new(std::sync::Mutex::new(Vec::<String>::new()));
    if let Some(bus) = crate::mpris::session_bus() {
        let heard = heard.clone();
        std::thread::spawn(move || {
            let end = crate::mpris::watch(&bus, crate::ctl_mpris::app_of, |n| {
                if let crate::mpris::News::Player(p) = n {
                    eprintln!("player: {p:?}");
                    heard.lock().unwrap().push(p.app);
                }
            });
            eprintln!("player: {end:?}");
        });
    }

    let began = Instant::now();
    let say = |what: String| eprintln!("{:6.1} s  {what}", began.elapsed().as_secs_f64());
    let send = |m: ToWl| wl.tx.send(m).unwrap();
    let (mut shown, mut opened, mut closed, mut away, mut frames) = (None, 0, 0, 0, 0);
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
                Ok(ToUi::Away { id }) => {
                    say(format!("window {id} asks to be put away"));
                    away += 1;
                }
                Ok(ToUi::Title { id, title }) => say(format!("window {id} is called {title:?}")),
                Ok(ToUi::Full(on)) => say(format!("full screen {on}")),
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
            send(ToWl::Touch { id, kind, slot: 0, x, y, time: now_ms() });
            send(ToWl::TouchFrame);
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
            ["back"] => send(ToWl::Chord(vec![56], 105)),
            ["size", w, h] => send(ToWl::Size { w: n(w) as i32, h: n(h) as i32 }),
            ["hide"] => send(ToWl::Show(None)),
            ["show"] => send(ToWl::Show(shown)),
            ["opened", count] => assert_eq!(opened, n(count) as i32, "windows the shell heard of"),
            ["closed", count] => assert_eq!(closed, n(count) as i32, "windows the shell heard closing"),
            ["away", count] => assert_eq!(away, n(count) as i32, "times a window asked to be put away"),
            ["player"] => assert!(heard.lock().unwrap().contains(&app), "no player of {app} on the bus"),
            other => panic!("no such step: {other:?}"),
        }
    }
    unsafe {
        libc::kill(-group, libc::SIGTERM);
    }
    assert!(frames > 0, "the app drew nothing");
}
