On Alpine Linux, Japanese, Chinese and Korean titles were rows of empty boxes, even with Noto Sans CJK installed. They now show as text.

### Kind

- [x] Fix: something was broken and now works as intended
- [ ] New or changed: a feature, or a change to how something looks or works

### Changes

- **Alpine's place for the font is in the list** (`CANDIDATES` in `src/theme.rs`). Its `font-noto-cjk` package installs `/usr/share/fonts/noto/NotoSansCJK-Regular.ttc`, and the list only had the folders other distributions use for that font.

### Checked

- [x] `cargo clippy --locked --all-targets -- -D warnings`
- [x] `cargo test --locked`
- Ran the app on: Alpine Linux edge (ARM, Wayland)
- Account: signed out
- What I tried: searched for 夜に駆ける with `font-noto-cjk` installed, before and after (below). The same line has been in my own build on a phone with postmarketOS, which is based on Alpine, and Japanese titles are readable there too.

### Screenshots

| Before | After |
|---|---|
| ![](SEBELUM) | ![](SESUDAH) |

### Not covered

- Without a font for these languages installed, the boxes stay: `apk add font-noto-cjk`.
