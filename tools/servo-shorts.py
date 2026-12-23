"""YouTube Shorts digeser dengan jari tiruan di Servo dan Chromium: apa yang bergerak, dan apakah masih menjawab"""
import base64, json, os, signal, socket, subprocess, sys, time, urllib.request
import websocket

mesin, foto, *alamat = sys.argv[1:]
UA = "Mozilla/5.0 (Linux; Android 16; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36"
AWAL = """(() => { window.__e = []; addEventListener('error', e => __e.push('error ' + e.message)); addEventListener('unhandledrejection', e => __e.push('janji ' + e.reason));
 for (const k of ['error', 'warn']) { const l = console[k]; console[k] = (...a) => { __e.push(k + ' ' + a.map(String).join(' ').slice(0, 200)); l.apply(console, a) } }
 for (const t of ['touchstart','touchmove','touchend','touchcancel','scroll','scrollend','transitionend','transitioncancel','play','pause','loadstart','stalled','waiting','playing']) addEventListener(t, e => { (window.__n ??= {})[t] = (__n[t] || 0) + 1 }, true); return 'siap' })()"""
POHON = """(() => { const out = []; const jalan = (e, d) => { for (const a of e.children) { const r = a.getBoundingClientRect(), s = getComputedStyle(a); if (['SCRIPT','STYLE','LINK','TEMPLATE','svg'].includes(a.tagName) || s.display === 'none' || out.length > 90) continue;
  if (r.height >= 100 && r.width >= 200) out.push(' '.repeat(d) + a.localName + '.' + (a.getAttribute('class') || '').slice(0, 60) + (a.id ? '#' + a.id : '') + ' ' + [r.x, r.y, r.width, r.height].map(Math.round) + ' ' + s.position + ' ' + s.overflowY + (s.transform !== 'none' ? ' ' + s.transform : '') + (s.scrollSnapType && s.scrollSnapType !== 'none' ? ' snap ' + s.scrollSnapType : '') + (s.touchAction !== 'auto' ? ' touch ' + s.touchAction : '')); jalan(a, d + 1) } }; jalan(document.body, 0); return out.join('\\n') })()"""
KINI = """(() => { const n = e => e.localName + '.' + (e.getAttribute('class') || '').slice(0, 50) + (e.id ? '#' + e.id : ''), k = e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round).join(',') };
 const out = [location.href + ' y=' + scrollY + ' fokus ' + document.hasFocus() + ' ' + document.visibilityState];
 for (const e of document.querySelectorAll('*')) { const s = getComputedStyle(e); if (e.scrollHeight > e.clientHeight + 4 && /auto|scroll/.test(s.overflowY) && e.clientHeight > 200) out.push('  geser ' + n(e) + ' ' + k(e) + ' top=' + Math.round(e.scrollTop) + '/' + e.scrollHeight);
  if (s.transform !== 'none' && e.getBoundingClientRect().height > 200) out.push('  transform ' + n(e) + ' ' + k(e) + ' ' + s.transform + ' ' + s.transition) }
 for (const e of document.querySelectorAll('[class*=carousel-item], ytm-reel-item, [class*=reel-item], [class*=shorts-video]')) if (out.length < 24) out.push('  isi ' + n(e) + ' ' + k(e) + ' ' + (e.getAttribute('style') || '').slice(0, 90));
 for (const v of document.querySelectorAll('video')) out.push('  video ' + k(v) + ' paused=' + v.paused + ' ready=' + v.readyState + ' net=' + v.networkState + ' t=' + v.currentTime.toFixed(1) + ' err=' + (v.error && v.error.code) + ' ' + (v.currentSrc || v.src || '').slice(0, 70));
 out.push('  kejadian ' + JSON.stringify(window.__n || {}) + ' ' + JSON.stringify((window.__e || []).splice(0).slice(0, 8))); return out.join('\\n') })()"""


def coba(b, nama, url, js, jari, potret):
    print(f"\n======== {b} {nama}", flush=True); js(AWAL); time.sleep(12); print(js(POHON), flush=True); print(js(KINI), flush=True); potret(f"{foto}/{nama}-{b}-0.png")
    for i in range(1, 7):
        y = 470
        jari("down", 180, y)
        for _ in range(12): time.sleep(1 / 60); y -= 26; jari("move", 180, y)
        jari("up", 180, y)
        for t in (0.15, 0.6, 2.0):
            time.sleep(t); m = time.time(); r = js(KINI); print(f"-- geser {i} +{t} s, dijawab {time.time() - m:.2f} s: {r}", flush=True)
        potret(f"{foto}/{nama}-{b}-{i}.png")


def servo(nama, url):
    sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/shorts-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/shorts", "CHEIP_SERVO_TEST": "1"})
    time.sleep(3)
    s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.3); sisa = [b""]
    kirim = lambda m: s.sendall(json.dumps(m).encode() + b"\n")

    def tanya(m, kunci):
        kirim(m); batas = time.time() + 20
        while time.time() < batas:
            try: sisa[0] += s.recv(1 << 20)
            except TimeoutError: continue
            *b, sisa[0] = sisa[0].split(b"\n")
            for x in map(json.loads, b):
                if kunci in x: return x[kunci]
    kirim({"go": url}); time.sleep(4)
    coba("servo", nama, url, lambda k: tanya({"js": k}, "js"), lambda a, x, y: kirim({"finger": [a, x, y, 0]}), lambda f: print("foto", tanya({"shot": f}, "shot")))
    print(tanya({"frames": 1}, "frames")); os.killpg(p.pid, signal.SIGKILL)
    print("".join(open(f"{foto}/shorts-{nama}.log"))[-2500:], flush=True)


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
    cdp("Page.enable"); cdp("Page.navigate", url=url); time.sleep(4)
    jari = lambda a, x, y: cdp("Input.dispatchTouchEvent", type={"down": "touchStart", "move": "touchMove", "up": "touchEnd"}[a], touchPoints=[] if a == "up" else [{"x": x, "y": y}])
    coba("chrome", nama, url, lambda k: cdp("Runtime.evaluate", expression=k)["result"].get("value"), jari, lambda f: open(f, "wb").write(base64.b64decode(cdp("Page.captureScreenshot", format="png")["data"])))
    p.kill()


for a in alamat:
    servo(*a.split("=", 1)); chrome(*a.split("=", 1))
