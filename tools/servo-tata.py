"""Tata letak sebuah halaman di Servo dibandingkan dengan Chromium: elemen mana yang ukurannya beda, dan gayanya"""
import base64, json, os, signal, socket, subprocess, sys, time, urllib.request
import websocket

mesin, foto, *alamat = sys.argv[1:]
UA = "Mozilla/5.0 (Linux; Android 16; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36"
GAYA = ["display", "position", "width", "height", "minHeight", "maxHeight", "aspectRatio", "objectFit", "marginTop", "marginBottom", "gridTemplateColumns", "gridTemplateRows", "gridArea", "flex", "alignSelf", "overflow", "transform", "fontSize", "lineHeight", "backgroundColor", "color", "zIndex", "inset", "containerType", "contain"]
UKUR = """(() => { const h = []; const jalan = (e, j) => { let i = 0; for (const a of e.children) { i++; if (['SCRIPT','STYLE','LINK','TEMPLATE','NOSCRIPT'].includes(a.tagName)) continue;
  const r = a.getBoundingClientRect(), s = getComputedStyle(a); if (s.display === 'none') continue; const p = j + '>' + a.localName + ':' + i;
  h.push([p, (a.getAttribute('class') || '').slice(0, 90), Math.round(r.x), Math.round(r.y + scrollY), Math.round(r.width), Math.round(r.height), %s.map(n => s[n]), a.children.length ? '' : (a.textContent || a.currentSrc || '').trim().slice(0, 40)]);
  if (a.localName !== 'svg') jalan(a, p); } }; jalan(document.body, ''); return JSON.stringify([innerWidth, document.documentElement.scrollHeight, h]) })()""" % json.dumps(GAYA)


def servo(nama, url):
    sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/tata-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/tata", "CHEIP_SERVO_TEST": "1"})
    time.sleep(3)
    s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.3); sisa = [b""]

    def tanya(m, kunci):
        s.sendall(json.dumps(m).encode() + b"\n"); batas = time.time() + 25
        while time.time() < batas:
            try: sisa[0] += s.recv(1 << 20)
            except TimeoutError: continue
            *b, sisa[0] = sisa[0].split(b"\n")
            for x in map(json.loads, b):
                if kunci in x: return x[kunci]
    s.sendall(json.dumps({"go": url}).encode() + b"\n"); time.sleep(12)
    hasil = json.loads(tanya({"js": UKUR}, "js"))
    for i in range(6):
        tanya({"js": f"scrollTo(0, {i * 612})"}, "js"); time.sleep(1.5)
        tanya({"shot": f"{foto}/{nama}-servo-{i}.png"}, "shot")
    os.killpg(p.pid, signal.SIGKILL)
    return hasil


def chrome(nama, url):
    p = subprocess.Popen(["chromium", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--remote-debugging-port=9222", "--remote-allow-origins=*", "--user-data-dir=/tmp/chr", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try: tab = [t for t in json.load(urllib.request.urlopen("http://127.0.0.1:9222/json")) if t["type"] == "page"][0]; break
        except Exception: time.sleep(0.5)
    w, n = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=60), [0]

    def cdp(m, **a):
        n[0] += 1; w.send(json.dumps({"id": n[0], "method": m, "params": a}))
        while True:
            j = json.loads(w.recv())
            if j.get("id") == n[0]: return j.get("result")
    cdp("Emulation.setDeviceMetricsOverride", width=360, height=612, deviceScaleFactor=2, mobile=True)
    cdp("Emulation.setTouchEmulationEnabled", enabled=True); cdp("Emulation.setUserAgentOverride", userAgent=UA)
    cdp("Page.enable"); cdp("Page.navigate", url=url); time.sleep(12)
    hasil = json.loads(cdp("Runtime.evaluate", expression=UKUR)["result"]["value"])
    for i in range(6):
        cdp("Runtime.evaluate", expression=f"scrollTo(0, {i * 612})"); time.sleep(1.5)
        open(f"{foto}/{nama}-chrome-{i}.png", "wb").write(base64.b64decode(cdp("Page.captureScreenshot", format="png")["data"]))
    p.kill()
    return hasil


for a in alamat:
    nama, url = a.split("=", 1)
    (ls, ts, s), (lc, tc, c) = servo(nama, url), chrome(nama, url)
    print(f"== {nama} {url}: lebar {ls}/{lc}, tinggi halaman Servo {ts}, Chrome {tc}, elemen {len(s)}/{len(c)}", flush=True)
    S, C = {e[0]: e for e in s}, {e[0]: e for e in c}
    beda = lambda p, i: p in S and p in C and abs(S[p][i] - C[p][i]) > 6
    n = 0
    for p, e in S.items():
        if p not in C or n > 45: continue
        induk, anak = p.rsplit(">", 1)[0], [q for q in S if q.startswith(p + ">")]
        # lebar: yang paling luar; tinggi: yang paling dalam
        apa = ("lebar " if beda(p, 4) and not beda(induk, 4) else "") + ("tinggi " if beda(p, 5) and not any(beda(q, 5) for q in anak) else "")
        if not apa: continue
        n += 1; g = C[p]
        print(f"- {apa}{p.split('>')[-1]} .{e[1]} '{e[7]}'\n    Servo {e[2:6]}  Chrome {g[2:6]}\n    " + "; ".join(f"{k}: {x} | {y}" for k, x, y in zip(GAYA, e[6], g[6]) if x != y), flush=True)
