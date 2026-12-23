/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! How often a page that moves by itself is drawn. Servo draws an animation as
//! fast as it can, 120 times a second if the phone lets it: styles, layout and
//! picture, all of it again each time. One thing that turns somewhere on a page
//! kept every core of the phone busy for as long as the page was open.
//!
//! So an animation gets a part of the time. What one step of it took says how
//! long the next one has to wait: a small one still runs smoothly, a big one
//! runs slower, and the phone stays cool and answers. A finger on the page puts
//! an end to that, until some time after it has left.
use std::cell::{Cell, RefCell};
use std::time::{Duration, Instant};

use servo::RefreshDriver;

/// The time Servo has to prepare a step before the screen is ready for it
const STEP: Duration = Duration::from_millis(8);
/// Of the time of one core, an animation gets one part in this many
const PARTS: u32 = 3;
/// But no longer than this between two steps: whatever else has changed on the
/// page is shown with them
const LONGEST: Duration = Duration::from_millis(200);
/// So long after a touch nothing waits. A page goes on scrolling when the
/// finger has left
const AWAKE: Duration = Duration::from_secs(4);

struct Next {
    asked: Instant,
    due: Instant,
    start: Box<dyn Fn() + Send>,
}

pub struct Pace {
    next: RefCell<Vec<Next>>,
    awake_until: Cell<Instant>,
    /// The time all threads had worked at the last step, and when that was
    before: Cell<(Instant, Duration)>,
    /// What the last picture took until the screen had it. The threads may have
    /// had little to do in that time, and the graphics chip all the more
    drew: Cell<Duration>,
}

/// The time of the processor that this process has had, on all of its threads
pub fn worked() -> Duration {
    let mut time = libc::timespec { tv_sec: 0, tv_nsec: 0 };
    // SAFETY: it is ours to write to
    unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut time) };
    Duration::new(time.tv_sec as u64, time.tv_nsec as u32)
}

/// How long the next step of an animation waits, after one that took so long
fn wait(took: Duration) -> Duration {
    (took * PARTS).clamp(STEP, LONGEST)
}

/// The threads that work for the page let everybody else go first: the one that
/// draws and hears the finger, and the rest of the phone. New ones come with
/// every page
pub fn pages_go_last() {
    const THEIRS: [&str; 5] = ["Script#", "StyleThread", "JS Helper", "Parse:", "WW:"];
    for thread in std::fs::read_dir("/proc/self/task").into_iter().flatten().flatten() {
        let name = std::fs::read_to_string(thread.path().join("comm")).unwrap_or_default();
        let id = thread.file_name().to_string_lossy().parse();
        if let Ok(id) = id
            && THEIRS.iter().any(|theirs| name.starts_with(theirs))
        {
            // SAFETY: two numbers. A thread that is gone by now is no harm
            unsafe { libc::setpriority(libc::PRIO_PROCESS, id, 5) };
        }
    }
}

impl Default for Pace {
    fn default() -> Self {
        let now = Instant::now();
        Self {
            next: RefCell::default(),
            awake_until: Cell::new(now),
            before: Cell::new((now, worked())),
            drew: Cell::default(),
        }
    }
}

impl Pace {
    /// The page is touched, or written on
    pub fn touched(&self) {
        self.awake_until.set(Instant::now() + AWAKE);
        for next in self.next.borrow_mut().iter_mut() {
            next.due = next.due.min(next.asked + STEP);
        }
    }

    pub fn drew(&self, time: Duration) {
        self.drew.set(time);
    }

    /// Begin the steps whose time has come
    pub fn turn(&self) {
        let now = Instant::now();
        let due: Vec<Next> = self.next.borrow_mut().extract_if(.., |next| next.due <= now).collect();
        due.into_iter().for_each(|next| (next.start)());
    }

    pub fn next(&self) -> Option<Instant> {
        self.next.borrow().iter().map(|next| next.due).min()
    }
}

impl RefreshDriver for Pace {
    fn observe_next_frame(&self, start: Box<dyn Fn() + Send + 'static>) {
        let (now, worked) = (Instant::now(), worked());
        let (then, before) = self.before.replace((now, worked));
        // after a rest there is no last step to go by
        let follows = now - then < LONGEST * 2;
        let took = if follows { (worked - before).max(self.drew.get()) } else { Duration::ZERO };
        let wait = if now < self.awake_until.get() { STEP } else { wait(took) };
        self.next.borrow_mut().push(Next { asked: now, due: now + wait, start });
    }
}

#[cfg(test)]
mod tests {
    use std::sync::Arc;
    use std::sync::atomic::{AtomicU32, Ordering};

    use super::*;

    #[test]
    fn a_big_step_waits_longer_but_not_for_ever() {
        assert_eq!(wait(Duration::ZERO), STEP);
        assert_eq!(wait(Duration::from_millis(2)), STEP);
        assert_eq!(wait(Duration::from_millis(20)), Duration::from_millis(60));
        assert_eq!(wait(Duration::from_secs(3)), LONGEST);
    }

    #[test]
    fn a_touch_starts_what_waits() {
        let pace = Pace::default();
        let begun = Arc::new(AtomicU32::new(0));
        let count = begun.clone();
        pace.drew(Duration::from_secs(1));
        pace.observe_next_frame(Box::new(move || {
            count.fetch_add(1, Ordering::Relaxed);
        }));
        std::thread::sleep(STEP * 2);
        pace.turn();
        assert_eq!(begun.load(Ordering::Relaxed), 0);
        assert!(pace.next().is_some());
        pace.touched();
        pace.turn();
        assert_eq!(begun.load(Ordering::Relaxed), 1);
        assert_eq!(pace.next(), None);
    }
}
