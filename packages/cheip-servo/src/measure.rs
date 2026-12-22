/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Memory: the phones this runs on have one or two gigabytes of it. And how
//! smooth it all is.
use std::collections::BTreeMap;
use std::time::{Duration, Instant};

use servo::profile_traits::mem::{MemoryReportResult, ReportKind};

/// jemalloc for a small memory: two arenas and not four for every core, and what
/// is freed goes back to the system within a second. At once was too soon: every
/// frame of a page that scrolls frees what the next one takes again
#[unsafe(export_name = "_rjem_malloc_conf")]
pub static MALLOC_CONF: &[u8; 48] = b"narenas:2,dirty_decay_ms:1000,muzzy_decay_ms:0\0\0";

/// What this process holds in memory, now and at its highest. "Its own" is what
/// the system cannot take back without swap: the rest is the program's file
pub fn now() -> String {
    let kb = |file: &str, name: &str| {
        let text = std::fs::read_to_string(file).unwrap_or_default();
        let line = text.lines().find_map(|l| l.strip_prefix(name).map(str::to_owned));
        line.and_then(|l| l.split_whitespace().next()?.parse::<u64>().ok()).unwrap_or(0)
    };
    let (status, smaps) = ("/proc/self/status", "/proc/self/smaps_rollup");
    format!(
        "{} MB, its own {} MB (highest {} MB)",
        kb(status, "VmRSS:") / 1024,
        (kb(smaps, "Pss_Anon:") + kb(smaps, "Pss_Shmem:")) / 1024,
        kb(status, "VmHWM:") / 1024
    )
}

/// The memory of the phone, in MB: all of it, and what is left
pub fn of_the_phone() -> (u64, u64) {
    let text = std::fs::read_to_string("/proc/meminfo").unwrap_or_default();
    let mb = |name: &str| {
        let line = text.lines().find_map(|l| l.strip_prefix(name));
        line.and_then(|l| l.split_whitespace().next()?.parse::<u64>().ok()).unwrap_or(u64::MAX) / 1024
    };
    (mb("MemTotal:"), mb("MemAvailable:"))
}

/// Servo's own report by its first names, the biggest first
pub fn print(result: &MemoryReportResult) {
    let mut sums = BTreeMap::<String, usize>::new();
    for r in result.results.iter().flat_map(|p| &p.reports) {
        let whole = matches!(r.kind, ReportKind::NonExplicitSize);
        let names = if whole { r.path.len() } else { r.path.len().min(3) };
        let name = r.path[..names].join(" / ");
        *sums.entry(if whole { format!("= {name}") } else { name }).or_default() += r.size;
    }
    let mut sums: Vec<_> = sums.into_iter().filter(|(_, size)| *size > 1 << 20).collect();
    sums.sort_by_key(|(_, size)| std::cmp::Reverse(*size));
    for (name, size) in sums.iter().take(40) {
        eprintln!("  memory {:5} MB  {name}", size >> 20);
    }
}

/// The frames since somebody asked last
pub struct Frames {
    count: u32,
    /// Between frames that follow each other, as while a page scrolls
    gaps: (u32, Duration),
    paint: Duration,
    show: Duration,
    longest: Duration,
    last: Option<Instant>,
    /// What all threads had worked before the first of them
    worked: Duration,
}

/// The time of the processor that this process has had, on all of its threads
fn worked() -> Duration {
    let text = std::fs::read_to_string("/proc/self/stat").unwrap_or_default();
    // the name before it can hold anything, a bracket too
    let after = text.rsplit(')').next().unwrap_or_default();
    let ticks: u64 = after.split_whitespace().skip(11).take(2).filter_map(|n| n.parse::<u64>().ok()).sum();
    // hundredths of a second, on every Linux there is
    Duration::from_millis(ticks * 10)
}

impl Default for Frames {
    fn default() -> Self {
        let none = Duration::ZERO;
        let worked = worked();
        Self { count: 0, gaps: (0, none), paint: none, show: none, longest: none, last: None, worked }
    }
}

impl Frames {
    /// One more: begun, painted, and handed over by now
    pub fn add(&mut self, began: Instant, painted: Instant) {
        let now = Instant::now();
        if let Some(gap) = self.last.map(|last| now - last)
            && gap < Duration::from_millis(250)
        {
            self.gaps.0 += 1;
            self.gaps.1 += gap;
            self.longest = self.longest.max(gap);
        }
        self.count += 1;
        self.paint += painted - began;
        self.show += now - painted;
        self.last = Some(now);
    }

    pub fn report(&self) -> serde_json::Value {
        let ms = |time: Duration, of: u32| (time.as_secs_f64() * 10_000.0 / f64::from(of.max(1))).round() / 10.0;
        let (gaps, time) = self.gaps;
        serde_json::json!({
            "count": self.count,
            // a second, while they follow each other
            "rate": (f64::from(gaps) / time.as_secs_f64().max(0.001) * 10.0).round() / 10.0,
            "paint_ms": ms(self.paint, self.count),
            "show_ms": ms(self.show, self.count),
            // on all threads together, painting among them
            "work_ms": ms(worked().saturating_sub(self.worked), self.count),
            "longest_ms": ms(self.longest, 1),
        })
    }
}
