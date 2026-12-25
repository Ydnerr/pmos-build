## What

A Share button in Files, for the selected files and for the photo, video or document that is open. It lists the paired Bluetooth devices; a notification follows each file and says at the end whether it got there.

## Why

Without a cable or an account there was no way to get a photo from the phone to another one.

obexd of BlueZ does the sending (Object Push, what every phone and computer takes). It runs as the user and the session bus starts it the first time it is needed, so there is nothing new in cheip-helper and nothing runs until a file is sent. The shell talks to it with the D-Bus client of the music card (`mpris.rs`, #398), which can now also start a program and hand over a dictionary. New dependency: `bluez-obexd` (328 KiB).

## How it was tested

Device and version: Redmi 4A (xiaomi-rolex), Cheip OS 0.6.46 with this change

What you saw: a photo arrives on an Android phone, and when that phone refuses it the notification says so.

Also against a stand-in for obexd on a real dbus-daemon: two files one after the other, a file the other side refuses, a device that is not there. It compiles for the phone (`--features device`) and the shell's tests pass.

| Before | After | Share | Files selected |
|---|---|---|---|
| ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/89cc5a1e60f05fa91b81ddbbe93c846e6fe68411/sebelum/tegak/files/26-photo.png) | ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/89cc5a1e60f05fa91b81ddbbe93c846e6fe68411/sesudah/tegak/files/26-photo.png) | ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/1839bc8aedeb68eaf3ce14edf7774914ec7e8e19/tegak/27-photo-share.png) | ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/1839bc8aedeb68eaf3ce14edf7774914ec7e8e19/apps/02-apps-files-select.png) |

| Sideways, before | After | Share |
|---|---|---|
| ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/89cc5a1e60f05fa91b81ddbbe93c846e6fe68411/sebelum/miring/files/26-photo.png) | ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/89cc5a1e60f05fa91b81ddbbe93c846e6fe68411/sesudah/miring/files/26-photo.png) | ![](https://raw.githubusercontent.com/Ydnerr/pmos-build/1839bc8aedeb68eaf3ce14edf7774914ec7e8e19/miring/27-photo-share.png) |

- [x] UI change: before and after screenshots attached
- [ ] I license this under GPL-3.0-or-later

### System app only

- [x] The issue "Working on an app" it comes from: #412
- [x] Branch updated from the latest main
- [x] Follows [docs/SYSTEM-APPS.md](https://github.com/cheipstudio-cmyk/cheip-os/blob/main/docs/SYSTEM-APPS.md): Theme colours, `@tr` words, upright and sideways screenshots
