/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

//! One allocator for everything in this process. Servo's own code uses jemalloc,
//! under names of its own. SpiderMonkey, which runs the scripts of pages, Mesa
//! and the C++ library call malloc(), and that is musl's: small, and made of one
//! lock that all threads wait for. These functions go before musl's, also for
//! the libraries that are loaded (build.rs), so that nothing is taken from one
//! allocator and given back to the other.
use std::ffi::{c_int, c_void};

unsafe extern "C" {
    fn _rjem_malloc(size: usize) -> *mut c_void;
    fn _rjem_calloc(count: usize, size: usize) -> *mut c_void;
    fn _rjem_realloc(old: *mut c_void, size: usize) -> *mut c_void;
    fn _rjem_free(old: *mut c_void);
    fn _rjem_aligned_alloc(alignment: usize, size: usize) -> *mut c_void;
    fn _rjem_posix_memalign(out: *mut *mut c_void, alignment: usize, size: usize) -> c_int;
    fn _rjem_malloc_usable_size(at: *const c_void) -> usize;
}

// SAFETY, for all of them: what the caller promises to malloc() and the others
// is what jemalloc wants to be promised

#[unsafe(no_mangle)]
pub unsafe extern "C" fn malloc(size: usize) -> *mut c_void {
    unsafe { _rjem_malloc(size) }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn calloc(count: usize, size: usize) -> *mut c_void {
    unsafe { _rjem_calloc(count, size) }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn realloc(old: *mut c_void, size: usize) -> *mut c_void {
    unsafe { _rjem_realloc(old, size) }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn free(old: *mut c_void) {
    unsafe { _rjem_free(old) }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn aligned_alloc(alignment: usize, size: usize) -> *mut c_void {
    unsafe { _rjem_aligned_alloc(alignment, size) }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn memalign(alignment: usize, size: usize) -> *mut c_void {
    unsafe { _rjem_aligned_alloc(alignment, size) }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn posix_memalign(out: *mut *mut c_void, alignment: usize, size: usize) -> c_int {
    unsafe { _rjem_posix_memalign(out, alignment, size) }
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn malloc_usable_size(at: *mut c_void) -> usize {
    unsafe { _rjem_malloc_usable_size(at) }
}

#[cfg(test)]
mod tests {
    use std::ffi::{CStr, c_char};

    use super::*;

    unsafe extern "C" {
        fn strdup(text: *const c_char) -> *mut c_char;
    }

    /// What the C library itself hands out is ours as well
    #[test]
    fn the_c_library_takes_it_too() {
        unsafe {
            let text = strdup(c"a word".as_ptr());
            assert_eq!(CStr::from_ptr(text), c"a word");
            // jemalloc knows its size, by its own steps
            assert_eq!(_rjem_malloc_usable_size(text.cast()), 8);
            free(text.cast());
        }
    }
}
