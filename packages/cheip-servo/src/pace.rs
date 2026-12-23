/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! How often a page that moves by itself is drawn. Servo does it as fast as it
//! can: one thing that turned somewhere on a page kept every core of the phone
//! busy. Here an animation gets a third of one core, and all it wants while
//! somebody touches the page.
use std::cell::{Cell, RefCell};
use std::time::{Duration, Instant};

use servo::RefreshDriver;

const STEP: Duration = Duration::from_millis(8);
/// Whatever else changes on the page is shown with the next step
const LONGEST: Duration = Duration::from_millis(200);
/// A page goes on scrolling when the finger has left
const AWAKE: Duration = Duration::from_secs(4);

pub struct Pace {
    next: RefCell<Option<(Instant, Box<dyn Fn() + Send>)>>,
    last: Cell<Instant>,
    worked: Cell<Duration>,
    drew: Cell<Duration>,
    awake_until: Cell<Instant>,
    /// A video plays: it needs its thirty pictures a second
    pub plays: Cell<bool>,
}

/// The time of the processor that all threads of this process have had
pub fn worked() -> Duration {
    let mut time = libc::timespec { tv_sec: 0, tv_nsec: 0 };
    // SAFETY: it is ours to write to
    unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut time) };
    Duration::new(time.tv_sec as u64, time.tv_nsec as u32)
}

/// What works for the page lets the rest go first: the thread that draws and
/// hears the finger, and the shell. Every page brings new threads
pub fn pages_go_last() {
    for thread in std::fs::read_dir("/proc/self/task").into_iter().flatten().flatten() {
        let name = std::fs::read_to_string(thread.path().join("comm")).unwrap_or_default();
        let theirs = ["Script#", "StyleThread", "JS Helper", "Parse:", "WW:"].iter().any(|n| name.starts_with(n));
        if let (true, Ok(id)) = (theirs, thread.file_name().to_string_lossy().parse()) {
            // SAFETY: only numbers, and a thread that is gone does no harm
            unsafe { libc::setpriority(libc::PRIO_PROCESS, id, 5) };
        }
    }
}

impl Default for Pace {
    fn default() -> Self {
        let now = Cell::new(Instant::now());
        let none = Cell::default();
        Self { next: RefCell::default(), last: now.clone(), worked: none.clone(), drew: none, awake_until: now, plays: Cell::default() }
    }
}

impl Pace {
    pub fn touched(&self) {
        self.awake_until.set(Instant::now() + AWAKE);
        if let Some((due, _)) = &mut *self.next.borrow_mut() {
            *due = (*due).min(self.last.get() + STEP);
        }
    }

    /// The last picture took so long, most of it perhaps on the graphics chip
    pub fn drew(&self, time: Duration) {
        self.drew.set(time);
    }

    pub fn turn(&self) {
        if let Some((_, start)) = self.next.borrow_mut().take_if(|(due, _)| *due <= Instant::now()) {
            start();
        }
    }

    pub fn next(&self) -> Option<Instant> {
        self.next.borrow().as_ref().map(|(due, _)| *due)
    }
}

impl RefreshDriver for Pace {
    fn observe_next_frame(&self, start: Box<dyn Fn() + Send + 'static>) {
        let (now, worked) = (Instant::now(), worked());
        let took = (worked - self.worked.replace(worked)).max(self.drew.get());
        let rested = now - self.last.replace(now) > LONGEST * 2;
        let free = rested || now < self.awake_until.get();
        let longest = if self.plays.get() { STEP * 4 } else { LONGEST };
        let wait = if free { STEP } else { (took * 3).clamp(STEP, longest) };
        self.next.replace(Some((now + wait, start)));
    }
}

#[test]
fn a_big_step_waits_until_a_touch() {
    let pace = Pace::default();
    pace.drew(Duration::from_secs(1));
    pace.observe_next_frame(Box::new(|| {}));
    std::thread::sleep(STEP * 2);
    pace.turn();
    assert!(pace.next().is_some());
    pace.touched();
    pace.turn();
    assert!(pace.next().is_none());
}
