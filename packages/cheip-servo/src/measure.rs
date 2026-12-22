/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Memory: the phones this runs on have one or two gigabytes of it.
use std::collections::BTreeMap;

use servo::profile_traits::mem::{MemoryReportResult, ReportKind};

/// jemalloc for a small memory: two arenas and not four for every core, and what
/// is freed goes back to the system at once
#[unsafe(export_name = "_rjem_malloc_conf")]
pub static MALLOC_CONF: &[u8; 45] = b"narenas:2,dirty_decay_ms:0,muzzy_decay_ms:0\0\0";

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
