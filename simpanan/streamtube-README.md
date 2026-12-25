<div align="center">
  <img src="assets/logo.png" alt="Stream Tube" width="96">
  <h1>Stream Tube for phones</h1>
  <p><strong>YouTube on a Linux phone, without a browser and without Android.</strong></p>
</div>

> **This is a changed version, and a beta.** [Stream Tube](https://github.com/Avaneesh-Inamdar/Stream-Tube-Desktop) is made by Avaneesh Inamdar and its contributors, for Windows, Linux and Android. This branch gives the Linux app a layout for phones, and makes it run on graphics cards with OpenGL ES 3.0 only. It is not an official release: please report problems with the phone version [here](https://github.com/Ydnerr/Rolex_cheip_build/issues), not to the original. First changed on December 24, 2026, on top of commit [`827325d`](https://github.com/Avaneesh-Inamdar/Stream-Tube-Desktop/commit/827325dbe9fe034adea365f48c9e83e24452905f); every change is a commit of its own in this branch.

<table>
  <tr>
    <td align="center"><img src="docs/phone/search.jpg" width="230" alt="Search: the kinds of results as a row of buttons, a video as a card as wide as the screen, and the tabs at the bottom"><br>Search</td>
    <td align="center"><img src="docs/phone/video.jpg" width="230" alt="A video at the top of its page with its buttons on it, and its description under it"><br>A video</td>
    <td align="center"><img src="docs/phone/settings.jpg" width="230" alt="Quality, speed, subtitles and more in a sheet from the bottom"><br>Its settings</td>
  </tr>
  <tr>
    <td align="center" colspan="3"><img src="docs/phone/full-screen.jpg" width="640" alt="The same video over the whole screen, on its side"><br>Full screen</td>
  </tr>
</table>

Taken in Cheip OS' own compositor, at the size of a Redmi 4A's screen. The film is *Big Buck Bunny* (c) Blender Foundation, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

## Where it runs

On a Redmi 4A so far (Snapdragon 425, Adreno 308, 2 GB of RAM), with [Cheip OS](https://github.com/cheipstudio-cmyk/cheip-os) on postmarketOS edge. Nobody has tried another phone or another shell yet.

In Cheip OS, four things need changes to its shell that it does not have yet: the screen turns for a full-screen video, it stays on, the X of picture in picture closes the app, and an app that starts to play pauses the other one.

## What is different

- **Layout:** search on top, Home, Shorts, Subscriptions and You at the bottom, the video fixed at the top of its page, menus and comments in sheets from the bottom. For windows whose shorter side is under 480 points; on a larger one it looks as before.
- **Graphics:** OpenGL ES 3.0 is enough, as on an Adreno 3xx, and plain boxes and pictures cost it little.
- **Video:** it starts at 480p, and every quality the video has can be chosen. The processor decodes it (VP9), the graphics card does the colours and the scaling. Ambient mode and the automatic crop of black bars rest while it does. On the Redmi 4A a 1080p video of 30 pictures a second drops none, also while its page scrolls, and the app takes a little over half of the processor then.
- **Scrolling:** a page is painted a little past the screen, and up to there a scroll only moves it. So it goes on while a video plays. A finger scrolls as far as on Android.
- **Sound:** in the format of the sound card, which is opened again when it refuses to play. On phones where one app at a time can have it, it goes to the app that plays.

All that the app can do is in [the original's README](https://github.com/Avaneesh-Inamdar/Stream-Tube-Desktop#readme).

## Install

[Rolex_cheip_build](https://github.com/Ydnerr/Rolex_cheip_build#stream-tube-youtube) makes the package: fork it, run **Build Stream Tube (package)** in its Actions, and after about 15 minutes download `streamtube-apk`. It is an Alpine package for a 64-bit phone with postmarketOS edge, not an Android app. On the phone:

```sh
sudo apk add --allow-untrusted ./streamtube-*.apk
```

It is signed with a key made for that one build, so apk needs `--allow-untrusted`. `sudo apk del streamtube` removes it. In Cheip OS its icon comes with [the changes to the shell](https://github.com/Ydnerr/Rolex_cheip_build/tree/main/patches/shell).

## Build it yourself

On a 64-bit ARM machine with Alpine edge, not on the phone:

```sh
sudo apk add git build-base cargo clang-dev fontconfig-dev freetype-dev libxkbcommon-dev libxcb-dev wayland-dev
```

```sh
git clone -b phone https://github.com/Ydnerr/Stream-Tube-Desktop && cd Stream-Tube-Desktop && cargo fetch --locked
```

rquickjs has bindings for musl, but not under the name that Alpine gives to it:

```sh
for d in ~/.cargo/registry/src/*/rquickjs-sys-*/src/bindings; do ln -sf aarch64-unknown-linux-musl.rs "$d/aarch64-alpine-linux-musl.rs"; done
```

```sh
cargo build --release --locked
```

Copy `target/release/streamtube` to the phone. What it needs there, with postmarketOS edge:

```sh
sudo apk add mpv-libs mesa-egl mesa-gles libxkbcommon-x11 font-roboto font-dejavu font-noto-emoji
```

```sh
FD_MESA_DEBUG=inorder ./streamtube
```

`FD_MESA_DEBUG=inorder` is for an Adreno 3xx: without it the screen flickers black at a touch.

## License

MIT, as the original: [LICENSE](LICENSE).
