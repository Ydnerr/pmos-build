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


TITIK = """(() => { scrollTo(0, 700); const g = e => { const s = getComputedStyle(e), b = getComputedStyle(e, '::before'), a = getComputedStyle(e, '::after'); const r = e.getBoundingClientRect();
  const d = (s, t) => ['backgroundColor','backgroundImage','maskImage','opacity','mixBlendMode','filter','backdropFilter'].map(k => s[k] && !['none','normal','1','rgba(0, 0, 0, 0)','auto',''].includes(s[k]) ? t + k + '=' + String(s[k]).slice(0, 260) : '').filter(Boolean).join('; ');
  return e.localName + '.' + (e.getAttribute('class') || '').slice(0, 80) + ' ' + [r.x, r.y, r.width, r.height].map(Math.round) + ' ' + d(s, '') + (b.content !== 'none' ? ' ::before ' + b.content + ' ' + b.width + 'x' + b.height + ' ' + d(b, '') : '') + (a.content !== 'none' ? ' ::after ' + a.content + ' ' + a.width + 'x' + a.height + ' ' + d(a, '') : '') + (e.localName === 'canvas' ? ' kanvas ' + e.width + 'x' + e.height : ''); };
  return document.elementsFromPoint(180, 300).map(g).join('\\n') + '\\n-- gambar\\n' + [...document.querySelectorAll('img,video,canvas,picture')].filter(e => e.getBoundingClientRect().width).map(e => { const j = []; for (let a = e, i = 0; a && i < 6; a = a.parentElement, i++) { const s = getComputedStyle(a), r = a.getBoundingClientRect(); j.push(a.localName + '.' + (a.getAttribute('class') || '').slice(0, 60) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + ['display','position','width','height','maxWidth','aspectRatio','objectFit','gridTemplateColumns','inset','minWidth'].map(k => k + ':' + s[k]).join(' ')) } return (e.currentSrc || e.src || '').slice(0, 110) + ' asli ' + (e.naturalWidth || e.videoWidth || e.width) + 'x' + (e.naturalHeight || e.videoHeight || e.height) + ' attr ' + e.getAttribute('width') + 'x' + e.getAttribute('height') + ' style ' + e.getAttribute('style') + '\\n     ' + j.join('\\n     ') }).join('\\n') })()"""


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
    r = tanya({"js": UKUR}, "js")
    if not r: print("servo tidak menjawab", "".join(open(f"{foto}/tata-{nama}.log"))[-1500:], flush=True); os.killpg(p.pid, signal.SIGKILL); return 0, 0, []
    print("-- titik sudut\n" + str(tanya({"js": """[...document.querySelectorAll('rect[class*=CornerDot]')].slice(0, 4).map(e => { const s = getComputedStyle(e), r = getComputedStyle(document.documentElement); const v = (e.getAttribute('fill').match(/--[a-z0-9-]+/) || [''])[0]; return [e.getAttribute('fill'), s.fill, s.opacity, s.animationName, v + '=' + s.getPropertyValue(v), 'root ' + r.getPropertyValue(v), 'body ' + getComputedStyle(document.body).getPropertyValue(v), 'svg ' + getComputedStyle(e.ownerSVGElement).getPropertyValue(v)].join(' | ') }).join('\\n')"""}, "js")), flush=True)
    hasil = json.loads(r); print("-- titik Servo\n" + str(tanya({"js": TITIK}, "js")), flush=True)
    for i in range(6):
        tanya({"js": f"scrollTo(0, {i * 612})"}, "js"); time.sleep(2.5)
        t = time.time(); r = tanya({"shot": f"{foto}/{nama}-servo-{i}.png"}, "shot"); print("foto", i, r, f"{time.time() - t:.1f} s", flush=True)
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
    cdp("DOM.enable"); cdp("CSS.enable"); akar = cdp("DOM.getDocument")["root"]["nodeId"]
    print("-- svg\n" + str(cdp("Runtime.evaluate", expression="[...document.querySelectorAll('svg')].filter(s => /Svg__/.test(s.getAttribute('class'))).slice(0, 2).map(s => s.outerHTML.slice(0, 3500)).join('\\n\\n')")["result"]["value"]))
    for q in ('rect[class*=CornerDot]',):
        for i in cdp("DOM.querySelectorAll", nodeId=akar, selector=q)["nodeIds"][:3]:
            m = cdp("CSS.getMatchedStylesForNode", nodeId=i); a = cdp("DOM.describeNode", nodeId=i)["node"]
            print(f"-- aturan {q}: {a['localName']} {a.get('attributes')}")
            for r in m.get("matchedCSSRules", []):
                r = r["rule"]
                if r["origin"] == "regular": print("   ", " ".join(["@container " + str(c.get("name", "")) + " " + c["text"] for c in r.get("containerQueries", [])] + ["@media " + c["text"] for c in r.get("media", [])] + ["@supports " + c["text"] for c in r.get("supports", [])]), r["selectorList"]["text"][:120], "{", " ".join(r["style"].get("cssText", "").split())[:900], "}")
    sys.stdout.flush()
    hasil = json.loads(cdp("Runtime.evaluate", expression=UKUR)["result"]["value"]); print("-- titik Chrome\n" + str(cdp("Runtime.evaluate", expression=TITIK)["result"].get("value")), flush=True)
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
        if p not in C or n > 60 or 'LinkText' in e[1] or e[4] == 0: continue
        induk, anak = p.rsplit(">", 1)[0], [q for q in S if q.startswith(p + ">")]
        # lebar: yang paling luar; tinggi: yang paling dalam
        apa = ("lebar " if beda(p, 4) and not beda(induk, 4) else "") + ("tinggi " if beda(p, 5) and not any(beda(q, 5) for q in anak) else "")
        if not apa: continue
        n += 1; g = C[p]
        print(f"- {apa}{p.split('>')[-1]} .{e[1]} '{e[7]}'\n    Servo {e[2:6]}  Chrome {g[2:6]}\n    " + "; ".join(f"{k}: {x} | {y}" for k, x, y in zip(GAYA, e[6], g[6]) if x != y), flush=True)
