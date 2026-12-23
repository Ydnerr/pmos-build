"""tools/servo-laci.html: yang hijau digeser transform (digambar tanpa skrip), yang ungu left (skrip): tempatnya harus sama"""
import glob, json, os, signal, socket, subprocess, sys, time

from PIL import Image

mesin, foto, *_ = sys.argv[1:]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/laci2.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": "/tmp/laci", "CHEIP_SERVO_TEST": "1"})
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


js = lambda k: tanya({"js": k}, "js"); jari = lambda a, x, y: kirim({"finger": [a, x, y, 0]})
NAMA = ["translate", "persen", "scale0", "rotate", "dua lapis", "ditunda", "opacity", "ke none", "kurva", "dibalik", "dihentikan", "iframe"]


def layar(nama):
    subprocess.run(["weston-screenshooter"], cwd=foto); os.rename(max(glob.glob(f"{foto}/wayland-screenshot-*"), key=os.path.getmtime), f"{foto}/{nama}.png")
    g, hasil = Image.open(f"{foto}/{nama}.png").convert("RGB"), []
    for i, n in enumerate(NAMA):
        y = i * 45
        def tepi(baris, warna, dari):
            t = [x / 2 for x in range(0, 640) if all(abs(a - b) < 90 for a, b in zip(g.getpixel((x, baris * 2)), warna))]
            return (t[-1] if dari else t[0]) if t else None
        h, u = tepi(y + 10, (0, 160, 0), n == "scale0"), tepi(y + 32, (160, 0, 160), n == "scale0")
        hasil.append(f"{n} {h}/{u}" if n != "rotate" else "")
    return " | ".join(x for x in hasil if x)


kirim({"go": "file:///w/tools/servo-laci.html"}); time.sleep(4); print("awal   ", layar("semua-awal"))
for sibuk in (0, 1):
    for arah in ("pergi", "pulang"):
        js("location.reload()") if arah == "pergi" and sibuk else None
        if arah == "pergi" and sibuk: time.sleep(3)
        jari("down", 350, 600); jari("up", 350, 600); tanya({"frames": 1}, "frames"); js(f"jalan({sibuk})"); t0 = time.time()
        for n in range(6):
            time.sleep(0.12); t = time.time() - t0; print(f"{'sibuk' if sibuk else 'bebas'} {arah} {t * 1000:5.0f} ms", layar(f"semua-{sibuk}-{arah}-{n}"), flush=True)
        time.sleep(3); print(f"{'sibuk' if sibuk else 'bebas'} {arah} akhir   ", layar(f"semua-{sibuk}-{arah}-akhir"), tanya({"frames": 1}, "frames"), js("JSON.stringify(catat.splice(0))"), flush=True)
os.killpg(p.pid, signal.SIGKILL)
