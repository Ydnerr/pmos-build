On Linux computers with an ARM processor, songs that need yt-dlp didn't play: the app downloaded yt-dlp's build for Intel and AMD, which doesn't start there. It now downloads the ARM one, as it already does for QuickJS and Node.

### Kind

- [x] Fix: something was broken and now works as intended
- [ ] New or changed: a feature, or a change to how something looks or works

### Changes

- **ARM Linux gets its own yt-dlp build** (`ASSET` in `src/ytdlp.rs`): `yt-dlp_linux_aarch64`. Every other Linux computer still gets `yt-dlp_linux`.

### Checked

- [x] `cargo clippy --locked --all-targets -- -D warnings`
- [x] `cargo test --locked`
- Ran the app on: not for this change. My ARM device has Alpine Linux, where yt-dlp's own builds don't start at all, so I checked the download itself on an ARM machine with Ubuntu 24.04.
- What I tried: `cargo test --locked -- --ignored ytdlp_and_quickjs_fetch`, which downloads yt-dlp and QuickJS and starts both. Before: `Exec format error`. After: it passes.

### Not covered

- A computer that already has the wrong build keeps it until the weekly update of yt-dlp replaces it.
- The releases have no ARM build for Linux, so this is for people who build the app themselves.
