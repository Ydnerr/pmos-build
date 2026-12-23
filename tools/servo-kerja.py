"""Shorts: kerja tiap thread per geser dan selama film jalan, lama tiap panggilan pemutar, dan berapa lama skripnya tertahan"""
import http.server, json, os, re, signal, socket, subprocess, sys, threading, time

mesin, foto, *alamat = sys.argv[1:]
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
            for i in range(dari, len(film), 32768): self.wfile.write(film[i:i + 32768]); time.sleep(0.06)
        except OSError: pass


threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 8123), Film).serve_forever, daemon=True).start()
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/kerja.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/shorts", "CHEIP_SERVO_TEST": "1"})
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
    kirim({"go": a.split("=", 1)[1]}); time.sleep(12); js(JS); jari("down", 180, 300); jari("up", 180, 300); time.sleep(5); print(js(KINI))
    k = kerja(); time.sleep(10); beda(k, kerja(), 10, "film jalan, per detik"); print(js(KINI)); print("   tertahan", js("JSON.stringify(__g.splice(0))"), "\n   panggilan", js("(() => { const j = JSON.stringify(__t); __t = {}; return j })()"))
    k = kerja(); n = 12
    for i in range(n):
        y = 470; jari("down", 180, y)
        for _ in range(10): time.sleep(1 / 60); y -= 30; jari("move", 180, y)
        jari("up", 180, y); time.sleep(3)
        if i % 3 == 2: print("  ", js(KINI), "tertahan", js("JSON.stringify(__g.splice(0))"), flush=True)
    beda(k, kerja(), n, "per geser (3 detik)")
    t = json.loads(js("JSON.stringify(__t)"))
    for nama, (x, d, m) in sorted(t.items(), key=lambda v: -v[1][1]): print(f"   {nama}: {x / n:.1f} kali per geser, {d / n:.1f} ms per geser, terlama {m:.0f} ms")
    if os.environ.get("KERJA") == "perf":
        import bisect, collections, gzip
        utas = max((sum(map(int, open(f"/proc/{p.pid}/task/{t}/stat").read().rsplit(")", 1)[1].split()[11:13])), t) for t in os.listdir(f"/proc/{p.pid}/task") if open(f"/proc/{p.pid}/task/{t}/comm").read().startswith("Script"))[1]
        awal = next(int(b.split("-")[0], 16) for b in open(f"/proc/{p.pid}/maps") if "/cheip-servo" in b)
        g = subprocess.Popen(["perf", "record", "-e", "cycles", "-c", "3000000", "--call-graph", "fp", "-t", utas, "-o", "/tmp/perf.data", "--", "sleep", "19"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for i in range(6):
            y = 470; jari("down", 180, y)
            for _ in range(10): time.sleep(1 / 60); y -= 30; jari("move", 180, y)
            jari("up", 180, y); time.sleep(2.9)
        print(g.communicate()[1].decode()[-200:])
        peta = [b.rstrip("\n").split(" ", 2) for b in gzip.open("/w/servo-hasil/simbol.gz", "rt") if b[0] == "0"]; alamat_ = [int(x[0], 16) for x in peta]

        def bersih(n):
            n = re.sub(r"::h[0-9a-f]{16}$|\\.llvm\\.\\d+|\\{shim:[^}]*\\}", "", n)
            while k := re.search(r"<([^<>]*)>", n): n = n[:k.start()] + (k[1].split(" as ")[0] if k.start() == 0 or n[k.start() - 1] in " (<&" else "") + n[k.end():]
            return n[:140]
        diri, ikut, jumlah, tumpuk, aneh = collections.Counter(), collections.Counter(), 0, [], 0

        def tutup():
            global jumlah
            if tumpuk: jumlah += 1; diri[tumpuk[0]] += 1; ikut.update(set(tumpuk)); tumpuk.clear()
        for k in ("perf evlist -v -i /tmp/perf.data", "perf script -i /tmp/perf.data -F time | wc -l", "perf script --no-inline -i /tmp/perf.data -F time,ip,sym,dso | grep -c ':'", "perf report -i /tmp/perf.data --stdio --no-children -g none --sort dso 2>/dev/null | grep % | head -12"):
            print("$", k); print(subprocess.run(k, shell=True, capture_output=True, text=True).stdout[:1500], flush=True)
        isi = subprocess.run(["perf", "script", "--no-inline", "-i", "/tmp/perf.data", "-F", "time,ip,sym,dso"], capture_output=True, text=True, errors="replace").stdout.split("\n")
        print("\n".join(isi[:60]))
        diri_ = collections.Counter()
        for b in subprocess.run(["perf", "script", "-G", "-i", "/tmp/perf.data", "-F", "ip,sym,dso"], capture_output=True, text=True, errors="replace").stdout.split("\n"):
            m = re.match(r"\s*([0-9a-f]+) (.*) \((.*)\)$", b)
            if m: diri_["JIT" if "executable-memory" in m[3] or "JIT" in m[3] else bersih(peta[bisect.bisect_right(alamat_, int(m[1], 16) - awal) - 1][2]) if "cheip-servo" in m[3] else m[2] + " (" + m[3].split("/")[-1] + ")"] += 1
        print("== daun saja,", sum(diri_.values()), "contoh"); print("\n".join(f"  {x / 6:6.1f} ms/geser  {n}" for n, x in diri_.most_common(70)))
        for b in isi:
            m = re.match(r"\s+([0-9a-f]+) (.*) \((.*)\)$", b)
            if not m:
                if not b.strip() or b.rstrip().endswith(":"): tutup()
                elif aneh < 12: aneh += 1; print("aneh:", b[:200])
                continue
            if "cheip-servo" in m[3]: tumpuk.append(bersih(peta[bisect.bisect_right(alamat_, int(m[1], 16) - awal) - 1][2]))
            else: tumpuk.append("JIT" if "executable-memory" in m[3] or "JIT" in m[3] or m[3] == "[unknown]" else m[2].split("+")[0] + " (" + m[3].split("/")[-1] + ")")
        tutup(); print(f"== perf: {jumlah} contoh, 1 ms per contoh, 6 geser")
        for judul, c, k in (("sendiri", diri, 45), ("termasuk yang dipanggilnya", ikut, 170)):
            print("--", judul)
            for n, x in c.most_common(k): print(f"  {x / 6:6.1f} ms/geser  {n}")
    tanya({"shot": f"{foto}/kerja.png"}, "shot")
os.killpg(p.pid, signal.SIGKILL)
