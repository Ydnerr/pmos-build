"""Shorts: kerja tiap thread per geser dan selama film jalan, lama tiap panggilan pemutar, dan berapa lama skripnya tertahan"""
import glob, http.server, json, os, re, signal, socket, subprocess, sys, threading, time

mesin, foto, *alamat = sys.argv[1:]
CEPAT, PELAN = 'cepat' in alamat, 'pelan' in alamat; alamat = [a for a in alamat if '=' in a]
JS = """(() => { const P = HTMLMediaElement.prototype; window.__t = {}; window.__g = [];
 const ukur = (n, f) => function (...a) { const t = performance.now(); try { return f.apply(this, a) } finally { const d = performance.now() - t, x = (__t[n] ??= [0, 0, 0]); x[0]++; x[1] += d; x[2] = Math.max(x[2], d) } };
 for (const n of ['load', 'play', 'pause']) P[n] = ukur(n, P[n]);
 for (const n of ['src', 'srcObject', 'currentTime', 'muted', 'volume', 'playbackRate', 'loop', 'preload', 'buffered', 'seekable']) { const d = Object.getOwnPropertyDescriptor(P, n); if (!d) continue;
  Object.defineProperty(P, n, {...d, get: d.get && ukur('baca ' + n, d.get), set: d.set && ukur('isi ' + n, n == 'src' ? function (v) { d.set.call(this, /googlevideo/.test(v) ? 'http://127.0.0.1:8123/film.mp4?' + (window.__f = (window.__f || 0) + 1) : v) } : d.set)}) }
 let l = performance.now(); setInterval(() => { const s = performance.now(); if (s - l > 45) __g.push(Math.round(s - l)); l = s }, 15); return 'siap' })()"""
KINI = "(() => { const v = document.querySelector('video'); return location.pathname.slice(-11) + (v ? ' t=' + v.currentTime.toFixed(1) + ' ready=' + v.readyState + ' paused=' + v.paused : ' tanpa video') })()"


class Film(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_message = lambda *a: None

    def do_GET(self):
        film, dari = open("/tmp/film.mp4", "rb").read(), int(self.headers.get("Range", "bytes=0-")[6:].split("-")[0])
        self.send_response(206)
        for k, v in {"Content-Type": "video/mp4", "Content-Length": len(film) - dari, "Accept-Ranges": "bytes", "Content-Range": f"bytes {dari}-{len(film) - 1}/{len(film)}", "Access-Control-Allow-Origin": "*"}.items(): self.send_header(k, str(v))
        self.end_headers()
        try:
            for i in range(dari, len(film), 32768): self.wfile.write(film[i:i + 32768]); time.sleep(0 if CEPAT else 0.06)
        except OSError: pass


threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8123), Film).serve_forever, daemon=True).start()
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/kerja.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/shorts", "CHEIP_SERVO_TEST": "1"})


def pelankan():
    """Tiap thread secepat satu inti Cortex-A53 (1/8 dari inti runner), semuanya bersama secepat empat. llvmpipe tidak: itu GPU-nya"""
    G = "/sys/fs/cgroup/hp"; tulis = lambda f, i: open(f, "w").write(str(i)); punya = set()
    os.makedirs(G, exist_ok=True); tulis(f"{G}/cgroup.type", "threaded"); tulis("/sys/fs/cgroup/cgroup.subtree_control", "+cpu"); tulis(f"{G}/cgroup.subtree_control", "+cpu"); tulis(f"{G}/cpu.max", "5000 10000")
    while p.poll() is None:
        for t in set(os.listdir(f"/proc/{p.pid}/task")) - punya:
            try:
                if open(f"/proc/{p.pid}/task/{t}/comm").read().startswith("llvmpipe"): punya.add(t); continue
                os.makedirs(f"{G}/{t}", exist_ok=True); tulis(f"{G}/{t}/cgroup.type", "threaded"); tulis(f"{G}/{t}/cpu.max", "1250 10000"); tulis(f"{G}/{t}/cgroup.threads", t); punya.add(t)
            except OSError as e: print("pelan:", t, e, flush=True) if "No such" not in str(e) else None
        time.sleep(0.02)


if PELAN: threading.Thread(target=pelankan, daemon=True).start()
time.sleep(3); s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.3); sisa = [b""]
kirim = lambda m: s.sendall(json.dumps(m).encode() + b"\n")


def tanya(m, kunci):
    kirim(m); batas = time.time() + 30
    while time.time() < batas:
        try: sisa[0] += s.recv(1 << 20)
        except TimeoutError: continue
        *b, sisa[0] = sisa[0].split(b"\n")
        for x in map(json.loads, b):
            if kunci in x: return x[kunci]


js = lambda k: tanya({"js": k}, "js"); jari = lambda a, x, y: kirim({"finger": [a, x, y, 0]})


def kerja():
    h = {}
    for t in os.listdir(f"/proc/{p.pid}/task"):
        try: a = open(f"/proc/{p.pid}/task/{t}/stat").read()
        except OSError: continue
        n = re.sub(r"[#\d:]+.*", "", a[a.index("(") + 1:a.rindex(")")]) or "?"; w = a.rsplit(")", 1)[1].split(); h[n] = h.get(n, 0) + (int(w[11]) + int(w[12])) * 10
    semua = open(f"/proc/{p.pid}/stat").read().rsplit(")", 1)[1].split(); h["SEMUA"] = (int(semua[11]) + int(semua[12])) * 10
    return h


def beda(a, b, bagi, judul):
    d = sorted(((b[k] - a.get(k, 0)) / bagi, k) for k in b if k != "SEMUA")[::-1]
    print(f"== {judul}: SEMUA {(b['SEMUA'] - a['SEMUA']) / bagi:.0f} ms | " + ", ".join(f"{k} {v:.0f}" for v, k in d if v >= 3), flush=True)


for a in alamat:
    kirim({"go": a.split("=", 1)[1]}); time.sleep(60 if PELAN else 12); js(JS)
    for _ in range(3):
        x = js("(() => { const d = document.querySelector('dialog[open], dialog.modern-dialog'); if (!d) return ''; const b = [...d.querySelectorAll('button')].filter(b => b.getBoundingClientRect().width).map(b => [b.getAttribute('aria-label'), ...['x','y','width','height'].map(k => Math.round(b.getBoundingClientRect()[k]))]); return JSON.stringify(b) })()")
        print("dialog:", x)
        if not x: break
        t = [b for b in json.loads(x) if "lose" in (b[0] or "")] or json.loads(x)[:1]
        if t: jari("down", t[0][1] + t[0][3] / 2, t[0][2] + t[0][4] / 2); time.sleep(0.05); jari("up", t[0][1] + t[0][3] / 2, t[0][2] + t[0][4] / 2); time.sleep(2)
    js("""(() => { window.__j = []; let m = 0; for (const e of ['touchstart', 'touchmove', 'touchend', 'touchcancel', 'click', 'contextmenu', 'pointercancel']) addEventListener(e, x => { const n = performance.now(); if (e == 'touchstart') m = n; __j.push(Math.round(n - m) + e.replace('touch', ':') + (x.changedTouches ? Math.round(x.changedTouches[0].clientY) : '')) }, true);
      const S = window.setTimeout; new MutationObserver(() => { const b = !!document.querySelector('.bottom-sheet-container, ytm-menu-popup-renderer, bottom-sheet-layout, [role=dialog], dialog[open]'); if (b != window.__b) { window.__b = b; __j.push(Math.round(performance.now() - m) + (b ? ':MENU TERBUKA' : ':menu tertutup')) } }).observe(document, { subtree: true, childList: true, attributes: true }); return 1 })()""")
    SENTUH = lambda: print("  sentuhan:", " ".join(json.loads(js("JSON.stringify(__j.splice(0))") or "[]")), flush=True)
    jari("down", 180, 300); time.sleep(0.06); jari("up", 180, 300); time.sleep(5); print(js(KINI)); SENTUH()
    k = kerja(); time.sleep(10); beda(k, kerja(), 10, "film jalan, per detik"); print(js(KINI)); print("   tertahan", js("JSON.stringify(__g.splice(0))"), "\n   panggilan", js("(() => { const j = JSON.stringify(__t); __t = {}; return j })()"))
    js("""(() => { window.__r = []; const c = () => document.querySelector('#carousel-items'); let t0 = 0, hidup = 0;
      const cat = n => { if (t0) __r[__r.length - 1].push(Math.round(performance.now() - t0) + n) };
      addEventListener('touchstart', () => { t0 = 0 }, true);
      addEventListener('touchend', () => { t0 = performance.now(); __r.push([]); const f = () => { if (!t0 || performance.now() - t0 > 7000) return; cat(':' + Math.round(c()?.getBoundingClientRect().top ?? 0)); requestAnimationFrame(f) }; requestAnimationFrame(f) }, true);
      for (const e of ['transitionstart', 'transitionend', 'transitioncancel', 'loadstart', 'loadedmetadata', 'loadeddata', 'canplay', 'canplaythrough', 'waiting', 'play', 'playing', 'pause']) addEventListener(e, x => { if (x.target === c() || e[0] != 't') cat('=' + e) }, true); return 'ok' })()""")
    import bisect, collections, gzip
    from PIL import Image
    UTAS = lambda awal_: max((sum(map(int, open(f"/proc/{p.pid}/task/{t}/stat").read().rsplit(")", 1)[1].split()[11:13])), t) for t in os.listdir(f"/proc/{p.pid}/task") if open(f"/proc/{p.pid}/task/{t}/comm").read().startswith(awal_))[1]
    utas = {UTAS("Script"): "skrip", str(p.pid): "layar"}
    awal = next(int(b.split("-")[0], 16) for b in open(f"/proc/{p.pid}/maps") if "/cheip-servo" in b)
    g = subprocess.Popen(["perf", "record", "-e", "cycles", "-c", "3000000", "-k", "CLOCK_MONOTONIC", "--call-graph", "fp", "-t", ",".join(utas), "-o", "/tmp/perf.data"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(1); lepas = []
    for i in range(8):
        y = 470; tanya({"frames": 1}, "frames"); jari("down", 180, y)
        for _ in range(10): time.sleep(1 / 60); y -= 30; jari("move", 180, y)
        jari("up", 180, y); t0 = time.monotonic(); lepas.append(t0)
        if i in (3, 6):  # layar weston sendiri, juga waktu skripnya sibuk
            f = []
            while time.monotonic() - t0 < 4: subprocess.run(["weston-screenshooter"], cwd="/tmp"); a_ = max(glob.glob("/tmp/wayland-screenshot-*"), key=os.path.getmtime); f.append((time.monotonic() - t0, Image.open(a_).convert("RGB").resize((90, 153)))); os.remove(a_); time.sleep(0.05)
            beda_ = [f[0]] + [b for a_, b in zip(f, f[1:]) if a_[1].tobytes() != b[1].tobytes()]; print("  layar berubah pada ms:", " ".join(f"{x[0] * 1000:.0f}" for x in beda_), flush=True)
            l = Image.new("RGB", (92 * 12, 155 * (len(beda_[:48]) // 12 + 1)))
            for n, x in enumerate(beda_[:48]): l.paste(x[1], (n % 12 * 92, n // 12 * 155))
            l.save(f"{foto}/lembar{i}.png")
        else:
            n = []
            while time.monotonic() - t0 < 5: time.sleep(0.1); n.append(tanya({"frames": 1}, "frames")["count"])
            print("  gambar tiap 0,1 detik sesudah jari lepas:", " ".join(map(str, n)), flush=True)
        time.sleep(max(0, (8 if PELAN else 3.2) - time.monotonic() + t0))
        r = json.loads(js("JSON.stringify(__r.splice(0))") or "[]")
        SENTUH(); print("  ", js(KINI), "tertahan", js("JSON.stringify(__g.splice(0).filter(x => x > 200))"))
        for x in r: print("  garis waktu:", " ".join(x)[:4000], flush=True)
    g.send_signal(signal.SIGINT); print(g.communicate()[1].decode()[-160:])
    peta = [b.rstrip("\n").split(" ", 2) for b in gzip.open("/w/servo-hasil/simbol.gz", "rt") if b[0] == "0"]; alamat_ = [int(x[0], 16) for x in peta]

    def bersih(n):
        n = re.sub(r"::h[0-9a-f]{16}$|\\.llvm\\.\\d+", "", n)
        while k := re.search(r"<([^<>]*)>", n): n = n[:k.start()] + (k[1].split(" as ")[0] if k.start() == 0 or n[k.start() - 1] in " (<&" else "") + n[k.end():]
        return n[:110]
    contoh, tumpuk = {"skrip": [], "layar": []}, []
    for b in subprocess.run(["perf", "script", "--no-inline", "-i", "/tmp/perf.data", "-F", "tid,time,ip,sym,dso"], capture_output=True, text=True, errors="replace").stdout.split("\n"):
        if m := re.match(r"\s*(\d+)\s+([\d.]+):", b): tumpuk = []; contoh[utas.get(m[1], "skrip")].append((float(m[2]), tumpuk)); continue
        if m := re.match(r"\s*([0-9a-f]+) (.*) \((.*)\)$", b): tumpuk.append(bersih(peta[bisect.bisect_right(alamat_, int(m[1], 16) - awal) - 1][2]) if "cheip-servo" in m[3] else "JIT" if "executable-memory" in m[3] or "JIT" in m[3] else m[2])
    json.dump({"lepas": lepas, **contoh}, gzip.open(f"{foto}/contoh.json.log", "wt"))
    TUGAS = r"fire_timer$|process_\w*pending_input_events|update_the_rendering|microtask_checkpoint|handle_\w+_msg|handle_\w+message|handle_msg_from_\w+|run_once$|perform_a_\w+"
    for nama, isi in contoh.items():
        print(f"== {nama}: {len(isi)} contoh")
        for n, t in enumerate(lepas):
            blok = []
            for w, tm in isi:
                w = (w - t) * 1000
                if not -400 < w < 7000: continue
                akar = next((re.sub(r"^.*?(\w+::\w+(::run_once)?)$", r"\1", x) for x in reversed(tm) if re.search(TUGAS, x)), "?") if nama == "skrip" else "layar"
                if blok and blok[-1][2] == akar and w - blok[-1][1] < 25: blok[-1][1] = w; blok[-1][3].append(tm)
                else: blok.append([w, w, akar, [tm]])
            print(f"-- geser {n}: {sum(len(b[3]) for b in blok)} contoh, blok terlama:")
            for a_, b_, k, x in sorted(sorted(blok, key=lambda b: b[0] - b[1])[:6]):
                if b_ - a_ < 80: continue
                c = collections.Counter(f for tm in x for f in set(tm)); d = collections.Counter(tm[0] for tm in x if tm)
                print(f"   {a_:5.0f}-{b_:<5.0f} {len(x):4}x {k} | " + ", ".join(f"{f.split('::', 1)[-1][-60:]} {v * 100 // len(x)}%" for f, v in c.most_common(60) if v * 100 // len(x) < 97)[:900] + " || " + ", ".join(f"{f[-50:]} {v}" for f, v in d.most_common(6)), flush=True)
    tanya({"shot": f"{foto}/kerja.png"}, "shot")
os.killpg(p.pid, signal.SIGKILL)
