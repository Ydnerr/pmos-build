# Kiriman LRCLIB buat satu lagu: panjangnya, jumlah baris berwaktu, dan waktu baris terakhirnya.
# "lama" dan "baru" = yang dipilih Ferro 0.5.0 dan 0.5.1 (from_lrclib di src/lyrics.rs). Teksnya nggak dicetak.
import json, re, sys, urllib.parse, urllib.request
judul, artis, detik = sys.argv[1].split("|")
r = urllib.request.Request("https://lrclib.net/api/search?" + urllib.parse.urlencode({"track_name": judul, "artist_name": artis}), headers={"User-Agent": "Ferro test (https://github.com/Ydnerr/ferro)"})
def ujung(h):
    t = [int(m) * 60 + float(s) for m, s, isi in re.findall(r"^\[(\d+):(\d+\.\d+)\](.*)$", h["syncedLyrics"] or "", re.M) if isi.strip()]
    return len(t), max(t, default=0)
dekat = [(h, *ujung(h)) for h in json.load(urllib.request.urlopen(r, timeout=20)) if not h["instrumental"] and abs(h["duration"] - float(detik)) <= 3]
akhir = max((u for _, _, u in dekat), default=0)
beda = lambda h: abs(h["duration"] - float(detik))
lama = min(dekat, key=lambda x: (not x[0]["syncedLyrics"], beda(x[0])), default=None)
baru = min(dekat, key=lambda x: (not x[0]["syncedLyrics"], x[2] < akhir - 10, beda(x[0])), default=None)
for x in dekat:
    h, n, u = x
    print(f"LIRIK id {h['id']}, {h['duration']} dtk, {n} baris, terakhir {int(u // 60)}:{u % 60:05.2f}, teks polos {len((h['plainLyrics'] or '').split())} kata", "<- lama" * (x is lama), "<- baru" * (x is baru))
