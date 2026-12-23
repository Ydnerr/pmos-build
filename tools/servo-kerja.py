"""Shorts: kerja tiap thread per geser dan selama film jalan, lama tiap panggilan pemutar, dan berapa lama skripnya tertahan"""
import glob, http.server, json, os, re, signal, socket, subprocess, sys, threading, time

mesin, foto, *alamat = sys.argv[1:]
CEPAT, PELAN, PANAS = 'cepat' in alamat, 'pelan' in alamat, 'panas' in alamat; alamat = [a for a in alamat if '=' in a]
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


if PELAN and not PANAS: threading.Thread(target=pelankan, daemon=True).start()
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
    kirim({"go": a.split("=", 1)[1]}); time.sleep(60 if PELAN and not PANAS else 12); js(JS)
    for _ in range(3):
        x = js("(() => { const d = document.querySelector('dialog[open], dialog.modern-dialog'); if (!d) return ''; const b = [...d.querySelectorAll('button')].filter(b => b.getBoundingClientRect().width).map(b => [b.getAttribute('aria-label'), ...['x','y','width','height'].map(k => Math.round(b.getBoundingClientRect()[k]))]); return JSON.stringify(b) })()")
        print("dialog:", x)
        if not x: break
        t = [b for b in json.loads(x) if "lose" in (b[0] or "")] or json.loads(x)[:1]
        if t: jari("down", t[0][1] + t[0][3] / 2, t[0][2] + t[0][4] / 2); time.sleep(0.05); jari("up", t[0][1] + t[0][3] / 2, t[0][2] + t[0][4] / 2); time.sleep(2)
    js("""(() => { window.__j = []; let m = 0; for (const e of ['touchstart', 'touchmove', 'touchend', 'touchcancel', 'click', 'contextmenu', 'pointercancel']) addEventListener(e, x => { const n = performance.now(); if (e == 'touchstart') m = n; __j.push(Math.round(n - m) + e.replace('touch', ':') + (x.changedTouches ? Math.round(x.changedTouches[0].clientY) : '')) }, true);
      for (const e of ['touchstart', 'touchmove', 'touchend', 'pointermove']) addEventListener(e, x => { __j.push((x.defaultPrevented ? 'DICEGAH' : 'dibiarkan') + (x.cancelable ? '' : '-tetap') + (e[0] == 'p' ? '-p' : '')) }, { passive: true });
      { const t = document.elementFromPoint(180, 300); const r = []; for (let e = t; e; e = e.parentElement) r.push(e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + ':' + getComputedStyle(e).touchAction + ':' + getComputedStyle(e).overflowY); __j.push('susunan ' + r.join(' < ')) }
      const S = window.setTimeout; new MutationObserver(() => { const b = !!document.querySelector('.bottom-sheet-container, ytm-menu-popup-renderer, bottom-sheet-layout, [role=dialog], dialog[open]'); if (b != window.__b) { window.__b = b; __j.push(Math.round(performance.now() - m) + (b ? ':MENU TERBUKA' : ':menu tertutup')) } }).observe(document, { subtree: true, childList: true, attributes: true }); return 1 })()""")
    SENTUH = lambda: print("  sentuhan:", " ".join(json.loads(js("JSON.stringify(__j.splice(0))") or "[]")), flush=True)
    jari("down", 180, 300); time.sleep(0.06); jari("up", 180, 300); time.sleep(5); print(js(KINI)); SENTUH()
    k = kerja(); time.sleep(10); beda(k, kerja(), 10, "film jalan, per detik"); print(js(KINI)); print("   tertahan", js("JSON.stringify(__g.splice(0))"), "\n   panggilan", js("(() => { const j = JSON.stringify(__t); __t = {}; return j })()"))
    js("""(() => { window.__r = []; const c = () => document.querySelector('#carousel-items'); let t0 = 0, hidup = 0;
      const cat = n => { if (t0) __r[__r.length - 1].push(Math.round(performance.now() - t0) + n) };
      addEventListener('touchstart', () => { t0 = 0 }, true);
      addEventListener('touchend', () => { t0 = performance.now(); __r.push([]); const f = () => { if (!t0 || performance.now() - t0 > 7000) return; cat(':' + Math.round(c()?.getBoundingClientRect().top ?? 0)); requestAnimationFrame(f) }; requestAnimationFrame(f) }, true);
      for (const e of ['transitionstart', 'transitionend', 'transitioncancel', 'loadstart', 'loadedmetadata', 'loadeddata', 'canplay', 'canplaythrough', 'waiting', 'play', 'playing', 'pause']) addEventListener(e, x => { if (x.target === c() || e[0] != 't') cat('=' + e) }, true);
      const st = c().style, asli = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(st), 'transform') || Object.getOwnPropertyDescriptor(CSSStyleDeclaration.prototype, 'transform');
      const catat = (n, v) => { if (!t0) return; const j = (new Error().stack || '').split('\\n').slice(2, 40).map(x => x.split('@')[0].split('/').pop()).filter(Boolean); cat('=' + n + '[' + String(v).replace(/ /g, '') + '] dari ' + j.slice(0, 3).join('<') + '...' + j.slice(-3).join('<')) };
      for (const n of ['transform', 'transition']) { const d = Object.getOwnPropertyDescriptor(CSSStyleDeclaration.prototype, n); if (d) Object.defineProperty(st, n, { get() { return d.get.call(st) }, set(v) { catat(n, v); d.set.call(st, v) }, configurable: true }) }
      const sp = st.setProperty; st.setProperty = function (n, v, p) { catat('set-' + n, v); return sp.call(st, n, v, p) };
      return 'ok ' + !!asli })()""")
    import bisect, collections, gzip
    from PIL import Image

    def usap():
        y = 470; jari("down", 180, y)
        for _ in range(10): time.sleep(1 / 60); y -= 30; jari("move", 180, y)
        jari("up", 180, y); return time.monotonic()
    # pita warna di tepi kiri tiap Short: tempatnya di layar terbaca dari satu kolom foto
    print("isi:", js("""(() => { const s = document.createElement('style'); s.textContent = '#carousel-items > * { position: relative } #carousel-items > *::after { content: ""; position: absolute; left: 0; top: 0; width: 12px; height: 100%; z-index: 99999; background: #f00 } #carousel-items > *:nth-child(3n+1)::after { background: #0f0 } #carousel-items > *:nth-child(3n+2)::after { background: #00f }'; document.head.append(s);
      return [...document.querySelector('#carousel-items').children].map(e => e.tagName + '.' + e.className + ' [' + e.getAttribute('style') + '] ' + e.offsetTop + '+' + e.offsetHeight).join(' ; ') })()"""))
    if PANAS:  # shader dan JIT sudah jadi, seperti sesudah beberapa menit dipakai
        for _ in range(8): usap(); time.sleep(3)
        print("sesudah pemanasan:", js(KINI)); js("(() => { __r = []; __g = []; __j = []; return 1 })()")
        if PELAN: threading.Thread(target=pelankan, daemon=True).start(); time.sleep(3)
    nama = {t: "layar" if int(t) == p.pid else re.sub(r"[#\d:(].*", "", open(f"/proc/{p.pid}/task/{t}/comm").read().strip()) for t in os.listdir(f"/proc/{p.pid}/task")}
    awal = next(int(b.split("-")[0], 16) for b in open(f"/proc/{p.pid}/maps") if "/cheip-servo" in b)
    g = subprocess.Popen(["perf", "record", "-e", "cycles", "-c", "3000000", "-k", "CLOCK_MONOTONIC", "--call-graph", "fp", "-p", str(p.pid), "-o", "/tmp/perf.data"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(1); lepas = []
    for i in range(8):
        t0 = usap(); lepas.append(t0); f = []
        while time.monotonic() - t0 < 4:
            w = time.monotonic(); subprocess.run(["weston-screenshooter"], cwd="/tmp"); a_ = max(glob.glob("/tmp/wayland-screenshot-*"), key=os.path.getmtime); b_ = Image.open(a_).convert("RGB"); os.remove(a_)
            k = [b_.getpixel((5, y)) for y in range(60, b_.height)]; w_ = ["RGB"[x.index(max(x))] if max(x) > 200 and sorted(x)[1] < 60 else "-" for x in k]
            f.append((round((w - t0) * 1000), "".join(c + (str(n + 60) if n else "") for n, c in enumerate(w_) if n == 0 or c != w_[n - 1])[:40], b_.resize((90, 153)) if i in (3, 6) else None)); time.sleep(0.01)
        ubah = [f[0]] + [b for a_, b in zip(f, f[1:]) if a_[1] != b[1]]
        print(f"-- geser {i}: {len(f)} foto; pita:", " ".join(f"{x[0]}:{x[1]}" for x in ubah)[:1500], flush=True)
        if i in (3, 6):
            beda_ = [f[0]] + [b for a_, b in zip(f, f[1:]) if a_[2].tobytes() != b[2].tobytes()]; l = Image.new("RGB", (92 * 12, 155 * (len(beda_[:60]) // 12 + 1)))
            for n, x in enumerate(beda_[:60]): l.paste(x[2], (n % 12 * 92, n // 12 * 155))
            l.save(f"{foto}/lembar{i}.png")
        time.sleep(max(0, (8 if PELAN else 4.2) - time.monotonic() + t0))
        r = json.loads(js("JSON.stringify(__r.splice(0))") or "[]")
        SENTUH(); print("  ", js(KINI), "tertahan", js("JSON.stringify(__g.splice(0).filter(x => x > 100))"))
        for x in r:
            q = [y.split(":") for y in x if ":" in y]; print("  skrip: tempat", " ".join(f"{a_}:{b_}" for n, (a_, b_) in enumerate(q) if n == 0 or b_ != q[n - 1][1])[:400], "|", " ".join(y for y in x if "=" in y), flush=True)
    g.send_signal(signal.SIGINT); print(g.communicate()[1].decode()[-160:])
    peta = [b.rstrip("\n").split(" ", 2) for b in gzip.open("/w/servo-hasil/simbol.gz", "rt") if b[0] == "0"]; alamat_ = [int(x[0], 16) for x in peta]

    def bersih(n):
        n = re.sub(r"::h[0-9a-f]{16}$", "", n)
        while k := re.search(r"<([^<>]*)>", n): n = n[:k.start()] + (k[1].split(" as ")[0] if k.start() == 0 or n[k.start() - 1] in " (<&" else "") + n[k.end():]
        return n[:110]
    contoh, tumpuk = [], []
    for b in subprocess.run(["perf", "script", "--no-inline", "-i", "/tmp/perf.data", "-F", "tid,time,ip,sym,dso"], capture_output=True, text=True, errors="replace").stdout.split("\n"):
        if m := re.match(r"\s*(\d+)\s+([\d.]+):", b): tumpuk = []; contoh.append((nama.get(m[1], "baru"), float(m[2]), tumpuk)); continue
        if m := re.match(r"\s*([0-9a-f]+) (.*) \((.*)\)$", b): tumpuk.append(bersih(peta[bisect.bisect_right(alamat_, int(m[1], 16) - awal) - 1][2]) if "cheip-servo" in m[3] else "JIT" if "executable-memory" in m[3] or "JIT" in m[3] else m[2])
    json.dump({"lepas": lepas, "contoh": contoh}, gzip.open(f"{foto}/contoh.json.log", "wt"))
    tanya({"shot": f"{foto}/kerja.png"}, "shot")
os.killpg(p.pid, signal.SIGKILL)
