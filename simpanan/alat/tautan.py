import sys,urllib.parse as u
b,t,f=sys.argv[1:4]
body=open(f).read()
l=f"https://github.com/cheipstudio-cmyk/cheip-os/compare/main...Ydnerr:cheip-os:{b}?quick_pull=1&title={u.quote(t,safe='')}&body={u.quote(body,safe='')}"
open(f"/home/claude/kirim/pr-{b}.link","w").write(l+"\n"); print(b,len(l))
