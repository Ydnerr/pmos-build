/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Sites that open without their scripts, because somebody chose so. On a phone
//! with a slow processor the scripts are most of what a page takes, and a file
//! on GitHub or an article is whole without them. Buttons and signing in are
//! gone too, so it is chosen for one site at a time.
use std::cell::RefCell;
use std::collections::BTreeSet;
use std::path::PathBuf;
use std::rc::Rc;

use servo::{PrefValue, Servo, UserContentManager, UserScript};

pub struct Plain {
    file: PathBuf,
    sites: RefCell<BTreeSet<String>>,
    /// Marks their pages as they open: Servo hides `<noscript>` without it
    mark: RefCell<Option<Rc<UserScript>>>,
}

/// `host` is the site, or a part of it (news.site.com)
fn part_of(site: &str, host: &str) -> bool {
    host.strip_suffix(site).is_some_and(|rest| rest.is_empty() || rest.ends_with('.'))
}

impl Plain {
    /// The choices of last time: names of sites with a space between them
    pub fn load(file: PathBuf) -> Self {
        let text = std::fs::read_to_string(&file).unwrap_or_default();
        let sites = text.split_ascii_whitespace().map(str::to_owned).collect();
        Self { file, sites: RefCell::new(sites), mark: RefCell::default() }
    }

    pub fn holds(&self, host: &str) -> bool {
        self.sites.borrow().iter().any(|site| part_of(site, host))
    }

    /// Whether that changes anything
    pub fn set(&self, host: &str, plain: bool) -> bool {
        if host.is_empty() || self.holds(host) == plain {
            return false;
        }
        let mut sites = self.sites.borrow_mut();
        if plain {
            sites.insert(host.strip_prefix("www.").unwrap_or(host).to_owned());
        } else {
            sites.retain(|site| !part_of(site, host));
        }
        drop(sites);
        if let Err(e) = std::fs::write(&self.file, self.names()) {
            eprintln!("cheip-servo: {}: {e}", self.file.display());
        }
        true
    }

    fn names(&self) -> String {
        let sites = self.sites.borrow();
        sites.iter().map(String::as_str).collect::<Vec<_>>().join(" ")
    }

    /// Servo goes by them for every page it opens from now on
    pub fn tell(&self, servo: &Servo, rules: &UserContentManager) {
        servo.set_preference("dom_script_disabled_hosts", PrefValue::Str(self.names()));
        if let Some(mark) = self.mark.take() {
            rules.remove_script(mark);
        }
        if self.sites.borrow().is_empty() {
            return;
        }
        let sites = serde_json::to_string(&*self.sites.borrow()).unwrap_or_default();
        let mark = Rc::new(UserScript::new(
            format!(
                "if ({sites}.some(s => ('.' + location.hostname).endsWith('.' + s))) \
                 document.documentElement.setAttribute('servo-scripts-off', '');"
            ),
            None,
        ));
        rules.add_script(mark.clone());
        self.mark.replace(Some(mark));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_site_at_a_time() {
        let file = std::env::temp_dir().join(format!("cheip-servo-plain-{}", std::process::id()));
        let plain = Plain::load(file.clone());
        assert!(!plain.holds("github.com"));
        assert!(plain.set("www.github.com", true));
        assert!(!plain.set("github.com", true));
        assert!(plain.set("m.detik.com", true));
        assert!(!plain.set("", true));
        for (host, holds) in [
            ("github.com", true),
            ("gist.github.com", true),
            ("notgithub.com", false),
            ("detik.com", false),
            ("m.detik.com", true),
        ] {
            assert_eq!(plain.holds(host), holds, "{host}");
        }
        // kept for the next time
        assert_eq!(Plain::load(file.clone()).names(), "github.com m.detik.com");
        // and a part of the site is as good as all of it to have them back
        assert!(plain.set("gist.github.com", false));
        assert_eq!(plain.names(), "m.detik.com");
        std::fs::remove_file(file).unwrap();
    }
}
