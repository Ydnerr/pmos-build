## What

A paired phone or computer can send files here with Bluetooth. The phone asks whether to take them, a notification follows each file, and it ends up in Downloads. The first yes is good for all that comes in one go, as on Android. A device that is not paired is refused without a question.

## Why

The other half of #SHARE. The shell registers as the agent of obexd, which asks before it takes anything. That happens the first time Bluetooth is on, so a phone that never uses Bluetooth never starts it, and there is no timer.

Two things obexd wants, checked in its source:

- the only answer that is a no is its own `Rejected` error. Any other error, or none within a minute, lets the file in, so the question closes itself with a no after 50 seconds
- it writes in its own folder only, so the shell moves the file to Downloads when it is complete, under a free name. The sender does not choose the folder

## How it was tested

Device and version: Redmi 4A (xiaomi-rolex), Cheip OS 0.6.46 with this change

What you saw: three pictures from an Android phone in one go, with one question. Declined, or left without an answer, that phone says they were not sent.

Also against a stand-in for obexd on a real dbus-daemon: a device that is not paired, a transfer that breaks off, a name with `../` in it, a name that is there already. It compiles for the phone (`--features device`) and the shell's tests pass.

| Upright | Sideways |
|---|---|
| ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/2389a6c9fd373a5410e336900be029a44782fee6/tegak/27-photo-share.png) | ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/2389a6c9fd373a5410e336900be029a44782fee6/miring/27-photo-share.png) |

- [x] UI change: before and after screenshots attached
- [ ] I license this under GPL-3.0-or-later

### System app only

- [x] The issue "Working on an app" it comes from: #412
- [x] Branch updated from the latest main
- [x] Follows [docs/SYSTEM-APPS.md](https://github.com/cheipstudio-cmyk/cheip-os/blob/main/docs/SYSTEM-APPS.md): Theme colours, `@tr` words, upright and sideways screenshots
