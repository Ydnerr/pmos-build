"""Skrip yang menanyakan tempat sebuah laci di tengah jalan harus mendapat tempatnya saat itu"""
import json, os, signal, socket, subprocess, sys, time

mesin, foto, *_ = sys.argv[1:]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/laci3.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/laci3", "CHEIP_SERVO_TEST": "1"})
time.sleep(3); s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.3); sisa = [b""]
kirim = lambda m: s.sendall(json.dumps(m).encode() + b"\n")


def tanya(m, kunci, lama=30):
    kirim(m); batas = time.time() + lama
    while time.time() < batas:
        try: sisa[0] += s.recv(1 << 20)
        except TimeoutError: continue
        *b, sisa[0] = sisa[0].split(b"\n")
        for x in map(json.loads, b):
            if kunci in x: return x[kunci]


js = lambda k: tanya({"js": k}, "js")
kirim({"go": "file:///w/tools/servo-laci.html"}); time.sleep(4)
kirim({"finger": ["down", 350, 600, 0]}); kirim({"finger": ["up", 350, 600, 0]})
for cara in ("e.getBoundingClientRect().x", "new DOMMatrix(getComputedStyle(e).transform).e", "null"):
    js("location.reload()"); time.sleep(3)
    js("""(() => { const e = document.querySelector('.geser'); window.__h = []; let t0 = 0, n = 0;
      e.addEventListener('transitionrun', () => { t0 = document.timeline.currentTime });
      const f = () => { n++; if (t0 && n %% 3 == 0) { const x = %s, u = (document.timeline.currentTime - t0) / 10; if (u < 200) __h.push([x, u]) } if (!t0 || document.timeline.currentTime - t0 < 2100) requestAnimationFrame(f) };
      requestAnimationFrame(f); jalan(0); return 1 })()""" % cara)
    time.sleep(3); h = json.loads(js("JSON.stringify(__h)"))
    beda = [abs(a - b) for a, b in h if a is not None]
    print(cara, "| contoh", len(h), "| selisih terbesar", round(max(beda), 2) if beda else "-", "px |", [[round(a or 0, 1), round(b, 1)] for a, b in h[:4]], flush=True)
# kerja skripnya selama satu laci bergeser dua detik
def kerja():
    n = {}
    for t in os.listdir(f"/proc/{p.pid}/task"):
        a = open(f"/proc/{p.pid}/task/{t}/stat").read(); w = a.rsplit(")", 1)[1].split(); k = a[a.index("(") + 1:a.rindex(")")].split("#")[0].split(":")[0]; n[k] = n.get(k, 0) + (int(w[11]) + int(w[12])) * 10
    return n
for isi, nama in (("for (const e of document.querySelectorAll('.b, .pudar, .tunda, #balik, #batal, iframe')) e.remove()", "cuma transform"), ("for (const e of document.querySelectorAll('.a, .luar, #balik, #batal, iframe')) e.remove()", "cuma left")):
    js("location.reload()"); time.sleep(3); js(f"(() => {{ {isi}; return 1 }})()"); time.sleep(1); a = kerja()
    js("(() => { document.body.classList.toggle('on'); return 1 })()"); time.sleep(2.5); b = kerja()
    print("kerja 2 detik,", nama, {k: b[k] - a.get(k, 0) for k in b if b[k] - a.get(k, 0) >= 20 and not k.startswith("llvm")}, flush=True)
os.killpg(p.pid, signal.SIGKILL)
