# pmos-build

GitHub Actions workflows that build Cheip OS (and plain postmarketOS) images
for the Xiaomi Redmi 4A (`rolex`, MSM8917). The phone boots with lk2nd; only
`userdata` is flashed:

```
fastboot flash userdata qcom-msm89x7.img
```

Never flash aboot, sbl, rpm, tz or modem.

## Workflows

- `build-cheip-rolex.yml`: Cheip OS image. Run it from **Actions → Build
  Cheip OS rolex → Run workflow**; the image is the `cheip-rolex` artifact.
- `build-pmos-rolex.yml`: plain postmarketOS image, for comparison.
- `build-aeri.yml`: Aeri, a YouTube Music app, as a package (below).

## What the Cheip build adds for rolex

- **Kernel** (job `kernel-wcn36xx`, built from the pmaports source):
  - Wi-Fi: wcn36xx `BTC_EXECUTION_MODE=2`, `ENABLE_DYNAMIC_RA_START_RATE=0`
    (packet loss gone; reported as nura/pmaports#5127).
  - Battery: CW2015 asks the SMB358 charger directly when it is not linked
    in the DTB, so the percentage climbs while charging.
  - `CONFIG_PM_DEBUG`, `CONFIG_PM_SLEEP_DEBUG` (suspend debugging).
  - Source: shallow `git clone` of the tag, then the `kernel-src` release,
    then a direct download (codeload often answers 429).
- **Device tree**: touch (FocalTech), SMB358 charger and CW2015 gauge.
- **Audio**: UCM speaker + headphones at boot, speaker/headphones follow the
  jack, volume slider on RX1/RX2 (speaker up to 0 dB, headphones +15 dB).
- **Bluetooth**: receive files into `~/Downloads`, send from Files.
- **Sleep**: suspend after the screen goes off, wake every 10 minutes for
  notifications (`/etc/cheip/suspend-wake`), touch rebind after wake.
- **Quick settings and volume keys**: a few Cheip shell fixes.

## Aeri (YouTube Music), beta

`packages/ytm-rs` is [Aeri](https://github.com/grapedjuice/ytm-rs) (GPL-3.0),
changed for this phone: `0001-phone-layout.patch` (tabs along the bottom,
controls for a thumb) and `0002-musl.patch` (yt-dlp from Alpine).

- `build-aeri.yml` builds the package on an ARM runner and runs it on a screen
  the size of the phone's. On the branch `aeri` it also tests the shell with
  every patch, and runs Aeri inside Cheip's own compositor.
- `build-cheip-rolex.yml` puts it in the image (input `aeri`). When the package
  does not build, the image is made without it.
- `patches/shell/aeri.patch` is the shell's part. It goes on last.
- `tools/aeri-cheip.sh` installs it on a phone that is already running.

## Own media files in the image

Every file attached to the release tagged **`media`** is copied into the
image: audio to `~/Music`, video to `~/Videos`, pictures to `~/Pictures`,
anything else to `~/Downloads`. Keep it small: files that do not fit in the
rootfs are skipped.
