"""Shorts: CPU per thread waktu memuat, sesudah diam, dan sesudah diketuk; apa yang dilakukan pemutarnya"""
import json, re, os, signal, socket, subprocess, sys, time, urllib.error, urllib.request

mesin, foto, *alamat = sys.argv[1:]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")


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
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/lama-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": f"/tmp/lama-{nama}", "CHEIP_SERVO_TEST": "1", "RUST_LOG": "error,script::dom::window::window=debug,script::dom::window=debug,constellation::constellation_webview=debug,servo_constellation=debug,paint=debug"})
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
    for detik, apa in (((6, ""), (12, "tutup"), (14, "ketuk"), (20, ""), (30, ""), (31, "geser"), (36, ""), (46, "")) if "youtube" in url else ((8, ""), (12, "gulir"), (18, ""), (30, ""))):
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
        if apa == "gulir": tanya({"js": "scrollTo(0, 2448)"}, "js")
        if detik >= 8:
            print("       gerak:", tanya({"js": """(window.catat || (window.catat = [], new MutationObserver(l => l.forEach(m => catat.push(m.target.nodeName + '.' + (m.target.className?.baseVal ?? m.target.className ?? '') + ' ' + m.type + ' ' + (m.attributeName || '') + ' ' + String(m.target.getAttribute?.(m.attributeName) || '').slice(0, 60)))).observe(document, { subtree: true, childList: true, attributes: true, characterData: true }), window.catat)).slice(-6).join(' ## ') + ' | jumlah ' + window.catat.length + ' | transisi ' + [...document.querySelectorAll('*')].filter(e => { const s = getComputedStyle(e); return s.animationName !== 'none' && s.display !== 'none' }).slice(0, 12).map(e => e.nodeName + '.' + (e.className?.baseVal ?? e.className) + ':' + getComputedStyle(e).animationName + '/' + getComputedStyle(e).animationIterationCount + '/' + getComputedStyle(e).animationPlayState).join(', ') + ' | belum ' + [...document.images].filter(i => !i.complete && i.getBoundingClientRect().top < 1500 && i.getBoundingClientRect().bottom > -500).map(i => (i.currentSrc || i.src).slice(-60) + ' ' + i.loading).join(', ')"""}, "js"), flush=True)
        if apa == "geser":
            kirim({"finger": ["down", 180, 500, 0]})
            for y in range(480, 80, -20): kirim({"finger": ["move", 180, y, 0]}); time.sleep(0.016)
            kirim({"finger": ["up", 180, 90, 0]})
    os.killpg(p.pid, signal.SIGKILL); p.wait(); time.sleep(1)
    baris = [re.sub(r"^\[\S+ ", "", b)[:230] for b in open(f"{foto}/lama-{nama}.log", errors="replace")]
    print("       log", len(baris), "baris;", [b for b in baris if "creenshot" in b][-12:], flush=True)
    from collections import Counter
    print("       terbanyak", Counter(re.sub(r"[0-9]+", "N", b)[:110] for b in baris).most_common(12), flush=True)
