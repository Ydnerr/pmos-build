/// One allocator for everything. Only Servo's own code used jemalloc: SpiderMonkey, Mesa and
/// libstdc++ had musl's malloc(), where all threads wait for one lock
fn main() {
    let same = ["malloc", "calloc", "realloc", "free", "aligned_alloc", "posix_memalign", "malloc_usable_size"];
    for (name, ours) in same.map(|name| (name, name)).into_iter().chain([("memalign", "aligned_alloc")]) {
        println!("cargo:rustc-link-arg=-Wl,--defsym={name}=_rjem_{ours},--export-dynamic-symbol={name}");
    }
}
