Shortcuts with Alt, Ctrl or Shift did nothing when a mouse button, a macro key or a tool like `xdotool` sent them. A mouse button set to Alt+←, for example, didn't go back. They now work.

### Kind

- [x] Fix: something was broken and now works as intended
- [ ] New or changed: a feature, or a change to how something looks or works

### Changes

- **A shortcut goes by the modifiers held at the press** (`pressed_with` in `src/ui/actions.rs`, used for the shortcuts there and for Ctrl+F, Ctrl+Shift+F and Ctrl+A). A button that sends Alt+← lets go of Alt within the same frame, and `i.modifiers` only has how the frame ended: no Alt. The key's own event has what was held when it went down. Pressed by hand, everything works as before.

### Checked

- [x] `cargo clippy --locked --all-targets -- -D warnings`
- [x] `cargo test --locked`, with a new test for a shortcut that starts and ends within one frame
- Ran the app on: Ubuntu 24.04, X11 (openbox)
- Account: signed out
- What I tried: opened Explore and ran `xdotool key alt+Left`. Before: it stays on Explore. After: it goes back to Home. I first saw it on a phone with Linux, whose Back gesture sends Alt+← this way.
