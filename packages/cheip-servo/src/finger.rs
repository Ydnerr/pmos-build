/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Fingers. Servo scrolls, clicks and zooms from them by itself. What it does
//! not do is select text: hold a word to take it, then move to take more, as on
//! Android. Servo selects words for a mouse, on a double click, so a finger that
//! stays still on text becomes one (select.js is the page's side of it).
use std::time::Duration;

use servo::{
    DevicePoint, InputEvent, InputEventId, InputEventResult, MouseButton, MouseButtonAction,
    MouseButtonEvent, MouseLeftViewportEvent, MouseMoveEvent, TouchEvent, TouchEventType, TouchId,
    TouchPointerType, WebView,
};
use winit::event::TouchPhase;

use crate::engine::{Alarm, Engine};

const SELECT: &str = include_str!("select.js");
/// So long a finger stays still to take a word
const HOLD: Duration = Duration::from_millis(450);
/// And this far it may tremble, in points
const STILL: f32 = 10.0;
/// The shell shows a bar for the selection, not all of the text
const SHOWN: usize = 2000;

#[derive(Clone, Copy, Default, PartialEq)]
enum Step {
    /// Scrolling, several fingers, or none: all Servo's
    #[default]
    Free,
    /// One finger is down and has not moved: a tap, or it stays
    Still,
    /// It stayed. The page is asked whether there is text under it
    Asked,
    /// It holds a word. For Servo it is a mouse now
    Holding,
}

#[derive(Clone, Copy, Default)]
pub struct Finger {
    down: u32,
    id: i32,
    from: DevicePoint,
    at: DevicePoint,
    step: Step,
    /// The first of its events: the page may want the finger for itself
    landed: Option<InputEventId>,
    /// Once Servo is done with this one there may be more text selected
    reach: Option<InputEventId>,
    /// And with this one the selection is made
    lifted: Option<InputEventId>,
}

impl Engine {
    pub fn touch(&self, phase: TouchPhase, id: i32, at: DevicePoint) {
        self.pace.touched();
        let view = self.view();
        let mut finger = self.finger.get();
        let ours = finger.id == id && finger.step != Step::Free;
        let kind = match phase {
            TouchPhase::Started => {
                self.tapped();
                finger.down += 1;
                finger.step = if finger.down == 1 { Step::Still } else { Step::Free };
                (finger.id, finger.from, finger.at) = (id, at, at);
                self.wake_after(HOLD, Alarm::Hold);
                TouchEventType::Down
            }
            TouchPhase::Moved => {
                if ours {
                    finger.at = at;
                }
                if ours && finger.step == Step::Holding {
                    let moved = InputEvent::MouseMove(MouseMoveEvent::new(at.into()));
                    finger.reach = Some(view.notify_input_event(moved));
                    self.finger.set(finger);
                    return;
                }
                let far = (at - finger.from).length() > STILL * self.scale();
                if ours && far {
                    finger.step = Step::Free;
                }
                TouchEventType::Move
            }
            TouchPhase::Ended | TouchPhase::Cancelled => {
                self.tapped();
                finger.down = finger.down.saturating_sub(1);
                if ours && finger.step == Step::Holding {
                    finger.step = Step::Free;
                    finger.lifted = Some(self.mouse(&view, MouseButtonAction::Up, finger.at));
                    self.finger.set(finger);
                    return;
                }
                if ours {
                    finger.step = Step::Free;
                    // a tap somewhere else lets the selection go
                    self.wake_after(Duration::from_millis(250), Alarm::Selection);
                }
                match phase {
                    TouchPhase::Ended => TouchEventType::Up,
                    _ => TouchEventType::Cancel,
                }
            }
        };
        let event = self.finger_event(&view, kind, id, at);
        if phase == TouchPhase::Started {
            finger.landed = Some(event);
        }
        self.finger.set(finger);
    }

    fn finger_event(&self, view: &WebView, kind: TouchEventType, id: i32, at: DevicePoint) -> InputEventId {
        let touch = TouchEvent::new(kind, TouchId(id), at.into(), TouchPointerType::Touch);
        view.notify_input_event(InputEvent::Touch(touch))
    }

    fn mouse(&self, view: &WebView, action: MouseButtonAction, at: DevicePoint) -> InputEventId {
        let button = MouseButtonEvent::new(action, MouseButton::Primary, at.into());
        view.notify_input_event(InputEvent::MouseButton(button))
    }

    /// The finger has been down for as long as a hold takes
    pub fn held(&self) {
        let mut finger = self.finger.get();
        if finger.step != Step::Still {
            return;
        }
        finger.step = Step::Asked;
        self.finger.set(finger);
        let view = self.view();
        let points = view.device_pixels_per_css_pixel().get();
        let (x, y) = (finger.from.x / points, finger.from.y / points);
        self.ask_page(&view, format!("{SELECT}('hold', {x}, {y})"), |engine, view, text| {
            let mut finger = engine.finger.get();
            if text.is_empty() {
                return;
            }
            if finger.step != Step::Asked {
                // it moved or left while the page was looking
                return engine.ask_page(view, format!("{SELECT}('release')"), |_, _, _| {});
            }
            // from here on it neither clicks nor scrolls
            engine.finger_event(view, TouchEventType::Cancel, finger.id, finger.at);
            engine.mouse(view, MouseButtonAction::Down, finger.from);
            engine.mouse(view, MouseButtonAction::Up, finger.from);
            finger.reach = Some(engine.mouse(view, MouseButtonAction::Down, finger.from));
            finger.step = Step::Holding;
            engine.finger.set(finger);
        });
    }

    /// Servo and the page are done with an event
    pub fn event_done(&self, view: &WebView, event: InputEventId, result: InputEventResult) {
        let mut finger = self.finger.get();
        let event = Some(event);
        if finger.landed == event {
            finger.landed = None;
            // a slider, a map, a game: the page takes the finger from here
            if result.contains(InputEventResult::DefaultPrevented) && finger.step != Step::Holding {
                finger.step = Step::Free;
            }
        } else if finger.reach == event {
            finger.reach = None;
            self.read_selection(view, "text");
        } else if finger.lifted == event {
            finger.lifted = None;
            // the mouse leaves: nothing stays lit under a finger that is gone
            let left = MouseLeftViewportEvent::default();
            view.notify_input_event(InputEvent::MouseLeftViewport(left));
            self.read_selection(view, "release");
        } else {
            return;
        }
        self.finger.set(finger);
    }

    /// Do something with the selection of the page, and tell the shell what it is
    /// after that
    pub fn read_selection(&self, view: &WebView, what: &str) {
        self.ask_page(view, format!("{SELECT}('{what}')"), |engine, _, text| {
            engine.selected(&text);
        });
    }

    /// Copy the selection and let it go
    pub fn copy_selection(&self) {
        self.ask_page(&self.view(), format!("{SELECT}('take')"), |engine, _, text| {
            if !text.is_empty() {
                engine.copy(text);
            }
            engine.selected("");
        });
    }

    pub fn selected(&self, text: &str) {
        let shown: String = text.chars().take(SHOWN).collect();
        if *self.selection.borrow() != shown {
            self.tell(serde_json::json!({ "selection": shown }));
            self.selection.replace(shown);
        }
    }
}
