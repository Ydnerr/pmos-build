## What

The cross build uses clang 23 (from apt.llvm.org) instead of Ubuntu's clang 18.

## Why

Alpine edge moved to GCC 16.2. The sysroot has its C++ headers, and clang 18 does not get through them, so every build with Skia stops at the first file:

```
bits/atomic_wait.h:358:29: error: no matching constructor for initialization of '__detail::__wait_args'
bits/stl_iterator.h:1337:19: error: member access into incomplete type
```

That is the 32-bit shell of release.yml and the Skia build of shell-dev.yml. clang 23 is the one Alpine has next to that GCC. bindgen takes its libclang too.

## How it was tested

Device and version: GitHub Actions (ubuntu-24.04, the scripts of this repository). It only changes how the shell is built.

What you saw: main of today and this branch, both for 32-bit phones, [in one run](https://github.com/Ydnerr/pmos-build/actions/runs/51593280284). main stops with the errors above, this branch gives the shell. With #397 the 64-bit one builds too.

- [ ] I license this under GPL-3.0-or-later
