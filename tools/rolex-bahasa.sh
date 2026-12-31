#!/bin/sh
# Hapus bahasa Android yang dipasang tangan (setprop persist.sys.locale), biar yang kepakai bahasa
# dari Cheip. Setelan itu disimpan di data Android dan menang dari yang dikirim Cheip.
set -eu
D=$(sed -n 's/^lxc.mount.entry = \([^ ]*\) data none.*/\1/p' /var/lib/waydroid/lxc/waydroid/config* | head -n 1)
P="$D/property/persistent_properties"
[ -f "$P" ] || { echo "Nggak ketemu: $P"; exit 1; }
rc-service waydroid-container stop >/dev/null 2>&1 || true
cp -p "$P" "$P.lama"
python3 - "$P" <<'P'
import sys
p = sys.argv[1]; b = open(p, 'rb').read(); keep = b''; i = n = 0
while i < len(b):  # protobuf: satu catatan = 0x0a, panjang, isi
    j, l, s = i + 1, 0, 0
    while True:
        l |= (b[j] & 127) << s; s += 7; j += 1
        if b[j - 1] < 128: break
    r = b[i:j + l]; i = j + l
    if r[0] == 0x0a and b'\x0a\x12persist.sys.locale' in r: n += 1
    else: keep += r
open(p, 'wb').write(keep)
print('Setelan tangan dihapus' if n else 'Nggak ada setelan tangan')
P
grep '^persist.sys.locale' /var/lib/waydroid/waydroid.cfg || echo 'Bahasa dari Cheip: belum ada, dikirim waktu Android dinyalain'
