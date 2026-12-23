"""Shorts: CPU per thread waktu memuat, sesudah diam, dan sesudah diketuk; apa yang dilakukan pemutarnya"""
import json, re, os, signal, socket, subprocess, sys, time, urllib.error, urllib.request

mesin, foto, *alamat = sys.argv[1:]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")


GAYA = ["display", "position", "width", "height", "minHeight", "maxHeight", "aspectRatio", "objectFit", "marginTop", "marginBottom", "gridTemplateColumns", "gridTemplateRows", "gridArea", "flex", "alignSelf", "overflow", "transform", "fontSize", "lineHeight", "backgroundColor", "color", "zIndex", "inset", "containerType", "contain"]
UKUR = """(() => { const h = []; const jalan = (e, j) => { let i = 0; for (const a of e.children) { i++; if (['SCRIPT','STYLE','LINK','TEMPLATE','NOSCRIPT'].includes(a.tagName)) continue;
  const r = a.getBoundingClientRect(), s = getComputedStyle(a); if (s.display === 'none') continue; const p = j + '>' + a.localName + ':' + i;
  h.push([p, (a.getAttribute('class') || '').slice(0, 90), Math.round(r.x), Math.round(r.y + scrollY), Math.round(r.width), Math.round(r.height), %s.map(n => s[n]), a.children.length ? '' : (a.textContent || a.currentSrc || '').trim().slice(0, 40)]);
  if (a.localName !== 'svg') jalan(a, p); } }; jalan(document.body, ''); return JSON.stringify([innerWidth, document.documentElement.scrollHeight, h]) })()""" % json.dumps(GAYA)
TITIK = """(() => { scrollTo(0, 700); const g = e => { const s = getComputedStyle(e), b = getComputedStyle(e, '::before'), a = getComputedStyle(e, '::after'); const r = e.getBoundingClientRect();
  const d = (s, t) => ['backgroundColor','backgroundImage','maskImage','opacity','mixBlendMode','filter','backdropFilter'].map(k => s[k] && !['none','normal','1','rgba(0, 0, 0, 0)','auto',''].includes(s[k]) ? t + k + '=' + String(s[k]).slice(0, 260) : '').filter(Boolean).join('; ');
  return e.localName + '.' + (e.getAttribute('class') || '').slice(0, 80) + ' ' + [r.x, r.y, r.width, r.height].map(Math.round) + ' ' + d(s, '') + (b.content !== 'none' ? ' ::before ' + b.content + ' ' + b.width + 'x' + b.height + ' ' + d(b, '') : '') + (a.content !== 'none' ? ' ::after ' + a.content + ' ' + a.width + 'x' + a.height + ' ' + d(a, '') : '') + (e.localName === 'canvas' ? ' kanvas ' + e.width + 'x' + e.height : ''); };
  return document.elementsFromPoint(180, 300).map(g).join('\\n') + '\\n-- gambar\\n' + [...document.querySelectorAll('img,video,canvas,picture')].filter(e => e.getBoundingClientRect().width).map(e => { const j = []; for (let a = e, i = 0; a && i < 6; a = a.parentElement, i++) { const s = getComputedStyle(a), r = a.getBoundingClientRect(); j.push(a.localName + '.' + (a.getAttribute('class') || '').slice(0, 60) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + ['display','position','width','height','maxWidth','aspectRatio','objectFit','gridTemplateColumns','inset','minWidth'].map(k => k + ':' + s[k]).join(' ')) } return (e.currentSrc || e.src || '').slice(0, 110) + ' asli ' + (e.naturalWidth || e.videoWidth || e.width) + 'x' + (e.naturalHeight || e.videoHeight || e.height) + ' attr ' + e.getAttribute('width') + 'x' + e.getAttribute('height') + ' style ' + e.getAttribute('style') + '\\n     ' + j.join('\\n     ') }).join('\\n') })()"""


def utas(pid):
    j = {}
    for t in os.listdir(f"/proc/{pid}/task"):
        n, i = open(f"/proc/{pid}/task/{t}/stat").read().split("(", 1)[1].rsplit(")", 1)
        j[n] = j.get(n, 0) + sum(map(int, i.split()[11:13])) / 100
    return j


TANYA_SIAP = """[document.readyState, document.fonts.status, 'animasi ' + (document.getAnimations ? document.getAnimations().length : '?'), 'svg ' + document.querySelectorAll('svg').length, 'gambar belum ' + [...document.images].filter(i => !i.complete).length].join(', ')"""
TANYA = """(() => { const v = [...document.querySelectorAll('video')]; return location.pathname + ' elemen ' + document.querySelectorAll('*').length + ' | ' +
  v.map(v => ['net', v.networkState, 'siap', v.readyState, v.paused ? 'diam' : 'jalan', v.muted ? 'bisu' : 'suara', v.videoWidth + 'x' + v.videoHeight, v.currentTime, (v.currentSrc || v.src).slice(0, 60), v.error?.message].join(' ')).join(' || ') +
  ' | pesan: ' + [...document.querySelectorAll('.ytp-error, .ytp-error-content, yt-player-error-message-renderer, .player-error, [class*=error]')].map(e => e.innerText).filter(Boolean).slice(0, 3).join(' / ') +
  ' | MSE ' + typeof MediaSource + ' mp4 ' + document.createElement('video').canPlayType('video/mp4; codecs="avc1.42001E, mp4a.40.2"') + ' vp9 ' + document.createElement('video').canPlayType('video/webm; codecs="vp9"') })()"""
for a in alamat:
    nama, url = a.split("=", 1)
    os.makedirs(f"/tmp/lama-{nama}", exist_ok=True)
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/lama-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": f"/tmp/lama-{nama}", "CHEIP_SERVO_TEST": "1", "RUST_LOG": "error"})
    time.sleep(3)
    s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.2)
    isi = b""

    def kirim(m): s.sendall(json.dumps(m).encode() + b"\n")

    def tanya(m, kunci):
        global isi
        kirim(m); batas = time.time() + 10
        while time.time() < batas:
            try: isi += s.recv(1 << 20)
            except TimeoutError: continue
            *b, isi = isi.split(b"\n")
            for x in map(json.loads, b):
                if kunci in x: return x[kunci]

    print(f"== {nama} {url}", flush=True)
    lalu = utas(p.pid); kirim({"go": url}); mulai = time.time()
    for detik, apa in (((6, ""), (12, "tutup"), (14, "ketuk"), (20, ""), (30, ""), (31, "geser"), (36, ""), (46, "")) if "youtube" in url else ((8, "gulir"), (12, ""), (18, ""), (30, ""))):
        time.sleep(max(0, detik - (time.time() - mulai)))
        kini = utas(p.pid); f = tanya({"frames": 1}, "frames")
        print(f"{detik:4} s  " + ", ".join(f"{n} {d - lalu.get(n, 0):.1f}" for n, d in sorted(kini.items(), key=lambda t: lalu.get(t[0], 0) - t[1])[:6]) + f"  frame {f}\n       {tanya({'js': TANYA}, 'js')}", flush=True)
        print("       siap:", tanya({"js": TANYA_SIAP}, "js"), flush=True)
        kini = utas(p.pid); lalu = kini
        if detik in (36,):
            print("       berat:", tanya({"js": """[...document.querySelectorAll('*')].map(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); const a = ['filter','backdropFilter','mixBlendMode','maskImage','webkitMaskImage','clipPath','opacity','willChange','animationName','transform','boxShadow'].filter(k => s[k] && !['none','normal','1','auto','0'].includes(s[k])).map(k => k + '=' + String(s[k]).slice(0, 90)); return a.length && r.width > 40 && r.height > 40 ? e.localName + '.' + String(e.getAttribute('class') || '').slice(0, 50) + ' ' + [r.x, r.y, r.width, r.height].map(Math.round) + ' ' + s.position + ' ' + a.join('; ') : '' }).filter(Boolean).join('\\n         ')"""}, "js"), flush=True)
        if detik == -1:
            for v in tanya({"js": "[...document.querySelectorAll('video')].map(v => v.currentSrc || v.src).join(' ')"}, "js").split():
                for n in ("", "bytes=0-1000"):
                    q = urllib.request.Request(v, headers={"User-Agent": "Mozilla/5.0 (Android 10; Mobile; rv:140.0) Gecko/140.0 Firefox/140.0", "Referer": "https://m.youtube.com/", **({"Range": n} if n else {})})
                    try: r = urllib.request.urlopen(q, timeout=15); h, k = r.headers, r.status
                    except urllib.error.HTTPError as e: h, k = e.headers, e.code
                    except Exception as e: print("       langsung:", e); continue
                    print("       langsung", n, k, {x: h[x] for x in ("Content-Type", "Content-Length", "Content-Range", "Access-Control-Allow-Origin", "Location", "Cross-Origin-Resource-Policy") if h[x]}, " ".join(x for x in v.split("?")[-1].split("&") if x.split("=")[0] in ("itag", "mime", "c", "clen", "dur", "n", "pot", "ratebypass")), flush=True)
        t = time.time(); r = tanya({"shot": f"{foto}/{nama}-{detik}.png"}, "shot"); print(f"       foto {r} sesudah {time.time() - t:.1f} s", flush=True)
        if apa in ("ketuk", "tutup"):
            x, y = (180, 300) if apa == "ketuk" else (281, 78)
            kirim({"finger": ["down", x, y, 0]}); time.sleep(0.06); kirim({"finger": ["up", x, y, 0]})
        if apa in ("titik", "ukur"): t = time.time(); print("      ", apa, len(str(tanya({"js": TITIK if apa == "titik" else UKUR}, "js"))), f"{time.time() - t:.1f} s", flush=True)
        if apa == "gulir": tanya({"js": "scrollTo(0, 700)"}, "js")
        if detik >= 8:
            print("       raf:", tanya({"js": """(() => { if (!window.raf) { window.raf = {}; const tambah = k => window.raf[k] = (window.raf[k] || 0) + 1; const nama = e => e.nodeName + '.' + String(e.className?.baseVal ?? e.className ?? '').slice(0, 40);
              const o = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = f => { tambah('raf ' + String(f).slice(0, 120)); return o(f) };
              new MutationObserver(l => l.forEach(m => tambah('ubah ' + nama(m.target) + ' ' + m.type + ' ' + (m.attributeName || '')))).observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
              const R = new ResizeObserver(l => l.forEach(x => tambah('ukuran ' + nama(x.target)))); document.querySelectorAll('*').forEach(e => R.observe(e));
              for (const e of ['transitionrun', 'transitionend', 'animationstart', 'animationiteration', 'scroll', 'resize']) addEventListener(e, x => tambah(e + ' ' + nama(x.target) + ' ' + (x.propertyName || x.animationName || '')), true) }
              const r = Object.entries(window.raf).sort((a, b) => b[1] - a[1]).slice(0, 22); window.raf = {}; const t = k => 0; return r.map(x => x.join(' = ')).join(' ## ') })()"""}, "js"), flush=True)
        if apa == "geser":
            kirim({"finger": ["down", 180, 500, 0]})
            for y in range(480, 80, -20): kirim({"finger": ["move", 180, y, 0]}); time.sleep(0.016)
            kirim({"finger": ["up", 180, 90, 0]})
    os.killpg(p.pid, signal.SIGKILL); p.wait(); time.sleep(1)
    baris = [re.sub(r"^\[\S+ ", "", b)[:230] for b in open(f"{foto}/lama-{nama}.log", errors="replace")]
    print("       log", len(baris), "baris;", [b for b in baris if "creenshot" in b][-12:], flush=True)
    from collections import Counter
    print("       terbanyak", Counter(re.sub(r"[0-9]+", "N", b)[:110] for b in baris).most_common(12), flush=True)
