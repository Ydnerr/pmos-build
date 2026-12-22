/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! Keys as the window gets them, for Servo. Both name them as the W3C does, so
//! the names are what goes over.
use servo::{Code, Key, KeyState, KeyboardEvent, Location, Modifiers, NamedKey};
use winit::event::{ElementState, KeyEvent};
use winit::keyboard::{
    Key as Pressed, KeyCode, KeyLocation, ModifiersState, NamedKey as Named, PhysicalKey,
};

pub fn for_servo(event: &KeyEvent, held: ModifiersState) -> KeyboardEvent {
    let key = match &event.logical_key {
        Pressed::Character(text) => Key::Character(text.to_string()),
        Pressed::Named(Named::Space) => Key::Character(" ".into()),
        Pressed::Named(Named::Super) => Key::Named(NamedKey::Meta),
        Pressed::Named(named) => {
            Key::Named(format!("{named:?}").parse().unwrap_or(NamedKey::Unidentified))
        }
        _ => Key::Named(NamedKey::Unidentified),
    };
    let code = match event.physical_key {
        PhysicalKey::Code(KeyCode::SuperLeft) => Code::MetaLeft,
        PhysicalKey::Code(KeyCode::SuperRight) => Code::MetaRight,
        PhysicalKey::Code(code) => format!("{code:?}").parse().unwrap_or(Code::Unidentified),
        PhysicalKey::Unidentified(_) => Code::Unidentified,
    };
    let state = match event.state {
        ElementState::Pressed => KeyState::Down,
        ElementState::Released => KeyState::Up,
    };
    let location = match event.location {
        KeyLocation::Standard => Location::Standard,
        KeyLocation::Left => Location::Left,
        KeyLocation::Right => Location::Right,
        KeyLocation::Numpad => Location::Numpad,
    };
    KeyboardEvent::new_without_event(state, key, code, location, modifiers(held), event.repeat, false)
}

fn modifiers(held: ModifiersState) -> Modifiers {
    let mut all = Modifiers::empty();
    all.set(Modifiers::CONTROL, held.control_key());
    all.set(Modifiers::SHIFT, held.shift_key());
    all.set(Modifiers::ALT, held.alt_key());
    all.set(Modifiers::META, held.super_key());
    all
}
