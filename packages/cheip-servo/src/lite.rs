/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Lite, the browser's default: the biggest ad and tracking networks are not
//! asked for anything. Each one is scripts, frames and pictures the phone does
//! not download, parse or draw. The same lists as Cheip Web's.

const BLOCK: &[&str] = &[
    "doubleclick.net", "googlesyndication.com", "googleadservices.com", "google-analytics.com",
    "googletagmanager.com", "googletagservices.com", "adservice.google.", "pagead2.",
    "amazon-adsystem.com", "adnxs.com", "criteo.com", "criteo.net", "taboola.com", "outbrain.com",
    "scorecardresearch.com", "quantserve.com", "moatads.com", "rubiconproject.com",
    "pubmatic.com", "openx.net", "casalemedia.com", "adsrvr.org", "smartadserver.com", "teads.tv",
    "yieldmo.com", "facebook.net", "hotjar.com", "mixpanel.com", "segment.io", "branch.io",
    "adform.net", "bidswitch.net", "3lift.com", "sharethrough.com", "media.net", "zemanta.com",
    "mgid.com", "revcontent.com", "adcolony.com", "applovin.com", "unityads.", "chartbeat.com",
    "newrelic.com", "nr-data.net", "optimizely.com", "crwdcntrl.net", "everesttech.net",
    "demdex.net", "omtrdc.net", "2mdn.net", "imasdk.googleapis.com", "ads.yahoo.com",
    "advertising.com", "adition.com", "seedtag.com", "onetag-sys.com",
];

/// The most common cookie banners and ad boxes, not drawn at all
pub const HIDE: &str = "#onetrust-banner-sdk, #CybotCookiebotDialog, .qc-cmp2-container, \
    #didomi-host, .fc-consent-root, #cookie-law-info-bar, .cc-window, #usercentrics-root, \
    .adsbygoogle, ins.adsbygoogle, [id^=google_ads_iframe], .ad-slot, .advertisement \
    { display: none !important; }";

/// The network in the list `host` belongs to
fn network(host: &str) -> Option<&'static str> {
    let labels = std::iter::once(0).chain(host.match_indices('.').map(|(dot, _)| dot + 1));
    let ends: Vec<&str> = labels.map(|at| &host[at..]).collect();
    BLOCK.iter().copied().find(|network| {
        ends.iter().any(|end| {
            // "pagead2." is the beginning of a name, "criteo.com" all of it
            if network.ends_with('.') { end.starts_with(network) } else { end == network }
        })
    })
}

/// A page on `page` asks for something from `host`: not in Lite, when it is an
/// ad or a tracker and the page is not that network's own
pub fn blocked(host: &str, page: &str) -> bool {
    network(host).is_some_and(|asked| network(page) != Some(asked))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ads_are_not_asked_for() {
        let page = "www.detik.com";
        assert!(blocked("securepubads.g.doubleclick.net", page));
        assert!(blocked("criteo.com", page));
        assert!(blocked("pagead2.googlesyndication.com", page));
        assert!(blocked("adservice.google.co.id", page));
        assert!(!blocked("cdn.detik.net.id", page));
        assert!(!blocked("notcriteo.com", page));
        assert!(!blocked("criteo.com.example.org", page));
        assert!(!blocked("www.google.com", page));
        assert!(!blocked("", page));
    }

    #[test]
    fn their_own_pages_open() {
        assert!(!blocked("static.hotjar.com", "www.hotjar.com"));
        assert!(blocked("static.hotjar.com", "www.criteo.com"));
    }
}
