#!/bin/sh
# Jalanin SELAMA layarnya beku: cheip-shell lagi nunggu siapa. Isi layar dan data nggak ikut, cuma nama fungsi
P=$(pgrep -o -x cheip-shell)
echo "== cheip-shell $P: $(cat /proc/$P/wchan)"; sudo cat /proc/$P/stack | head -n 12
sudo gdb -p "$P" -batch -ex 'set pagination off' -ex 'thread apply all bt 30' 2> /dev/null | sed 's/0x[0-9a-f]* in //; s/ (.*from/ from/' |
	awk -v RS= -v ORS='\n\n' -v main="LWP $P[ )]" '$0 ~ main || /gst|v4l/' | cut -c1-110 | head -n 150
echo "== kernel"; sudo dmesg | grep -i 'venus\|vcodec\|hung\|blocked for\|msm_gpu\|hangcheck' | tail -n 12
