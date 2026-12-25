## What

The Redmi 4A tells the shell that it draws with the GPU: `CHEIP_RENDERER=gpu` in its `shell.env`.

## Why

The plain Skia and FemtoVG backends do not say so, and without it the processor copies every frame of the browser, of Android and of Linux apps. It also keeps the browser from drawing with the GPU. The Pixel 3a XL (google-bonito) does the same. Not set when the shell itself draws on the CPU.

On top of #405, which changes the same file: the last commit is the new one.

## How it was tested

Device and version: Redmi 4A (xiaomi-rolex), Cheip OS 0.6.46 with this change

What you saw: a Linux app that draws with GL scrolled at 20 fps or less, now it is smooth. The browser scrolls github.com at 36 to 40 fps instead of 16. Android runs with it too: a download and an install from its store went through.

- [ ] I license this under GPL-3.0-or-later

### Device port only

- [x] Only files inside `devices/xiaomi-rolex/`
- [x] It boots on my device and I can test new builds
