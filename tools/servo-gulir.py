"""Menggulir halaman biasa dengan CPU sepelan HP: gambar per detik dan jeda terpanjang, waktu halamannya diam dan waktu masih dimuat"""
import json, os, signal, socket, subprocess, sys, threading, time

mesin, nama, foto, *alamat = sys.argv[1:]
rumah = f"/tmp/gulir-{nama}"; subprocess.run(["rm", "-rf", rumah]); sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/gulir-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "HOME": rumah, "CHEIP_SERVO_TEST": "1"})
G = f"/sys/fs/cgroup/hp{p.pid}"; tulis = lambda f, i: open(f, "w").write(str(i)); punya = set(); pelan = threading.Event()
os.makedirs(G, exist_ok=True); tulis(f"{G}/cgroup.type", "threaded"); tulis("/sys/fs/cgroup/cgroup.subtree_control", "+cpu"); tulis(f"{G}/cgroup.subtree_control", "+cpu")


def setel(lambat):
    """Tiap thread 1/8 inti runner, semuanya bersama 4/8, seperti empat Cortex-A53"""
    tulis(f"{G}/cpu.max", "5000 10000" if lambat else "max 10000"); (pelan.set if lambat else pelan.clear)()
    for t in punya:
        try: tulis(f"{G}/{t}/cpu.max", "1250 10000" if lambat else "max 10000")
        except OSError: pass


def jaga():
    while p.poll() is None:
        for t in set(os.listdir(f"/proc/{p.pid}/task")) - punya:
            try:
                if open(f"/proc/{p.pid}/task/{t}/comm").read().startswith("llvmpipe"): continue
                os.makedirs(f"{G}/{t}", exist_ok=True); tulis(f"{G}/{t}/cgroup.type", "threaded"); tulis(f"{G}/{t}/cpu.max", "1250 10000" if pelan.is_set() else "max 10000"); tulis(f"{G}/{t}/cgroup.threads", t); punya.add(t)
            except OSError: pass
        time.sleep(0.02)


threading.Thread(target=jaga, daemon=True).start()
time.sleep(3); s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.2); sisa, keadaan = [b""], {}
kirim = lambda m: s.sendall(json.dumps(m).encode() + b"\n")


def baca(kunci=None, lama=30):
    batas = time.time() + lama
    while time.time() < batas:
        try: sisa[0] += s.recv(1 << 20)
        except TimeoutError: continue
        *b, sisa[0] = sisa[0].split(b"\n")
        for x in map(json.loads, b):
            keadaan.update(x.get("state", {}))
            if kunci in x: return x[kunci]


def tanya(m, kunci): kirim(m); return baca(kunci)


jari = lambda a, x, y: kirim({"finger": [a, x, y, 0]})


def usap(arah=-1):
    y = 470 if arah < 0 else 170; jari("down", 180, y)
    for _ in range(12): time.sleep(1 / 60); y += arah * 25; jari("move", 180, y)
    jari("up", 180, y)


def gulir(n, arah=-1):
    """n usapan, sedetik sekali: gambar per detik dan jeda terpanjang tiap usapan"""
    h = []
    for _ in range(n):
        tanya({"frames": 1}, "frames"); t = time.time(); usap(arah); time.sleep(0.8); f = tanya({"frames": 1}, "frames"); h.append((f["count"] / (time.time() - t), f["longest_ms"]))
    return f"{sum(a for a, _ in h) / n:5.1f} gambar/detik, jeda terpanjang {sum(b for _, b in h) / n:4.0f} ms (tiap usapan: " + " ".join(f"{b:.0f}" for _, b in h) + ")"


for a in alamat:
    n, u = a.split("=", 1); setel(False); kirim({"go": u}); baca("tidak ada", 12)
    gulir(4); gulir(4, 1); setel(True); time.sleep(2)
    print(f"{nama:6} {n:8} diam  {gulir(6)}", flush=True); setel(False); time.sleep(1); kirim({"go": "about:blank"}); baca("tidak ada", 2)
    setel(True); keadaan.clear(); kirim({"go": u}); t = time.time(); baca("tidak ada", 5); h = gulir(8)
    while keadaan.get("loading") is not False and time.time() - t < 60: baca("tidak ada", 0.5)
    print(f"{nama:6} {n:8} dimuat {h}; selesai dimuat {time.time() - t:.0f} s", flush=True)
os.killpg(p.pid, signal.SIGKILL)
