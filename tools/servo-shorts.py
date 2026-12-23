"""YouTube Shorts digeser dengan jari tiruan di Servo dan Chromium: apa yang bergerak, dan apakah masih menjawab"""
import http.server, json, os, re, signal, socket, subprocess, sys, threading, time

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
    for _ in range(40):
        s = socket.socket(socket.AF_UNIX)
        try: s.connect(sock); break
        except OSError: time.sleep(0.5)
    s.settimeout(0.3); sisa = [b""]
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
    kirim({"go": url}); time.sleep(12); js(AWAL); js(FILM)
    if "ketuk" in nama: jari("down", 180, 300); jari("up", 180, 300); time.sleep(3)
    if nama == "ketuk1":
        time.sleep(3); print(subprocess.run(["sh", "/w/tools/servo-macet.sh"], capture_output=True, text=True, env={**os.environ, "CHEIP_SERVO": os.path.realpath(mesin)}).stdout, flush=True); print("masih menjawab", js("1 + 1"), flush=True)
    dulu = js("location.href"); r = ""
    for n in range(1, 5): geser(); time.sleep(1.5); r = js(KINI) or ""
    kini = js("location.href"); ok = dulu != kini
    print(f"== {nama}: {'JALAN' if ok else 'MACET'} {str(dulu)[-12:]} -> {str(kini)[-12:]}", flush=True)
    tanya({"shot": f"{foto}/{nama}.png"}, "shot")
    if not ok:
        print(r); print("  panggilan " + str(js("JSON.stringify(__j.splice(0))")))
        print(js("""(() => { const n = e => e.localName + '.' + (e.getAttribute('class') || '').slice(0, 90) + (e.id ? '#' + e.id : ''); const j = []; for (let e = document.elementFromPoint(180, 400); e; e = e.parentElement) j.push('     ' + n(e) + ' ' + (e.getAttribute('style') || '').slice(0, 80)); 
          const d = [...document.querySelectorAll('[role=dialog], dialog, [class*=ialog], [class*=opup], [class*=overlay], [class*=bezel], [class*=pinner]')].filter(e => e.getBoundingClientRect().height > 0).slice(0, 14).map(e => '     ' + n(e) + ' ' + JSON.stringify(e.getBoundingClientRect()).slice(0, 80) + ' ' + (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 80));
          return '  di titik sentuh\\n' + j.join('\\n') + '\\n  lapisan\\n' + d.join('\\n') })()"""), flush=True)
    if False:
        # the code of the site that moves the list
        for u in json.loads(js("JSON.stringify([...document.scripts].map(s => s.src).filter(Boolean))")):
            try: k = subprocess.run(["wget", "-qO-", u], capture_output=True, timeout=40).stdout.decode(errors="replace")
            except Exception: continue
            i = [m.start() for m in re.finditer("arouselCarouselItems|arousel-items|carouselWrapper|carousel-item", k)]
            print("skrip", u[-60:], len(k), len(i), flush=True)
            akhir = -1
            for j in i:
                if j > akhir: print(f"  == {j}: " + k[max(0, j - 1500):j + 2500].replace("\\n", " "), flush=True); akhir = j + 2500
    try: os.killpg(p.pid, signal.SIGKILL); p.wait(); os.unlink(sock)
    except OSError: pass


for a in alamat:
    for i in range(2): servo(("ketuk" if i % 2 else "geser") + str(i), a.split("=", 1)[1])
