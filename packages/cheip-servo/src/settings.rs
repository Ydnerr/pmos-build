/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Servo's settings for a phone.
use servo::{PrefValue, Preferences, Servo, UserAgentPlatform};

/// Around the field that is typed in Servo draws three points of black. A thinner
/// line in blue, as elsewhere; what a site says about it goes first.
///
/// A site without its scripts (plain.rs) is full of things that turn and shimmer
/// until a script takes them away, and the phone would draw them for ever: once
/// is enough. Not never, some texts are only there when they have faded in
pub const LOOK: &str = ":focus-visible { outline: 2px solid #1a73e8; } \
    :root[servo-scripts-off] *, :root[servo-scripts-off] ::before, :root[servo-scripts-off] ::after \
    { animation-iteration-count: 1 !important; }";

/// `desk`: a tablet, which gets the pages sites make for computers. Settings in
/// CHEIP_SERVO_PREFS="layout_threads=1|user_agent=..." go over these
pub fn preferences(desk: bool) -> Preferences {
    let mut prefs = Preferences::default();
    // Sites go by this name. The one for a phone gets their small pages, and
    // those say how wide they want to be
    let platform = if desk { UserAgentPlatform::Desktop } else { UserAgentPlatform::Android };
    prefs.user_agent = platform.to_user_agent_string();
    prefs.viewport_meta_enabled = !desk;
    // Every page behind the back button stays in memory whole, twenty of them
    // unless told otherwise (and see keep_pages)
    prefs.session_history_max_length = 1;
    // The phone is held in every direction: no colors on the edges of letters
    prefs.gfx_subpixel_text_antialiasing_enabled = false;
    // What Servo has and leaves off, because it is not finished. Without these
    // the scripts of many sites stop, or their pages come out wrong
    prefs.dom_async_clipboard_enabled = true;
    prefs.dom_composition_event_enabled = true;
    prefs.dom_exec_command_enabled = true;
    prefs.dom_fontface_enabled = true;
    prefs.dom_indexeddb_enabled = true;
    prefs.dom_intersection_observer_enabled = true;
    prefs.dom_offscreen_canvas_enabled = true;
    prefs.dom_permissions_enabled = true;
    prefs.dom_storage_manager_api_enabled = true;
    prefs.dom_visual_viewport_enabled = true;
    prefs.layout_css_aspect_ratio_enabled = true;
    prefs.layout_css_columns_enabled = true;
    prefs.layout_css_container_queries_enabled = true;
    prefs.layout_css_font_variations_enabled = true;
    prefs.layout_css_writing_mode_enabled = true;
    // Icons made with mask-image (patches/0009)
    stylo_static_prefs::set_pref!("layout.css.masking.enabled", true);
    // The colors of gradients in SVG (patches/0022)
    stylo_static_prefs::set_pref!("layout.css.svg-properties.enabled", true);

    let given = std::env::var("CHEIP_SERVO_PREFS").unwrap_or_default();
    for pair in given.split('|').filter(|pair| !pair.is_empty()) {
        let (name, value) = pair.split_once('=').unwrap_or((pair, "true"));
        prefs.set_value(name, PrefValue::from_booleanish_str(value));
    }
    prefs
}

/// How many pages stay whole behind the back button. The others load again
pub fn keep_pages(servo: &Servo, pages: i64) {
    servo.set_preference("session_history_max_length", PrefValue::Int(pages));
}
