"""Laporan servo-macet.sh dari HP: alamat di program kita jadi nama fungsi.
   zcat servo-hasil/simbol.gz | python3 tools/servo-simbol.py laporan.txt   (simbol.gz: artifact servo-biner-... build yang sama)"""
import bisect, re, sys

peta = [b.rstrip("\n").split(" ", 2) for b in sys.stdin if b[:1] == "0"]
alamat = [int(p[0], 16) for p in peta]


def nama(m):
    n = re.sub(r"::h[0-9a-f]{16}$", "", peta[bisect.bisect_right(alamat, int(m[1], 16)) - 1][2])
    while k := re.search(r"<([^<>]*)>", n):  # <A as B>::f jadi A::f, a::<B>::f jadi a::f
        n = n[:k.start()] + (k[1].split(" as ")[0] if k.start() == 0 or n[k.start() - 1] in " (<&" else "") + n[k.end():]
    return "\n        < " + n[:150]


for b in open(sys.argv[1]): print(re.sub(r" < ([0-9a-f]{5,7})(?= <|$)", nama, b.rstrip()))
