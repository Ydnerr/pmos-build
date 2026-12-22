//! Does SpiderMonkey run on musl? After mozjs's own example, examples/eval.rs
//! (MPL-2.0). The loop is long enough for the JIT to take over: without one it
//! takes seconds.
use mozjs::jsapi::OnNewGlobalHookOption;
use mozjs::jsval::UndefinedValue;
use mozjs::rooted;
use mozjs::rust::wrappers2::*;
use mozjs::rust::{
    evaluate_script, CompileOptionsWrapper, JSEngine, RealmOptions, Runtime, SIMPLE_GLOBAL_CLASS,
};
use std::ptr;
use std::time::Instant;

const SCRIPT: &str = r#"
    let t = 0;
    for (let i = 0; i < 2e7; i++) t = (t + i * 7) % 1000003;
    const words = "Cheip OS di Redmi 4A".match(/\w+/g).length;
    const day = new Intl.DateTimeFormat("id", { weekday: "long", timeZone: "UTC" }).format(new Date(0));
    (words === 5 ? 1 : 0) + (day === "Kamis" ? 2 : 0) + (t > 0 ? 4 : 0);
"#;

fn run(mut rt: Runtime) {
    let options = RealmOptions::default();
    rooted!(&in(rt.cx()) let global = unsafe {
        JS_NewGlobalObject(rt.cx(), &SIMPLE_GLOBAL_CLASS, ptr::null_mut(),
                           OnNewGlobalHookOption::FireOnNewGlobalHook,
                           &*options)
    });
    rooted!(&in(rt.cx()) let mut rval = UndefinedValue());
    let options = CompileOptionsWrapper::new(rt.cx_no_gc(), c"test.js".to_owned(), 1);
    let began = Instant::now();
    let done = evaluate_script(rt.cx(), global.handle(), SCRIPT, rval.handle_mut(), options);
    assert!(done.is_ok(), "the script threw");
    let n = rval.get().to_int32();
    println!("SpiderMonkey: {} ms, regular expressions {}, Indonesian dates {}", began.elapsed().as_millis(), n & 1 != 0, n & 2 != 0);
    assert_eq!(n & 5, 5);
}

fn main() {
    let engine = JSEngine::init().expect("SpiderMonkey does not start");
    let runtime = Runtime::new(engine.handle());
    run(runtime);
}
