## What

The browser no longer turns its GPU drawing off for good after one start that was cut short.

## Why

A GPU start leaves a file until the first page is shown. If the file is still there at the next start, the browser takes it for a GPU that does not work and goes back to the CPU for good, without a word: "Faster scrolling (GPU)" is off from then on. But the file is also there when the browser is closed, or the phone switched off, while that first page is loading.

Now it takes two starts in a row that never showed a page. A GPU that really fails costs one more start.

## How it was tested

Device and version: Redmi 4A (xiaomi-rolex), Cheip OS 0.6.46 with this change

What you saw: on my phone the option was off and I had never touched it; it is on by default. With this change I open the browser, close it at once and open it again: the option stays on. With the switch off github.com scrolls at 16 fps, with it on at 36 to 40.

- [ ] I license this under GPL-3.0-or-later
