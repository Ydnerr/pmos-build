/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! The line to the shell: $XDG_RUNTIME_DIR/cheip-web.sock, one JSON object per
//! line both ways, the same as Cheip Web's. The bar, the tabs, the address
//! field and the keyboard are the shell's; this program shows the page.
use std::io::{BufRead, BufReader, ErrorKind, Write};
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::Duration;

use serde_json::{Value, json};

pub enum Heard {
    /// A shell has connected
    Hello,
    Command(Value),
    /// It is gone
    Bye,
}

type Lines = Arc<Mutex<Vec<(u64, UnixStream)>>>;

pub struct Shell {
    path: PathBuf,
    lines: Lines,
}

pub fn path() -> PathBuf {
    let folder = std::env::var_os("XDG_RUNTIME_DIR").unwrap_or_else(|| "/tmp".into());
    Path::new(&folder).join("cheip-web.sock")
}

/// Give the address to the browser that is already open. False: there is none
pub fn hand_over(path: &Path, address: Option<&str>) -> bool {
    let Ok(mut open) = UnixStream::connect(path) else {
        return false;
    };
    let Some(address) = address else { return true };
    let sent = writeln!(open, "{}", json!({ "new_tab": address }));
    // it reads the line before the connection ends
    sent.and_then(|()| open.shutdown(std::net::Shutdown::Write)).is_ok()
}

impl Shell {
    /// `heard` is called on threads of its own
    pub fn listen(
        path: PathBuf,
        heard: impl Fn(Heard) + Clone + Send + 'static,
    ) -> std::io::Result<Shell> {
        match std::fs::remove_file(&path) {
            Err(e) if e.kind() != ErrorKind::NotFound => return Err(e),
            _ => {}
        }
        let socket = UnixListener::bind(&path)?;
        let lines = Lines::default();
        let open = lines.clone();
        std::thread::Builder::new()
            .name("shell".into())
            .spawn(move || {
                for (id, stream) in socket.incoming().flatten().enumerate() {
                    let Ok(reader) = stream.try_clone() else {
                        continue;
                    };
                    // a shell that stopped reading must not stop the browser
                    let _ = stream.set_write_timeout(Some(Duration::from_secs(2)));
                    lock(&open).push((id as u64, stream));
                    let (open, heard) = (open.clone(), heard.clone());
                    std::thread::spawn(move || {
                        heard(Heard::Hello);
                        read(reader, &heard);
                        lock(&open).retain(|(other, _)| *other != id as u64);
                        heard(Heard::Bye);
                    });
                }
            })?;
        Ok(Shell { path, lines })
    }

    /// Somebody is there to answer a question
    pub fn listening(&self) -> bool {
        !lock(&self.lines).is_empty()
    }

    pub fn send(&self, message: &Value) {
        let line = format!("{message}\n");
        lock(&self.lines).retain_mut(|(_, shell)| shell.write_all(line.as_bytes()).is_ok());
    }

    /// The browser ends: the next one makes its own
    pub fn close(&self) {
        let _ = std::fs::remove_file(&self.path);
    }
}

fn lock(lines: &Lines) -> MutexGuard<'_, Vec<(u64, UnixStream)>> {
    lines.lock().unwrap_or_else(|e| e.into_inner())
}

/// A line that says nothing we know never stops the browser
fn read(stream: UnixStream, heard: &impl Fn(Heard)) {
    for line in BufReader::new(stream).split(b'\n') {
        let Ok(line) = line else { return };
        match serde_json::from_slice(&line) {
            Ok(command) => heard(Heard::Command(command)),
            Err(e) => eprintln!("a line from the shell: {e}"),
        }
    }
}
