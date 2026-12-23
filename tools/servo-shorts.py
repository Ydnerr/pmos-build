"""YouTube Shorts digeser dengan jari tiruan di Servo dan Chromium: apa yang bergerak, dan apakah masih menjawab"""
import http.server, json, os, signal, socket, subprocess, sys, threading, time

mesin, foto, *alamat = sys.argv[1:]
UA = "Mozilla/5.0 (Linux; Android 16; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36"
AWAL = """(() => { window.__e = []; addEventListener('error', e => __e.push('error ' + e.message)); addEventListener('unhandledrejection', e => __e.push('janji ' + e.reason));
 for (const k of ['error', 'warn']) { const l = console[k]; console[k] = (...a) => { __e.push(k + ' ' + a.map(String).join(' ').slice(0, 200)); l.apply(console, a) } }
 for (const t of ['touchstart','touchmove','touchend','touchcancel','scroll','scrollend','transitionend','transitioncancel','play','pause','loadstart','stalled','waiting','playing']) addEventListener(t, e => { (window.__n ??= {})[t] = (__n[t] || 0) + 1 }, true); return 'siap' })()"""
FILM = """(() => { const P = HTMLMediaElement.prototype, d = Object.getOwnPropertyDescriptor(P, 'src'), t0 = performance.now(); window.__j = []; const catat = (...a) => __j.push(Math.round(performance.now() - t0) + ' ' + a.join(' '));
 Object.defineProperty(P, 'src', {...d, set(v) { const f = /googlevideo/.test(v) ? 'http://127.0.0.1:8123/film.mp4?' + (window.__f = (window.__f || 0) + 1) : v; catat('src', String(v).slice(0, 40), '->', f); d.set.call(this, f) }});
 for (const n of ['load', 'play', 'pause']) { const l = P[n]; P[n] = function (...a) { catat(n, this.currentSrc.slice(-12), 'ready', this.readyState); return l.apply(this, a) } }
 for (const n of ['currentTime', 'muted', 'volume', 'playbackRate', 'loop', 'preload']) { const e = Object.getOwnPropertyDescriptor(P, n); Object.defineProperty(P, n, {...e, set(v) { catat(n, v); e.set.call(this, v) }}) } return 'film' })()"""


class Film(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_message = lambda *a: None

    def do_GET(self):
        film, dari = open("/tmp/film.mp4", "rb").read(), int(self.headers.get("Range", "bytes=0-")[6:].split("-")[0])
        self.send_response(206)
        for k, v in {"Content-Type": "video/mp4", "Content-Length": len(film) - dari, "Accept-Ranges": "bytes", "Content-Range": f"bytes {dari}-{len(film) - 1}/{len(film)}", "Access-Control-Allow-Origin": "*"}.items(): self.send_header(k, str(v))
        self.end_headers()
        try:
            for i in range(dari, len(film), 32768): self.wfile.write(film[i:i + 32768]); time.sleep(0.06)
        except OSError: pass


threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8123), Film).serve_forever, daemon=True).start()
KINI = """(() => { const n = e => e.localName + '.' + (e.getAttribute('class') || '').slice(0, 50) + (e.id ? '#' + e.id : ''), k = e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round).join(',') };
 const out = [location.href + ' y=' + scrollY + ' fokus ' + document.hasFocus() + ' ' + document.visibilityState];
 for (const e of document.querySelectorAll('*')) { const s = getComputedStyle(e); if (e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(s.overflowY) && e.clientHeight > 200) out.push('  geser ' + n(e) + ' ' + k(e) + ' top=' + Math.round(e.scrollTop) + '/' + e.scrollHeight);
  if (s.transform !== 'none' && e.getBoundingClientRect().height > 200) out.push('  transform ' + n(e) + ' ' + k(e) + ' ' + s.transform + ' ' + s.transition) }
 for (const e of document.querySelectorAll('[class*=carousel-item], ytm-reel-item, [class*=reel-item], [class*=shorts-video]')) if (out.length < 24) out.push('  isi ' + n(e) + ' ' + k(e) + ' ' + (e.getAttribute('style') || '').slice(0, 90));
 for (const v of document.querySelectorAll('video')) out.push('  video ' + k(v) + ' paused=' + v.paused + ' ready=' + v.readyState + ' net=' + v.networkState + ' t=' + v.currentTime.toFixed(1) + ' err=' + (v.error && v.error.code) + ' ' + (v.currentSrc || v.src || '').slice(0, 70));
 out.push('  kejadian ' + JSON.stringify(window.__n || {}) + ' ' + JSON.stringify((window.__e || []).splice(0).slice(0, 8))); return out.join('\\n') })()"""


def servo(nama, url):
    sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/shorts-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/shorts", "CHEIP_SERVO_TEST": "1"})
    time.sleep(3)
    s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.3); sisa = [b""]
    kirim = lambda m: s.sendall(json.dumps(m).encode() + b"\n")

    def tanya(m, kunci):
        kirim(m); batas = time.time() + (60 if os.environ.get("LAMBAT") else 20)
        while time.time() < batas:
            try: sisa[0] += s.recv(1 << 20)
            except TimeoutError: continue
            *b, sisa[0] = sisa[0].split(b"\n")
            for x in map(json.loads, b):
                if kunci in x: return x[kunci]
    js = lambda k: tanya({"js": k}, "js"); jari = lambda a, x, y: kirim({"finger": [a, x, y, 0]})

    def geser(langkah=10):
        y = 470; jari("down", 180, y)
        for _ in range(langkah): time.sleep(1 / 60); y -= 300 / langkah; jari("move", 180, y)
        jari("up", 180, y)

    def macet(kapan):
        print(f"!!!! MACET {kapan}", flush=True)
        for t in sorted(os.listdir(f"/proc/{p.pid}/task")):
            try: print("  ", t, open(f"/proc/{p.pid}/task/{t}/comm").read().strip(), open(f"/proc/{p.pid}/task/{t}/wchan").read()[:40], open(f"/proc/{p.pid}/task/{t}/stat").read().rsplit(")", 1)[1].split()[0])
            except OSError: pass
        subprocess.run(["gdb", "-p", str(p.pid), "-batch", "-ex", "set pagination off", "-ex", "set print frame-arguments none", "-ex", "thread apply all bt 45"], stdout=open(f"{foto}/tumpukan-{nama}.txt", "w"), stderr=subprocess.DEVNULL, timeout=240)
        for b in open(f"{foto}/tumpukan-{nama}.txt"): print("  |", b.rstrip()[:200])
    lambat = os.environ.get("LAMBAT")
    if lambat: subprocess.Popen(["cpulimit", "-q", "-l", lambat, "-p", str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); print("=== CPU dibatasi", lambat, "% satu inti")
    kirim({"go": url}); time.sleep(60 if lambat else 14); print(js(AWAL), js(FILM), flush=True)
    jari("down", 180, 300); jari("up", 180, 300); time.sleep(4); print(js(KINI), flush=True); kirim({"frames": 1})
    n = 0
    for jeda in [2.5] * 5 + [1.0] * 10 + [0.5] * 12 + [0.25] * 12 + [3.0] * 3:
        n += 1; geser(); time.sleep(jeda); m = time.time(); r = js(KINI)
        if r is None: macet(f"sesudah geser {n} (jeda {jeda})"); break
        baris = r.split("\n"); print(f"-- geser {n} jeda {jeda}, dijawab {time.time() - m:.2f} s: {baris[0][-60:]} | " + " | ".join(b.strip()[:170] for b in baris if "carousel-items" in b or "video" in b[:9] or "kejadian" in b), flush=True)
        if n in (2, 6): print("   panggilan:\n     " + "\n     ".join(json.loads(js("JSON.stringify(__j.splice(0))"))), flush=True); tanya({"shot": f"{foto}/{nama}-{n}.png"}, "shot")
    else: print("tidak macet", tanya({"frames": 1}, "frames"))
    try: os.killpg(p.pid, signal.SIGKILL)
    except OSError: pass
    print("".join(open(f"{foto}/shorts-{nama}.log"))[-3500:], flush=True)


for a in alamat: servo(*a.split("=", 1))
