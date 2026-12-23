"""Halaman kecil untuk tes browser, dari server di sini supaya tidak perlu internet.

    python3 servo_halaman.py        server saja, di http://127.0.0.1:8000

Dipakai servo-tes-mesin.py (shell tiruan) dan servo_in_cheip.rs (shell Cheip yang asli).
"""
import http.server
import threading
import urllib.parse

PORT = 8000
JARINGAN_IKLAN = ("ads.doubleclick.net", "cdn.taboola.com")
SITUS = f"http://127.0.0.1:{PORT}"
ZIP = bytes(range(256)) * 12000  # 3 MB
diminta = []  # (host, path, header) semua permintaan ke server


def halaman(judul, isi, kepala=""):
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>{judul}</title><link rel=icon href=/ikon.png>{kepala}
<style>body{{font:16px/1.5 sans-serif;margin:16px}} a,button,input,select{{font-size:16px}} p{{margin:16px 0}}</style>
<h1>{judul}</h1>{isi}"""


KALIMAT = "Browser ini memakai mesin Servo. Kalimat berikutnya cukup panjang supaya berpindah baris beberapa kali di layar HP."
BESAR = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='1900' height='600'%3E%3Crect width='100%25' height='100%25' fill='teal'/%3E%3C/svg%3E"
HALAMAN = {
    "/satu": halaman("Satu", f'<p id=teks>{KALIMAT}</p><p><a id=ke-dua href=/dua>Pergi ke halaman kedua</a></p>'
                             '<p><a id=baru href=/dua target=_blank>Di tab baru</a></p>'
                             '<p><a id=zip href=/berkas.zip>Ambil berkas</a></p><p><a id=apk href="/ambil?id=1">Ambil aplikasi</a></p>'),
    "/dua": halaman("Dua", "<p>Halaman kedua.</p>"),
    "/halaman.zip": halaman("Bukan berkas", "<p>Alamatnya .zip, isinya halaman.</p>"),
    "/kue": halaman("Kue", "<p>Kue disimpan.</p>"),
    "/iklan": halaman("Iklan", '<p>Ada iklan di sini.</p><div class=adsbygoogle style="height:90px;background:red"></div>'
                               f'<iframe src="http://{JARINGAN_IKLAN[0]}:{PORT}/dua"></iframe>'
                               + "".join(f'<script src="http://{h}:{PORT}/iklan.js"></script>' for h in JARINGAN_IKLAN)),
    "/isian": halaman("Isian", """<p><input id=kolom placeholder=Ketik></p><p><input id=berkas type=file></p>
<p><select id=pilih><option>Satu<option>Dua<optgroup label=Lain><option>Tiga<option disabled>Empat</optgroup></select></p>
<p><button id=penuh onclick="document.documentElement.requestFullscreen()">Layar penuh</button></p>"""),
    "/nakal": halaman("Nakal", "<p>Membuka jendela sendiri.</p><script>window.open('/dua')</script>"),
    "/gelap": halaman("Gelap", "<p>Halaman yang bisa gelap: teksnya terang, jadi kanvasnya harus gelap.</p>",
                      "<style>:root{color-scheme:light dark}</style>"),
    "/lebar": halaman("Lebar", f"""<div class=petak><p>{KALIMAT}</p><div class=baris><img class=penuh src="{BESAR}"></div>
<div class=baris><img class=paling src="{BESAR}"></div><img class=penuh src="{BESAR}"></div>""",
                      """<style>.petak{display:grid;grid-template-columns:1fr} .baris{display:flex} img{height:auto}
.penuh{width:100%;max-width:640px} .paling{max-width:100%}</style>"""),
    # ukuran dari wadahnya, dan warna SVG dari var()
    "/wadah": halaman("Wadah", """<div id=wadah><div id=a></div><div id=b></div></div><svg width=100 height=40><linearGradient id=g><stop stop-color="var(--w)"></stop></linearGradient>
<rect width=50 height=40 fill="var(--w)" style="--x:1"></rect><rect x=50 width=50 height=40 fill="url(#g)"></rect></svg>""",
                      """<style>:root{--w:#00a000} #wadah{container-type:inline-size;width:200px} #wadah div{height:20px;background:teal} #a{width:50cqw}
@container (width > 150px){#b{width:77px}} @container (width > 250px){#b{width:99px}}</style>"""),
    "/skrip": halaman("Skrip", """<p id=hasil>Tanpa skrip</p><script>document.querySelector("#hasil").textContent = "Skrip jalan"</script><script src=/skrip.js></script>
<style>@keyframes putar { to { opacity: .5 } } #hasil { animation: putar 1s infinite }</style>
<noscript><p id=ganti>Ini gantinya.</p></noscript><p><button id=tombol onclick="document.querySelector('#hasil').textContent = 'Tombol jalan'">Tombol</button></p>"""),
    "/film": halaman("Film", "<video id=a src=/film.mp4 width=320 muted loop onclick=this.play()></video><video id=b src=/rusak.mp4 width=320 height=90 onclick=this.play()></video>"
                             "<style>@keyframes putar { to { opacity: .5 } } h1 { animation: putar 1s infinite }</style>"),
    "/gerak": halaman("Gerak", "<div id=roda></div><p>Berputar terus.</p>", """<style>@keyframes putar { to { transform: rotate(1turn) } }
#roda{width:300px;height:300px;background:conic-gradient(teal,gold,teal);animation:putar 3s linear infinite}</style>"""),
    # skrip yang tidak pernah selesai, 20 ms tiap kali: carousel, permainan
    "/sibuk": halaman("Sibuk", """<div id=kotak style="position:relative">Geser</div><script>let n = 0; (function terus() {
const mulai = performance.now(); while (performance.now() - mulai < 20); kotak.style.left = ++n % 90 + 'px'; requestAnimationFrame(terus); })()</script>"""),
    # laci yang bergeser waktu skripnya sibuk: Shorts, menu samping
    "/laci": halaman("Laci", """<div id=laci onclick="this.style.transform = 'translateX(200px)'; requestAnimationFrame(() => setTimeout(() => {
const mulai = performance.now(); while (performance.now() - mulai < 2500); }, 50))"></div>""",
                     "<style>#laci{width:100px;height:100px;background:#00a000;transition:transform 2s linear}</style>"),
    # jari sudah pergi sebelum skripnya sempat melihat: menu tahan-lama tidak boleh terbuka, dan yang
    # digeser harus mulai bergeser walaupun skripnya masih lama sibuk
    "/usap": halaman("Usap", """<div id=kotak></div><script>var tahan, y, hasil = [];
const sibuk = lama => { const mulai = performance.now(); while (performance.now() - mulai < lama); };
addEventListener('touchstart', () => { tahan = setTimeout(() => hasil.push('menu'), 300); sibuk(700); });
addEventListener('touchmove', e => { clearTimeout(tahan); y = Math.round(e.changedTouches[0].clientY) });
addEventListener('touchend', () => { hasil.push(y); setTimeout(() => sibuk(2000));
kotak.style.cssText = 'transition:transform 1s linear;transform:translateX(200px)'; kotak.offsetWidth; sibuk(1200); });</script>""",
                     "<style>#kotak{width:100px;height:100px;background:#00a000}</style>"),
    # halaman yang masih banyak kerjanya (sedang dimuat) harus tetap bisa digulir
    "/antre": halaman("Antre", """<div id=kotak></div><p style="height:3000px"></p><script>
const sibuk = lama => { const mulai = performance.now(); while (performance.now() - mulai < lama); };
document.documentElement.addEventListener('touchmove', () => {}, { passive: false });
addEventListener('touchstart', () => { for (let i = 0; i < 20; i++) setTimeout(() => sibuk(100)) });</script>""",
                      "<style>#kotak{width:100px;height:100px;background:#00a000}</style>"),
    # kolom tulis yang bukan <input>: claude.ai, WhatsApp, X
    "/tulis": halaman("Tulis", """<div id=tulis contenteditable=true style="min-height:90px;border:1px solid" onbeforeinput="window.data = event.data"></div>"""),
    # yang tidak ada di Servo dan kita tambahkan (src/missing.js)
    "/animasi": halaman("Animasi", """<p id=satu>Satu</p><script>
const a = document.querySelector('#satu').animate([{ opacity: 0 }, { opacity: 1, color: 'red' }], { duration: 200, fill: 'forwards' });
a.pause(); a.play();
a.finished.then(async () => {
  const sidik = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('cheip')));
  setTimeout(() => window.hasil = [a.playState, document.querySelector('#satu').style.color, navigator.maxTouchPoints, 'ontouchstart' in window, sidik.length].join('|'), 50);
});</script>"""),
    "/panjang": halaman("Panjang", "".join(f"<p>{i}. {KALIMAT}</p>" for i in range(1, 31))
                        + '<p><input id=bawah placeholder="Kolom paling bawah"></p>'),
}


class Server(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def handle(self):
        try:
            super().handle()
        except ConnectionError:
            pass  # unduhan yang dibatalkan

    def log_message(self, *_):
        pass

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        diminta.append((self.headers.get("Host", "").split(":")[0], self.path, dict(self.headers)))
        kepala, kode = {}, 200
        if url.path in HALAMAN:
            isi, jenis = HALAMAN[url.path].encode(), "text/html; charset=utf-8"
            if url.path == "/kue":
                kepala["Set-Cookie"] = "kue=enak; Max-Age=99999"
        elif url.path == "/alih":
            isi, jenis, kode = b"", "text/plain", 302
            kepala["Location"] = "/berkas.zip"
        elif url.path == "/berkas.zip":
            isi, jenis = ZIP, "application/zip"
        elif url.path == "/ambil":
            isi, jenis = ZIP[:100000], "application/vnd.android.package-archive"
        elif url.path == "/film.mp4":
            film, dari = open("/tmp/film.mp4", "rb").read(), int(self.headers.get("Range", "bytes=0-")[6:].split("-")[0])
            isi, jenis, kode = film[dari:], "video/mp4", 206
            kepala["Content-Range"] = f"bytes {dari}-{len(film) - 1}/{len(film)}"
        elif url.path == "/rusak.mp4":
            isi, jenis = b"bukan film" * 999, "video/mp4"
        elif url.path == "/skrip.js":
            isi, jenis = b"window.luar = 1", "text/javascript"
        elif url.path == "/iklan.js":
            isi, jenis = b"window.iklan = 1", "text/javascript"
        elif url.path == "/ikon.png":
            isi, jenis = IKON, "image/png"
        else:
            isi, jenis, kode = b"tidak ada", "text/plain", 404
        self.send_response(kode)
        for nama, nilai in {"Content-Type": jenis, "Content-Length": len(isi), **kepala}.items():
            self.send_header(nama, str(nilai))
        self.end_headers()
        self.wfile.write(isi)


def png(lebar, warna):
    import struct
    import zlib

    def bagian(nama, isi):
        return struct.pack(">I", len(isi)) + nama + isi + struct.pack(">I", zlib.crc32(nama + isi))
    baris = b"".join(b"\0" + bytes(warna) * lebar for _ in range(lebar))
    kepala = struct.pack(">IIBBBBB", lebar, lebar, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + bagian(b"IHDR", kepala) + bagian(b"IDAT", zlib.compress(baris)) + bagian(b"IEND", b"")


IKON = png(32, (0, 106, 106))


def mulai():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Server).serve_forever()
