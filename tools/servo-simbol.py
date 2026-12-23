"""nm -nC lewat stdin, laporan servo-macet.sh sebagai argumen: alamat di program kita diganti nama fungsinya"""
import bisect, re, sys

peta = [b.rstrip("\n").split(" ", 2) for b in sys.stdin if b[:1] == "0"]
alamat = [int(p[0], 16) for p in peta]


def nama(m):
    i = bisect.bisect_right(alamat, int(m[1], 16)) - 1
    n = re.sub(r"::h[0-9a-f]{16}$|<impl [^>]*>|\{\{closure\}\}", "", peta[i][2]) if i >= 0 else m[1]
    while (k := re.sub(r"<[^<>]*>", "", n)) != n: n = k
    return "\n        < " + n[:150]


for b in open(sys.argv[1]): print(re.sub(r" < ([0-9a-f]{5,7})(?= <|$)", nama, b.rstrip()) if re.search(r"Script|cheip-servo:|GstPlay|Constell", b) else b.rstrip()[:200])
