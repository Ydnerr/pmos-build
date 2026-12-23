/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

/// The libraries that are loaded, Mesa and the C++ library, find our malloc()
/// before the C library's (src/memory.rs)
fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    let ours = ["malloc", "calloc", "realloc", "free", "aligned_alloc", "memalign", "posix_memalign", "malloc_usable_size"];
    for name in ours {
        println!("cargo:rustc-link-arg=-Wl,--export-dynamic-symbol={name}");
    }
}
