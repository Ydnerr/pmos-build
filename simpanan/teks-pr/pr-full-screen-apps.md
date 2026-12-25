## What

An app that asks for full screen gets the whole screen, and the phone turns on its side for it.

## Why

The full screen button of a video player did nothing: the compositor answered the request and left the window as it was, upright under the status bar, with the picture between two black bars.

Now the status bar goes away and the phone lies on its side however it is held, as with the video apps of Android. It comes back when the app leaves full screen, or when you leave the app. Once the phone is held the way the screen is, the sensor takes over again, so turning it upright ends it too. A tablet keeps the way it stands.

It works for the videos of Cheip Web as well: the engine asks the same way.

## How it was tested

Device and version: Redmi 4A (xiaomi-rolex), Cheip OS 0.6.46 with this change

What you saw: the full screen button of a video in a Linux app turns the screen on its side, over the whole of it. Pressed again, or left with Home, it is upright again.

On main of 0.6.46 it compiles for the phone (`--features device`) and the shell's tests pass.

| Before, after the button | After |
|---|---|
| ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/675fc9683a128ebc12abc64da16aafd00f2cc724/sesudah/tegak/full/01-app.png) | ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/675fc9683a128ebc12abc64da16aafd00f2cc724/sesudah/miring/full/02-full.png) |

- [x] UI change: before and after screenshots attached
- [ ] I license this under GPL-3.0-or-later
