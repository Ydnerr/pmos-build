"""Laci dan menu yang bergeser di situs asli: foto layar weston tiap beberapa saat sesudah tombolnya ditekan"""
import glob, json, os, signal, socket, subprocess, sys, time

mesin, foto, *_ = sys.argv[1:]
SITUS = [
    ("bootstrap", "https://getbootstrap.com/docs/5.3/components/offcanvas/", "document.querySelector('[data-bs-target=\"#offcanvasExample\"], [href=\"#offcanvasExample\"]')", "document.querySelector('#offcanvasExample .btn-close')"),
    #("github", "https://github.com/servo/servo", "[...document.querySelectorAll('button')].find(b => /navigation/i.test(b.getAttribute('aria-label') || b.textContent) && b.getBoundingClientRect().width)", "[...document.querySelectorAll('button')].filter(b => /close|navigation/i.test(b.getAttribute('aria-label') || '') && b.getBoundingClientRect().width).pop()"),
    ("wikipedia", "https://en.m.wikipedia.org/wiki/Moon", "document.querySelector('#mw-mf-main-menu-button, .main-menu-button, [for=main-menu-input]')", "document.querySelector('.main-menu-mask, .mw-mf-page-center__mask')"),
    #("mui", "https://m3.material.io/", "[...document.querySelectorAll('button, md-icon-button')].find(b => /menu/i.test((b.getAttribute('aria-label') || '') + b.textContent) && b.getBoundingClientRect().width)", "null"),
    #("youtube", "https://m.youtube.com/shorts/", "[...document.querySelectorAll('button')].find(b => /comment/i.test(b.getAttribute('aria-label') || '') && b.getBoundingClientRect().width)", "[...document.querySelectorAll('button')].filter(b => /close/i.test(b.getAttribute('aria-label') || '') && b.getBoundingClientRect().width).pop()"),
]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/laci.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/laci", "CHEIP_SERVO_TEST": "1"})
time.sleep(3); s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.3); sisa = [b""]
kirim = lambda m: s.sendall(json.dumps(m).encode() + b"\n")


def tanya(m, kunci, lama=30):
    kirim(m); batas = time.time() + lama
    while time.time() < batas:
        try: sisa[0] += s.recv(1 << 20)
        except TimeoutError: continue
        *b, sisa[0] = sisa[0].split(b"\n")
        for x in map(json.loads, b):
            if kunci in x: return x[kunci]


js = lambda k: tanya({"js": k}, "js"); jari = lambda a, x, y: kirim({"finger": [a, x, y, 0]})


def layar(nama):
    subprocess.run(["weston-screenshooter"], cwd=foto); os.rename(max(glob.glob(f"{foto}/wayland-screenshot-*"), key=os.path.getmtime), f"{foto}/{nama}.png")


for nama, alamat, buka, tutup in SITUS:
    kirim({"go": alamat}); time.sleep(14); layar(f"{nama}-0-awal")
    js("""(() => { window.__e = []; addEventListener('touchend', () => __e.push(Math.round(performance.now()) + ' JARI NAIK'), true); addEventListener('click', () => __e.push(Math.round(performance.now()) + ' klik'), true); for (const e of ['transitionrun', 'transitionstart', 'transitionend', 'transitioncancel']) addEventListener(e, x => /transform|opacity|visib/.test(x.propertyName) && __e.push(Math.round(performance.now()) + ' ' + e.slice(10) + ' ' + x.propertyName + ' ' + (x.target.id || x.target.className || x.target.tagName).toString().slice(0, 30)), true); return 'ok' })()""")
    for ke, langkah, cari in ((0, "buka", buka), (0, "tutup", tutup), (1, "buka", buka), (1, "tutup", tutup)):
        t = js(f"(() => {{ const b = {cari}; if (!b) return ''; let r = b.getBoundingClientRect(); if (r.y > 560 && r.height < 200) {{ b.scrollIntoView({{block: 'center'}}); r = b.getBoundingClientRect() }} return [Math.min(340, r.x + r.width / 2 + (r.height > 1000 ? 150 : 0)), r.height > 1000 ? 400 : r.y + r.height / 2] }})()")
        print("==", nama, langkah, t, flush=True)
        if not t: continue
        x, y = map(float, t.split(","))
        jari("down", x, y); time.sleep(0.05); jari("up", x, y); t0 = time.time()
        if not ke: time.sleep(2.5); js("__e.splice(0)"); continue  # yang pertama: shader dan gambarnya baru dibuat
        for n in range(18): layar(f"{nama}-{langkah}-{n:02}-x"); os.rename(f"{foto}/{nama}-{langkah}-{n:02}-x.png", f"{foto}/{nama}-{langkah}-{n:02}-{(time.time() - t0) * 1000:04.0f}ms.png")
        time.sleep(2.5); layar(f"{nama}-{langkah}-99-akhir")
        for e in json.loads(js("JSON.stringify(__e.splice(0))") or "[]")[:24]: print("   ", e, flush=True)
os.killpg(p.pid, signal.SIGKILL)
