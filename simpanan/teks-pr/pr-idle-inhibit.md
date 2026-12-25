## What

The screen stays on while an app plays a video.

## Why

A video in a Linux app went dark after the screen timeout, and the phone slept a moment later: the shell only counts touches. Players ask for the screen to stay on with the Wayland idle-inhibit protocol, from the start of a video to its pause, and the compositor did not offer it.

Only the app on screen counts: music in the background, or a player left open behind another app, does not keep the screen on. When the video stops, the timeout starts again.

## How it was tested

Device and version: Redmi 4A (xiaomi-rolex), Cheip OS 0.6.46 with this change

What you saw: a video in a Linux app keeps the screen on past the timeout. Paused, the screen goes off as usual.

On main of 0.6.46 it compiles for the phone (`--features device`) and the shell's tests pass. Nothing on the screen changes, so there are no screenshots.

- [ ] I license this under GPL-3.0-or-later
