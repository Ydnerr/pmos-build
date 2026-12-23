"""Halaman wadah dan SVG, sendiri-sendiri, dengan backtrace"""
import json, os, signal, socket, subprocess, sys, time
import servo_halaman as h
mesin, foto = sys.argv[1:]
W = h.HALAMAN["/wadah"]
a, b = W.index("<svg"), W.index("</svg>") + 6
h.HALAMAN["/tanpa-svg"] = W[:a] + W[b:]
h.HALAMAN["/svg"] = W[:W.index("<div id=wadah")] + W[a:b]
h.mulai()
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
for nama in ("tanpa-svg", "svg", "wadah"):
    log = f"{foto}/wadah-{nama}.log"
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(log, "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": f"/tmp/wadah-{nama}", "CHEIP_SERVO_TEST": "1", "RUST_BACKTRACE": "1"})
    time.sleep(3)
    s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.2); isi = b""

    def tanya(m, kunci=None):
        global isi
        s.sendall(json.dumps(m).encode() + b"\n"); batas = time.time() + 5
        while kunci and time.time() < batas:
            try: isi += s.recv(1 << 20)
            except TimeoutError: continue
            *b, isi = isi.split(b"\n")
            for x in map(json.loads, b):
                if kunci in x: return x[kunci]
    tanya({"go": f"{h.SITUS}/{nama}"}); time.sleep(2)
    for naskah in ("document.title", "[...document.querySelectorAll('#a, #b')].map(e => e.getBoundingClientRect().width).join()", "wadah.style.width = '300px', [a, b].map(e => e.getBoundingClientRect().width).join()", "getComputedStyle(d).fill + getComputedStyle(c).stopColor"):
        print(f"{nama:10} {naskah[:60]:60} {tanya({'js': naskah}, 'js')}", flush=True)
    tanya({"shot": f"{foto}/wadah-{nama}.png"}, "shot")
    os.killpg(p.pid, signal.SIGKILL); p.wait(); time.sleep(1)
    print("".join(b for b in open(log) if "GL:" not in b and "Servo is up" not in b)[:7000], flush=True)
