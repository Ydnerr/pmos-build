/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! The open tabs, as many as you like: only the last pages stay loaded, the
//! others keep their address and title and load again when you go back to them.
//! They are kept in tabs.json, the same file as Cheip Web's, so changing the
//! engine keeps the tabs.
use std::path::Path;

use serde_json::{Value, json};

use crate::address::HOME;

pub struct Tab<View> {
    pub address: String,
    pub title: String,
    /// The page, while it is loaded
    pub view: Option<View>,
    /// Where it was sent and is not yet: what the bar shows meanwhile
    pub going: Option<String>,
    /// Something was asked for and no site has answered yet
    pub asked: bool,
    pub loading: bool,
    /// How far it is, 0 to 1
    pub progress: f64,
    /// The last time it was on screen: bigger is later
    seen: u64,
}

impl<View> Tab<View> {
    pub fn new(address: &str) -> Self {
        Tab {
            address: address.into(),
            title: String::new(),
            view: None,
            going: None,
            asked: false,
            loading: false,
            progress: 1.0,
            seen: 0,
        }
    }

    /// On its way: Servo speaks up when a site answers, and that takes a while
    pub fn ask(&mut self) {
        (self.asked, self.loading, self.progress) = (true, true, 0.05);
    }

    /// Nothing is on its way any more
    pub fn rest(&mut self) {
        (self.asked, self.loading, self.progress, self.going) = (false, false, 1.0, None);
    }

    /// A page that another one has opened
    pub fn opened(view: View) -> Self {
        Tab {
            view: Some(view),
            ..Tab::new("about:blank")
        }
    }
}

pub struct Tabs<View> {
    list: Vec<Tab<View>>,
    cur: usize,
    clock: u64,
}

impl<View: Clone + PartialEq> Tabs<View> {
    /// The tabs of last time, or one with the first page. There is always one
    pub fn load(file: &Path) -> Self {
        let saved: Value = std::fs::read(file)
            .ok()
            .and_then(|text| serde_json::from_slice(&text).ok())
            .unwrap_or_default();
        let text = |tab: &Value, name: &str| tab[name].as_str().unwrap_or_default().to_owned();
        let mut list: Vec<Tab<View>> = saved["tabs"]
            .as_array()
            .into_iter()
            .flatten()
            .map(|tab| Tab {
                title: text(tab, "title"),
                ..Tab::new(Some(text(tab, "url")).filter(|u| !u.is_empty()).as_deref().unwrap_or(HOME))
            })
            .collect();
        if list.is_empty() {
            list.push(Tab::new(HOME));
        }
        let cur = saved["cur"].as_u64().unwrap_or(0) as usize;
        Tabs {
            cur: cur.min(list.len() - 1),
            list,
            clock: 0,
        }
    }

    /// Written whole or not at all: the phone may go off at any time
    pub fn save(&self, file: &Path) -> std::io::Result<()> {
        let new = file.with_extension("json.tmp");
        std::fs::write(&new, json!({ "tabs": self.rows(), "cur": self.cur }).to_string())?;
        std::fs::rename(new, file)
    }

    /// The tabs as the shell and the file have them
    pub fn rows(&self) -> Vec<Value> {
        let named = |t: &Tab<View>| if t.title.is_empty() { t.address.clone() } else { t.title.clone() };
        self.list.iter().map(|t| json!({ "title": named(t), "url": t.address })).collect()
    }

    pub fn cur(&self) -> usize {
        self.cur
    }

    pub fn len(&self) -> usize {
        self.list.len()
    }

    pub fn current(&self) -> &Tab<View> {
        &self.list[self.cur]
    }

    pub fn current_mut(&mut self) -> &mut Tab<View> {
        &mut self.list[self.cur]
    }

    /// The tab a page is in
    pub fn of(&mut self, view: &View) -> Option<&mut Tab<View>> {
        self.list.iter_mut().find(|t| t.view.as_ref() == Some(view))
    }

    pub fn find(&self, is_it: impl Fn(&View) -> bool) -> Option<View> {
        self.list.iter().filter_map(|t| t.view.as_ref()).find(|view| is_it(view)).cloned()
    }

    pub fn position(&self, view: &View) -> Option<usize> {
        self.list.iter().position(|t| t.view.as_ref() == Some(view))
    }

    /// Put a tab on screen: the pages to hide
    pub fn select(&mut self, at: usize) -> Vec<View> {
        self.cur = at.min(self.list.len() - 1);
        self.clock += 1;
        self.list[self.cur].seen = self.clock;
        let others = self.list.iter().enumerate().filter(|(i, _)| *i != self.cur);
        others.filter_map(|(_, t)| t.view.clone()).collect()
    }

    /// A new tab at the end. It is not on screen yet
    pub fn open(&mut self, tab: Tab<View>) -> usize {
        self.list.push(tab);
        self.list.len() - 1
    }

    /// Close a tab: its page, if it was loaded, and the tab to go to
    pub fn close(&mut self, at: usize) -> Option<(Option<View>, usize)> {
        if at >= self.list.len() {
            return None;
        }
        let gone = self.list.remove(at);
        if self.list.is_empty() {
            self.list.push(Tab::new(HOME));
        }
        let next = if at > self.cur { self.cur } else { self.cur.saturating_sub(1) };
        self.cur = next.min(self.list.len() - 1);
        Some((gone.view, self.cur))
    }

    /// The pages that have to go so that `most` stay loaded, the one on screen
    /// among them: those not looked at for the longest time
    pub fn let_go(&mut self, most: usize) -> Vec<View> {
        let mut loaded: Vec<usize> = (0..self.list.len())
            .filter(|i| *i != self.cur && self.list[*i].view.is_some())
            .collect();
        loaded.sort_by_key(|i| self.list[*i].seen);
        let away = (loaded.len() + 1).saturating_sub(most.max(1));
        loaded[..away]
            .iter()
            .filter_map(|i| {
                self.list[*i].rest();
                self.list[*i].view.take()
            })
            .collect()
    }

    /// Every page, when the browser ends
    pub fn take_all(&mut self) -> Vec<View> {
        self.list.iter_mut().filter_map(|t| t.view.take()).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn with(n: usize) -> Tabs<usize> {
        let mut tabs = Tabs::load(Path::new("/nothing"));
        for i in 0..n {
            let at = if i == 0 { 0 } else { tabs.open(Tab::new(&format!("https://{i}/"))) };
            tabs.select(at);
            tabs.current_mut().view = Some(i);
        }
        tabs
    }

    #[test]
    fn there_is_always_a_tab() {
        let mut tabs = with(1);
        assert_eq!(tabs.current().address, HOME);
        assert_eq!(tabs.close(0), Some((Some(0), 0)));
        assert_eq!((tabs.len(), tabs.current().address.as_str()), (1, HOME));
        assert_eq!(tabs.close(5), None);
    }

    #[test]
    fn closing_goes_to_the_one_before() {
        let mut tabs = with(4);
        assert_eq!(tabs.close(3), Some((Some(3), 2)));
        assert_eq!(tabs.close(0), Some((Some(0), 1)));
        assert_eq!(tabs.current().view, Some(2));
        tabs.select(0);
        assert_eq!(tabs.close(1), Some((Some(2), 0)));
    }

    #[test]
    fn the_oldest_pages_go() {
        let mut tabs = with(4);
        tabs.select(0);
        assert_eq!(tabs.let_go(2), [1, 2]);
        assert_eq!(tabs.position(&3), Some(3));
        assert_eq!(tabs.let_go(2), [0; 0]);
        assert_eq!(tabs.let_go(0), [3]);
        assert_eq!(tabs.current().view, Some(0));
    }

    #[test]
    fn they_are_there_next_time() {
        let file = std::env::temp_dir().join(format!("cheip-tabs-{}.json", std::process::id()));
        let mut tabs = with(3);
        tabs.select(1);
        tabs.current_mut().title = "Satu".into();
        tabs.save(&file).unwrap();
        let again = Tabs::<usize>::load(&file);
        assert_eq!((again.len(), again.cur()), (3, 1));
        assert_eq!((again.current().title.as_str(), again.current().address.as_str()), ("Satu", "https://1/"));
        assert_eq!(again.current().view, None);
        // Cheip Web's own file, and one that broke
        std::fs::write(&file, r#"{"tabs": [{"title": "", "url": ""}], "cur": 7}"#).unwrap();
        assert_eq!(Tabs::<usize>::load(&file).current().address, HOME);
        std::fs::write(&file, "{").unwrap();
        assert_eq!(Tabs::<usize>::load(&file).len(), 1);
        std::fs::remove_file(&file).unwrap();
    }
}
