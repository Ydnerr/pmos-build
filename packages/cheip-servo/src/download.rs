/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Files. Servo shows pages and has nothing to keep a file with, so they are
//! fetched here, over Servo's own connections: the same certificates, the same
//! cookies. A thread for each; what it needs to know it asks the window's thread.
use std::error::Error;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::mpsc::{Sender, channel};
use std::time::{Duration, Instant};

use http::header::{self, HeaderName};
use http_body_util::{BodyExt, Empty};
use hyper::body::Incoming;
use net::connector::{
    CACertificates, CertificateErrorOverrideManager, create_http_client, create_tls_config,
};
use url::Url;

use crate::address;

/// Nothing at all for this long: the connection is gone
const SILENCE: Duration = Duration::from_secs(60);

pub struct Wanted {
    pub id: u64,
    pub url: Url,
    /// The page it was asked for on
    pub from: Option<Url>,
    pub user_agent: String,
    /// Only the address looks like a file: it may be a page all the same
    pub guessed: bool,
}

pub enum Told {
    /// Which cookies go to this address?
    Cookies(Url, Sender<String>),
    /// The site has the file and this is its name: which folder? None: no
    Where(u64, String, Sender<Option<PathBuf>>),
    /// It is a page after all
    Page(Url),
    Started { id: u64, name: String },
    /// `part` is 0 to 1
    Progress { id: u64, name: String, part: f64, bytes: u64 },
    Done { id: u64, path: PathBuf },
    Failed { id: u64, why: String },
}

pub fn start(wanted: Wanted, tell: impl Fn(Told) + Send + 'static) {
    let id = wanted.id;
    let run = move || {
        if let Err(why) = net::async_runtime::spawn_blocking_task(fetch(&wanted, &tell)) {
            eprintln!("download {id}: {why}");
            tell(Told::Failed { id, why });
        }
    };
    if let Err(e) = std::thread::Builder::new().name("download".into()).spawn(run) {
        eprintln!("download {id}: {e}");
    }
}

async fn fetch(wanted: &Wanted, tell: &impl Fn(Told)) -> Result<(), String> {
    let (url, answer) = ask(wanted, tell).await?;
    let said = |name: HeaderName| {
        let value = answer.headers().get(name);
        value.map(|v| String::from_utf8_lossy(v.as_bytes()).into_owned()).unwrap_or_default()
    };
    let kind = said(header::CONTENT_TYPE).to_ascii_lowercase();
    let disposition = said(header::CONTENT_DISPOSITION);
    let size: Option<u64> = said(header::CONTENT_LENGTH).parse().ok();
    let to_keep = disposition.trim_start().to_ascii_lowercase().starts_with("attachment");
    if wanted.guessed && !to_keep && is_page(&kind) {
        tell(Told::Page(wanted.url.clone()));
        return Ok(());
    }

    let name = with_ending(address::file_name(&url, &disposition), &kind);
    let (send, folder) = channel();
    tell(Told::Where(wanted.id, name.clone(), send));
    let Ok(Some(folder)) = folder.recv() else {
        return Ok(());
    };
    std::fs::create_dir_all(&folder).map_err(|e| e.to_string())?;
    let path = address::free_path(&folder, &name);
    let name = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
    let id = wanted.id;
    tell(Told::Started { id, name: name.clone() });

    let part = address::part(&path);
    let written = write(answer.into_body(), &part, size, |bytes| {
        let part = size.filter(|s| *s > 0).map_or(0.0, |s| bytes as f64 / s as f64);
        tell(Told::Progress { id, name: name.clone(), part: part.min(1.0), bytes });
    })
    .await
    .and_then(|()| std::fs::rename(&part, &path).map_err(|e| e.to_string()));
    if let Err(why) = written {
        let _ = std::fs::remove_file(&part);
        return Err(why);
    }
    tell(Told::Done { id, path });
    Ok(())
}

/// Ask the site for it, wherever it sends us
async fn ask(
    wanted: &Wanted,
    tell: &impl Fn(Told),
) -> Result<(Url, http::Response<Incoming>), String> {
    let client = create_http_client(create_tls_config(
        CACertificates::Default,
        false,
        CertificateErrorOverrideManager::new(),
    ));
    let mut url = wanted.url.clone();
    for _ in 0..20 {
        url.set_fragment(None);
        let (send, cookies) = channel();
        tell(Told::Cookies(url.clone(), send));
        let cookies = cookies.recv().unwrap_or_default();
        let mut request = http::Request::get(url.as_str())
            .header(header::USER_AGENT, &wanted.user_agent)
            .header(header::ACCEPT, "*/*")
            // not packed on the way: the size it says is the size of the file
            .header(header::ACCEPT_ENCODING, "identity");
        if !cookies.is_empty() {
            request = request.header(header::COOKIE, cookies);
        }
        if let Some(from) = wanted.from.as_ref().and_then(|page| referrer(page, &url)) {
            request = request.header(header::REFERER, from);
        }
        let nothing = Empty::new().map_err(|never| match never {}).boxed();
        let request = request.body(nothing).map_err(|e| e.to_string())?;
        let answer = client.request(request).await.map_err(|e| reason(&e))?;
        let status = answer.status();
        if status.is_redirection() {
            let next = answer.headers().get(header::LOCATION);
            let next = next.and_then(|n| url.join(n.to_str().ok()?).ok());
            url = next
                .filter(|next| matches!(next.scheme(), "http" | "https"))
                .ok_or("The site points to nothing")?;
            continue;
        }
        if !status.is_success() {
            return Err(format!("The site answered {status}"));
        }
        return Ok((url, answer));
    }
    Err("The site sends us round in circles".into())
}

async fn write(
    mut body: Incoming,
    to: &Path,
    size: Option<u64>,
    progress: impl Fn(u64),
) -> Result<(), String> {
    let mut file = std::fs::File::create(to).map_err(|e| e.to_string())?;
    let (mut bytes, mut told) = (0, Instant::now());
    loop {
        let frame = tokio::time::timeout(SILENCE, body.frame()).await;
        let Some(frame) = frame.map_err(|_| "The site stopped sending")? else {
            break;
        };
        let frame = frame.map_err(|e| reason(&e))?;
        let Some(data) = frame.data_ref() else {
            continue;
        };
        file.write_all(data).map_err(|e| e.to_string())?;
        bytes += data.len() as u64;
        if told.elapsed() >= Duration::from_secs(1) {
            told = Instant::now();
            progress(bytes);
        }
    }
    if size.is_some_and(|size| bytes < size) {
        return Err("The connection ended too early".into());
    }
    file.sync_all().map_err(|e| e.to_string())
}

fn is_page(kind: &str) -> bool {
    kind.starts_with("text/html") || kind.starts_with("application/xhtml")
}

/// A name without an ending gets the one of its kind: `download` is an APK
fn with_ending(name: String, kind: &str) -> String {
    let kind = kind.split(';').next().unwrap_or_default().trim();
    if Path::new(&name).extension().is_some() || kind == "application/octet-stream" {
        return name;
    }
    match mime_guess::get_mime_extensions_str(kind).and_then(|e| e.first()) {
        Some(ending) => format!("{name}.{ending}"),
        None => name,
    }
}

/// What a page tells of itself when it asks for something: all of its address
/// on its own site, the name of the site elsewhere, nothing from https to http
fn referrer(page: &Url, to: &Url) -> Option<String> {
    let web = matches!(page.scheme(), "http" | "https");
    if !web || (page.scheme() == "https" && to.scheme() == "http") {
        return None;
    }
    if page.origin() != to.origin() {
        return Some(format!("{}/", page.origin().ascii_serialization()));
    }
    let mut page = page.clone();
    page.set_fragment(None);
    let _ = page.set_username("");
    let _ = page.set_password(None);
    Some(page.into())
}

/// The last of what an error says, the first is only "client error"
fn reason(error: &dyn Error) -> String {
    let mut error = error;
    while let Some(source) = error.source() {
        error = source;
    }
    error.to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn what_a_page_tells() {
        let url = |s: &str| Url::parse(s).unwrap();
        let tells = |a: &str, b: &str| referrer(&url(a), &url(b));
        let page = "https://u:p@a.b/c?d#e";
        assert_eq!(tells(page, "https://a.b/x").as_deref(), Some("https://a.b/c?d"));
        assert_eq!(tells(page, "https://x.y/").as_deref(), Some("https://a.b/"));
        assert_eq!(tells(page, "http://a.b/x"), None);
        assert_eq!(tells("file:///a", "https://a.b/x"), None);
    }

    #[test]
    fn a_file_has_an_ending() {
        let apk = "application/vnd.android.package-archive";
        assert_eq!(with_ending("download".into(), apk), "download.apk");
        assert_eq!(with_ending("a.bin".into(), apk), "a.bin");
        assert_eq!(with_ending("a".into(), "application/pdf; x=y"), "a.pdf");
        assert_eq!(with_ending("a".into(), "application/octet-stream"), "a");
        assert_eq!(with_ending("a".into(), ""), "a");
    }
}
