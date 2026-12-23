"""Shorts: CPU per thread waktu memuat, sesudah diam, dan sesudah diketuk; apa yang dilakukan pemutarnya"""
import json, os, signal, socket, subprocess, sys, time

mesin, foto, *alamat = sys.argv[1:]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")


def utas(pid):
    j = {}
    for t in os.listdir(f"/proc/{pid}/task"):
        n, i = open(f"/proc/{pid}/task/{t}/stat").read().split("(", 1)[1].rsplit(")", 1)
        j[n] = j.get(n, 0) + sum(map(int, i.split()[11:13])) / 100
    return j


TANYA = """(() => { const v = [...document.querySelectorAll('video')]; return location.pathname + ' elemen ' + document.querySelectorAll('*').length + ' | ' +
  v.map(v => ['net', v.networkState, 'siap', v.readyState, v.paused ? 'diam' : 'jalan', v.muted ? 'bisu' : 'suara', v.videoWidth + 'x' + v.videoHeight, v.currentTime, (v.currentSrc || v.src).slice(0, 60), v.error?.message].join(' ')).join(' || ') +
  ' | pesan: ' + [...document.querySelectorAll('.ytp-error, .ytp-error-content, yt-player-error-message-renderer, .player-error, [class*=error]')].map(e => e.innerText).filter(Boolean).slice(0, 3).join(' / ') +
  ' | MSE ' + typeof MediaSource + ' mp4 ' + document.createElement('video').canPlayType('video/mp4; codecs="avc1.42001E, mp4a.40.2"') + ' vp9 ' + document.createElement('video').canPlayType('video/webm; codecs="vp9"') })()"""
for a in alamat:
    nama, url = a.split("=", 1)
    os.makedirs(f"/tmp/lama-{nama}", exist_ok=True)
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/lama-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": f"/tmp/lama-{nama}", "CHEIP_SERVO_TEST": "1"})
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
    for detik, apa in ((6, ""), (12, "tutup"), (14, "ketuk"), (20, ""), (30, ""), (31, "geser"), (36, ""), (46, "")):
        time.sleep(max(0, detik - (time.time() - mulai)))
        kini = utas(p.pid); f = tanya({"frames": 1}, "frames")
        print(f"{detik:4} s  " + ", ".join(f"{n} {d - lalu.get(n, 0):.1f}" for n, d in sorted(kini.items(), key=lambda t: lalu.get(t[0], 0) - t[1])[:6]) + f"  frame {f}\n       {tanya({'js': TANYA}, 'js')}", flush=True)
        kini = utas(p.pid); lalu = kini
        tanya({"shot": f"{foto}/{nama}-{detik}.png"}, "shot")
        if apa in ("ketuk", "tutup"):
            x, y = (180, 300) if apa == "ketuk" else (281, 78)
            kirim({"finger": ["down", x, y, 0]}); time.sleep(0.06); kirim({"finger": ["up", x, y, 0]})
        if apa == "geser":
            kirim({"finger": ["down", 180, 500, 0]})
            for y in range(480, 80, -20): kirim({"finger": ["move", 180, y, 0]}); time.sleep(0.016)
            kirim({"finger": ["up", 180, 90, 0]})
    os.killpg(p.pid, signal.SIGKILL); p.wait(); time.sleep(1)
