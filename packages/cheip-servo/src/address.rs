/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Addresses: what was typed in the bar, and the files behind an address.
use std::path::{Path, PathBuf};

use url::Url;

/// The page of a new tab and of an empty address: the same as Cheip Web's
pub const HOME: &str = "https://html.duckduckgo.com/html/";
const SEARCH_LITE: &str = "https://html.duckduckgo.com/html/?q=";
const SEARCH_FULL: &str = "https://duckduckgo.com/?q=";

/// The address for what was typed: an address as it is, `site.com` with https
/// in front, and anything else is searched for
pub fn from_typed(text: &str, lite: bool) -> Url {
    let text = text.trim();
    let address = if text.is_empty() {
        HOME.to_owned()
    } else if text.contains("://") || text.starts_with("about:") {
        text.to_owned()
    } else if text.contains('.') && !text.contains(char::is_whitespace) {
        format!("https://{text}")
    } else {
        String::new()
    };
    match Url::parse(&address) {
        Ok(url) => url,
        _ => search(text, lite),
    }
}

fn search(words: &str, lite: bool) -> Url {
    let engine = if lite { SEARCH_LITE } else { SEARCH_FULL };
    let words: String = url::form_urlencoded::byte_serialize(words.as_bytes()).collect();
    Url::parse(&format!("{engine}{words}")).expect("the search page has an address")
}

/// Files a browser keeps instead of showing: asked for on the address alone,
/// before anything is loaded. Whatever else Servo cannot show is found out once
/// it has answered
const KEPT: &[&str] = &[
    "apk", "apkm", "apks", "xapk", "zip", "7z", "rar", "tar", "gz", "tgz", "xz", "bz2", "zst",
    "iso", "img", "deb", "rpm", "exe", "msi", "dmg", "jar", "bin", "pdf", "epub", "doc", "docx",
    "xls", "xlsx", "ppt", "pptx", "odt", "ods", "odp", "torrent", "mp3", "m4a", "ogg", "opus",
    "flac", "wav", "mp4", "mkv", "webm", "avi", "mov",
];

pub fn is_file(url: &Url) -> bool {
    matches!(url.scheme(), "http" | "https")
        && Path::new(url.path())
            .extension()
            .and_then(|e| e.to_str())
            .is_some_and(|e| KEPT.contains(&e.to_ascii_lowercase().as_str()))
}

/// What to call a downloaded file: the name the site gave it (the
/// Content-Disposition header), or the end of its address
pub fn file_name(url: &Url, disposition: &str) -> String {
    let given = disposition_name(disposition);
    let last = || {
        let part = url.path_segments()?.rfind(|s| !s.is_empty())?;
        Some(unescape(part))
    };
    let name = given.or_else(last).unwrap_or_default();
    // a name, never a path; nothing hidden, nothing longer than a disk takes
    let name = name.rsplit(['/', '\\']).next().unwrap_or_default();
    let name: String = name.chars().filter(|c| !c.is_control()).collect();
    let name = name.trim().trim_start_matches('.');
    if name.is_empty() {
        return "download".into();
    }
    shorten(name, 200)
}

/// `name` in at most `most` bytes, keeping its extension
fn shorten(name: &str, most: usize) -> String {
    if name.len() <= most {
        return name.to_owned();
    }
    let (stem, end) = match name.rfind('.') {
        Some(dot) if name.len() - dot <= 12 => name.split_at(dot),
        _ => (name, ""),
    };
    let mut cut = most.saturating_sub(end.len()).min(stem.len());
    while !stem.is_char_boundary(cut) {
        cut -= 1;
    }
    format!("{}{end}", &stem[..cut])
}

/// The name in `attachment; filename="x.zip"; filename*=UTF-8''x.zip`: the one
/// with the star first, it can be written in any alphabet
fn disposition_name(header: &str) -> Option<String> {
    let mut plain = None;
    for part in split_outside_quotes(header) {
        let Some((key, value)) = part.split_once('=') else {
            continue;
        };
        let value = value.trim();
        match key.trim().to_ascii_lowercase().as_str() {
            "filename*" => {
                let text = value.splitn(3, '\'').nth(2)?;
                return Some(unescape(text));
            }
            "filename" => {
                let value = value.trim_matches('"').replace("\\\"", "\"");
                plain = Some(value);
            }
            _ => {}
        }
    }
    plain.filter(|n| !n.is_empty())
}

fn split_outside_quotes(text: &str) -> Vec<&str> {
    let (mut parts, mut from, mut quoted, mut last) = (Vec::new(), 0, false, ' ');
    for (i, c) in text.char_indices() {
        match c {
            '"' if last != '\\' => quoted = !quoted,
            ';' if !quoted => {
                parts.push(&text[from..i]);
                from = i + 1;
            }
            _ => {}
        }
        last = c;
    }
    parts.push(&text[from..]);
    parts
}

fn unescape(text: &str) -> String {
    let (bytes, mut out, mut i) = (text.as_bytes(), Vec::new(), 0);
    while i < bytes.len() {
        let hex = |k: usize| bytes.get(k).and_then(|b| (*b as char).to_digit(16));
        match (bytes[i], hex(i + 1), hex(i + 2)) {
            (b'%', Some(a), Some(b)) => {
                out.push((a * 16 + b) as u8);
                i += 3;
            }
            (byte, ..) => {
                out.push(byte);
                i += 1;
            }
        }
    }
    String::from_utf8_lossy(&out).into_owned()
}

/// `folder/name`, or `folder/name (1)` when that is taken
pub fn free_path(folder: &Path, name: &str) -> PathBuf {
    let path = folder.join(name);
    let (stem, end) = match name.rfind('.') {
        Some(dot) if dot > 0 => name.split_at(dot),
        _ => (name, ""),
    };
    let taken = |p: &Path| p.exists() || part(p).exists();
    if !taken(&path) {
        return path;
    }
    (1..)
        .map(|n| folder.join(format!("{stem} ({n}){end}")))
        .find(|p| !taken(p))
        .expect("a number that is not taken")
}

/// Where a file is written until it is whole
pub fn part(path: &Path) -> PathBuf {
    let mut name = path.file_name().unwrap_or_default().to_owned();
    name.push(".part");
    path.with_file_name(name)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn typed(text: &str) -> String {
        from_typed(text, true).to_string()
    }

    #[test]
    fn what_was_typed() {
        assert_eq!(typed(""), HOME);
        assert_eq!(typed(" https://a.b/c?d#e "), "https://a.b/c?d#e");
        assert_eq!(typed("servo.org/blog"), "https://servo.org/blog");
        assert_eq!(typed("about:blank"), "about:blank");
        assert_eq!(typed("cheip os"), format!("{SEARCH_LITE}cheip+os"));
        assert_eq!(typed("what is 1.5 + 2?"), format!("{SEARCH_LITE}what+is+1.5+%2B+2%3F"));
        assert_eq!(typed("cuaca"), format!("{SEARCH_LITE}cuaca"));
        assert_eq!(typed("http://"), format!("{SEARCH_LITE}http%3A%2F%2F"));
        assert_eq!(from_typed("kopi", false).as_str(), format!("{SEARCH_FULL}kopi"));
    }

    #[test]
    fn files_are_kept() {
        let file = |s: &str| is_file(&Url::parse(s).unwrap());
        assert!(file("https://a.b/x/app-1.2.APK?token=1"));
        assert!(file("http://a.b/book.pdf#page=2"));
        assert!(!file("https://a.b/zip"));
        assert!(!file("https://a.zip/"));
        assert!(!file("https://a.b/page.html?file=x.zip"));
        assert!(!file("file:///x.zip"));
    }

    #[test]
    fn names_of_files() {
        let url = Url::parse("https://a.b/c/lagu%20baru.mp3?x=1").unwrap();
        let name = |header: &str| file_name(&url, header);
        assert_eq!(name(""), "lagu baru.mp3");
        assert_eq!(name("attachment"), "lagu baru.mp3");
        assert_eq!(name("attachment; filename=x.zip"), "x.zip");
        assert_eq!(name("attachment; filename=\"a; b.zip\"; size=3"), "a; b.zip");
        assert_eq!(name("attachment; filename=x; filename*=UTF-8''%C3%A9.zip"), "\u{e9}.zip");
        assert_eq!(name("attachment; filename=\"../../.ssh/x\""), "x");
        assert_eq!(name("attachment; filename=\"..\""), "download");
        assert_eq!(file_name(&Url::parse("https://a.b/").unwrap(), ""), "download");
        let long = name(&format!("attachment; filename={}.tar", "\u{e9}".repeat(300)));
        assert!(long.len() <= 200 && long.ends_with("\u{e9}.tar"));
    }

    #[test]
    fn a_taken_name_gets_a_number() {
        let folder = std::env::temp_dir().join(format!("cheip-servo-{}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        assert_eq!(free_path(&folder, "a.zip"), folder.join("a.zip"));
        std::fs::write(folder.join("a.zip"), "").unwrap();
        std::fs::write(folder.join("a (1).zip.part"), "").unwrap();
        assert_eq!(free_path(&folder, "a.zip"), folder.join("a (2).zip"));
        std::fs::remove_dir_all(&folder).unwrap();
    }
}
