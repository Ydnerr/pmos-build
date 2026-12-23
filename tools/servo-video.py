"""Berapa CPU per detik waktu sebuah video diputar, sendirian dan di halaman seperti Shorts (bayangan teks di atasnya)"""
import json, os, re, signal, socket, subprocess, sys, time
import servo_halaman as h

mesin, foto = sys.argv[1:]
V = '<video id=a src=/film.mp4 loop onclick=this.play() style="position:absolute;left:0;top:0;width:360px;height:612px;object-fit:cover"></video>'
KEPALA = "<!doctype html><meta name=viewport content='width=device-width'><title>%s</title><style>body{margin:0;background:#000;color:#fff;font:15px sans-serif}</style>"
h.HALAMAN["/sendiri"] = KEPALA % "Sendiri" + V
GAMBAR = '<img src="' + h.BESAR + '" style="position:absolute;left:0;top:0;width:360px;height:612px;filter:brightness(.9)">'
TEKS = '<div style="position:absolute;left:0;top:364px;width:360px;height:248px;filter:%s;pointer-events:none">' + "<p>Judul video yang panjang sekali #shorts</p>" * 4 + "</div>"
BAYANG = "drop-shadow(0 1px 4px rgba(0,0,0,.3))"
h.HALAMAN["/teks"] = KEPALA % "Teks" + V + TEKS % "none"
h.HALAMAN["/terang"] = KEPALA % "Terang" + GAMBAR + V
h.HALAMAN["/bayang"] = KEPALA % "Bayang" + V + TEKS % BAYANG
h.HALAMAN["/buram"] = KEPALA % "Buram" + V + TEKS % "blur(4px)"
GERAK = '<style>@keyframes g{to{transform:translateX(200px)}}</style><div style="position:absolute;left:0;top:500px;width:60px;height:60px;background:red;animation:g 1s linear infinite alternate"></div>'
h.HALAMAN["/gterang"] = KEPALA % "Gterang" + GAMBAR + GERAK
h.HALAMAN["/gbayang"] = KEPALA % "Gbayang" + GERAK + TEKS % BAYANG
h.HALAMAN["/gdua"] = KEPALA % "Gdua" + GAMBAR + GERAK + TEKS % BAYANG
PENUH = '<style>@keyframes p{to{transform:translateY(-60px)}}</style><div style="position:absolute;left:0;top:0;width:360px;height:700px;background:linear-gradient(red,blue);opacity:.5;animation:p 1s linear infinite alternate"></div>'
h.HALAMAN["/ppolos"] = KEPALA % "Ppolos" + PENUH + TEKS % "none"
h.HALAMAN["/pterang"] = KEPALA % "Pterang" + GAMBAR + PENUH
h.HALAMAN["/pbayang"] = KEPALA % "Pbayang" + PENUH + TEKS % BAYANG
h.HALAMAN["/pdua"] = KEPALA % "Pdua" + GAMBAR + PENUH + TEKS % BAYANG
h.HALAMAN["/shorts"] = KEPALA % "Shorts" + GAMBAR + V + TEKS % BAYANG
h.mulai()
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")


jejak = os.environ.get("JEJAK")


def utas(pid):
    j = {}
    for t in os.listdir(f"/proc/{pid}/task"):
        try: n, i = open(f"/proc/{pid}/task/{t}/stat").read().split("(", 1)[1].rsplit(")", 1)
        except OSError: continue
        n = "llvmpipe" if n.startswith("llvmpipe") else n.split(":")[0] if ":" in n else n
        j[n] = j.get(n, 0) + sum(map(int, i.split()[11:13])) / 100
    return j


for nama in os.environ.get("HALAMAN", "sendiri teks terang bayang buram shorts").split():
    p = subprocess.Popen([mesin], start_new_session=True, stdout=open(f"{foto}/video-{nama}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, **({"GALLIUM_TRACE": f"{jejak}-{nama}"} if jejak else {}), "HOME": f"/tmp/video-{nama}", "CHEIP_SERVO_TEST": "1"})
    time.sleep(3)
    s = socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.2); isi = b""

    def tanya(m, kunci=None):
        global isi
        s.sendall(json.dumps(m).encode() + b"\n"); batas = time.time() + 10
        while kunci and time.time() < batas:
            try: isi += s.recv(1 << 20)
            except TimeoutError: continue
            *b, isi = isi.split(b"\n")
            for x in map(json.loads, b):
                if kunci in x: return x[kunci]
    tanya({"go": f"{h.SITUS}/{nama}"}); time.sleep(3)
    tanya({"finger": ["down", 180, 300, 0]}); time.sleep(0.06); tanya({"finger": ["up", 180, 300, 0]}); time.sleep(6)
    tanya({"frames": 1}, "frames"); lalu = utas(p.pid); t = time.time(); time.sleep(10)
    kini = utas(p.pid); t = time.time() - t; f = tanya({"frames": 1}, "frames")
    beda = {n: (d - lalu.get(n, 0)) / t * 100 for n, d in kini.items()}
    print(f"{os.environ.get('force_gl_renderer', '-'):7} {nama:8} {sum(beda.values()):4.0f}% satu inti: " + ", ".join(f"{n} {v:.0f}" for n, v in sorted(beda.items(), key=lambda x: -x[1]) if v >= 1) + f" | {f} | detik {tanya({'js': 'document.title'}, 'js')}", flush=True)
    tanya({"shot": f"{foto}/video-{nama}.png"}, "shot")
    if jejak:
        # gambar-gambar terakhir: apa yang digambar, ke mana, berapa kali
        os.killpg(p.pid, signal.SIGTERM); time.sleep(2)
        ke, urut, isi_c, n_c, jumlah = "?", [], [], 0, {}
        for baris in open(f"{jejak}-{nama}", errors="replace"):
            if "<call " in baris: isi_c = []
            isi_c.append(baris[:6000])
            if "</call>" not in baris: continue
            c = "".join(isi_c); isi_c = []; m = re.search(r"method='(\w+)'", c)
            if not m: continue
            m = m[1]; jumlah[m] = jumlah.get(m, 0) + 1
            if m == "set_framebuffer_state":
                if n_c < 1: print(c[:1500])
                n_c += 1
                ke = "x".join(re.findall(r"<member name='(?:width|height)'><uint>(\d+)", c)[:2]) + " " + " ".join(re.findall(r"<ptr>(\w+)", c)[1:2])
                urut.append([("== ke", ke), 1])
            elif m in ("draw_vbo", "clear", "clear_render_target", "blit", "resource_copy_region", "flush", "flush_frontbuffer", "texture_unmap"):
                i = re.findall(r"<member name='instance_count'><uint>(\d+)", c); n = re.findall(r"<member name='count'><uint>(\d+)", c)
                k = (m, i and f"x{i[0]}" or "", n and n[0] or "")
                if urut and urut[-1][0] == k: urut[-1][1] += 1
                else: urut.append([k, 1])
        print("   jejak", sorted(jumlah.items(), key=lambda t: -t[1])[:30], len(urut), flush=True)
        urut = urut[-int(os.environ.get("BARIS", "160")):]
        for k, n in urut: print("    ", *k, f"({n} kali)" if n > 1 else "")
    try: os.killpg(p.pid, signal.SIGKILL)
    except OSError: pass
    p.wait(); time.sleep(1)
