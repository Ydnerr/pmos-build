# PR ke Cheip OS: yang sudah dibuka dan yang berikutnya (per 23 Des 2026 23:25 WIB)

Menggantikan claude/pr-hardware-keys.md. PR #291 (port rolex) DI-MERGE 23 Des (squash 80f63a8). Sesudah itu PR kecil-kecil, satu hal per PR.

## Yang sudah dibuka (dibuat di atas main Cheip 2c5e927, saling nempel; 23 Des 23:20 masih nempel juga di main terbaru 703b5c7)

| PR | Branch di fork | Isi | Dibuka user |
|---|---|---|---|
| #370 | touch-off-panel (9ef6a82) | sentuhan di luar panel bukan tap (tombol bawah layar tidak lagi memencet baris terakhir) | 23 Des 20:48 |
| #371 | hardware-keys (7ba4184) | navigasi "Hardware keys", tanpa apa pun di layar | 23 Des 21:19 |
| #372 | linux-sandbox (86e2742) | app Linux kebuka walau /dev/media itu folder | 23 Des 21:28 |
| #373 | ended-apps (65d5e90) | app yang mati tidak menyisakan foto home dan tidak dikirimi sinyal lagi | 23 Des 21:31 |
| #374 | rolex-sound-16bit (502407c) | paket device: semua app keluar 16-bit (/etc/alsa/conf.d/50-rolex.conf), pkgrel 18 | 23 Des 21:41 |

User (23 Des 21:27, 21:33): cukup ini dulu, tunggu respons Cheip. Berikutnya dibuka setelah satu atau dua di-merge.

## Aturan mereka (CONTRIBUTING.md dan workflow, dibaca 23 Des)

- PR shell tidak butuh issue dulu (cuma app). Satu topik per PR. Tulis cara tesnya. Perubahan tampilan: foto sebelum dan sesudah.
- "No device checks in the shell": tidak boleh ada nama HP di kode shell. Baca kemampuan hardware saat jalan.
- Cek "Own folder only" memang merah untuk PR shell.
- PR yang cuma mengubah folder device sendiri dicoba di-merge otomatis (device-merge.yml), TAPI aturan branch main tetap minta review pemilik,
  jadi menunggu juga (terbukti di #374).
- Baris "I license this under GPL-3.0-or-later" = pernyataan user: dikosongkan di teks yang disiapkan, user yang mencentang.
- Claude tidak bisa membuka PR (API repo mereka ditolak, 403): Claude menyiapkan branch, cek, teks, dan tautan terisi
  (`compare/main...Ydnerr:cheip-os:<branch>?quick_pull=1&title=...&body=...`), user yang memencet di browser.
- Lihat keadaan PR tanpa API: `git ls-remote https://github.com/cheipstudio-cmyk/cheip-os.git 'refs/pull/*'`. Ada `refs/pull/N/merge` di atas main
  terbaru = tidak bentrok.

## Cek sebelum dikirim (pmos-build branch `pr-cek`)

- tools/pr-cek.txt = nama branch fork, satu per baris: kompilasi bagian HP (`--features device`, CI Cheip tidak melakukannya), tes, foto tegak dan
  miring (artifact foto-<branch>). 8-10 menit.
- tools/pr-cek-paket.txt = perubahan paket device: device_check.py Cheip + paketnya dibuild dan isinya dilihat. 1 menit.
- tools/pr-cek-skia.txt = build shell 64-bit persis seperti release.yml Cheip.
- Branch PR di fork boleh di-force-push (`--force-with-lease`) untuk rebase. main fork (61da8b9) tidak disentuh.

## Berikutnya: branch, teks dan tautannya SIAP, belum dibuka (user yang memencet, 1-2 PR setelah ada yang di-merge)

| Urutan | Branch | Isi | Sudah dicek |
|---|---|---|---|
| 1 | quick-settings-smooth (08ff5ce) | quick settings mulus di GPU pelan: 29 jadi sekitar 55 fps di HP | run 51359240675: device, tes, foto sama persis kecuali jam |
| 2 | lock-sound-level (8e55ff3) | bunyi lock tidak menggeser volume musik lagi | run 51365389447: device dan tes; di HP sejak 19 Des |
| 3 | skia-aarch64 (c451e72, di atas main 703b5c7) | shell 64-bit resmi ikut punya Skia (5 port sudah memintanya di shell.env) | run 51365629479: 21 menit pertama kali, biner 63 jadi 68 MB |
| 4 | quick-settings-handle (124a713) | pegangan panel tidak menimpa slider kecerahan | cocok dengan main, BENTROK dengan nomor 1: di-rebase setelah nomor 1 di-merge, teksnya baru dibuat saat itu |

- [Buka PR quick settings](https://github.com/cheipstudio-cmyk/cheip-os/compare/main...Ydnerr:cheip-os:quick-settings-smooth?quick_pull=1&title=Quick%20settings%20open%20smoothly%20on%20a%20slow%20GPU&body=%23%23%20What%0A%0AOpening%20the%20quick%20settings%20is%20smooth%20on%20a%20slow%20GPU.%20On%20a%20Redmi%204A%2C%20opening%20all%20the%20tiles%20goes%20from%2029%20fps%20to%20about%2055.%0A%0A-%20The%20tiles%20that%20wait%20under%20the%20first%20row%20and%20the%20brightness%20slider%20fade%20in%20as%20one%20group%2C%20clipped%20to%20where%20they%20are.%20The%20slider%20starts%20to%20fade%20in%20at%2035%25%20open%20instead%20of%2050%25%2C%20with%20the%20tiles.%0A-%20The%20label%20of%20the%20two%20wide%20tiles%20fades%20in%20through%20its%20text%20colour.%0A-%20With%20the%20panel%20down%20and%20at%20rest%2C%20what%20it%20covers%20is%20not%20drawn%3A%20the%20home%2C%20the%20switcher%2C%20a%20built-in%20app.%0A-%20While%20the%20panel%20slides%2C%20the%20panel%20and%20what%20is%20under%20it%20are%20each%20drawn%20once%20into%20a%20cached%20layer%2C%20then%20only%20moved.%0A%0A%23%23%20Why%0A%0AAn%20opacity%20over%20an%20item%20with%20children%20is%20drawn%20into%20a%20layer%20as%20large%20as%20the%20clip%2C%20here%20the%20whole%20screen.%20The%20waiting%20tiles%2C%20the%20slider%20and%20the%20two%20labels%20had%20one%20each%3A%20about%20ten%20full-screen%20layers%20in%20every%20frame%20of%20the%20opening.%20Under%20the%20panel%2C%20the%20home%20or%20the%20open%20app%20was%20drawn%20in%20every%20frame%20too%2C%20although%20the%20panel%27s%20background%20covers%20it.%0A%0A%23%23%20How%20it%20was%20tested%0A%0ADevice%20and%20version%3A%20Redmi%204A%20%28xiaomi-rolex%2C%20Adreno%20308%29%2C%20Cheip%20OS%200.6.42%20with%20this%20change%2C%20the%20shell%20built%20with%20Skia%0A%0AWhat%20you%20saw%3A%20opening%20the%20tiles%2029%20fps%20before%2C%20about%2055%20after%3B%20pulling%20the%20panel%20down%20about%2052.%20Tiles%2C%20slider%2C%20notifications%20and%20the%20app%20under%20the%20panel%20look%20and%20work%20as%20before.%0A%0AOn%20today%27s%20main%20it%20compiles%20for%20the%20phone%20%28%60--features%20device%60%29%20and%20the%20shell%27s%20tests%20pass.%20The%20pictures%20of%20%60cheip-screens%60%2C%20upright%20and%20sideways%2C%20are%20the%20same%20before%20and%20after%20but%20for%20the%20clock%2C%20so%20there%20are%20none%20here.%0A%0A-%20%5B%20%5D%20I%20license%20this%20under%20GPL-3.0-or-later%0A)
- [Buka PR bunyi lock](https://github.com/cheipstudio-cmyk/cheip-os/compare/main...Ydnerr:cheip-os:lock-sound-level?quick_pull=1&title=The%20lock%27s%20sound%20no%20longer%20moves%20the%20music%27s%20level&body=%23%23%20What%0A%0AWith%20music%20on%2C%20the%20sounds%20of%20the%20lock%20and%20of%20the%20charger%20play%20at%20most%20as%20loud%20as%20the%20music%2C%20and%20the%20hardware%20level%20stays%20where%20it%20is.%20Ringtones%20and%20alarms%20still%20get%20a%20level%20of%20their%20own.%0A%0A%23%23%20Why%0A%0AThe%20sounds%20of%20the%20lock%20play%20at%200.4.%20With%20the%20media%20volume%20below%20that%2C%20the%20shell%20lifts%20the%20hardware%20level%20for%20them%2C%20turns%20the%20player%20down%20to%20match%2C%20and%20puts%20both%20back%20three%20seconds%20later.%20The%20two%20steps%20never%20happen%20at%20the%20same%20moment%3A%20the%20level%20is%20set%20by%20%60amixer%60%2C%20a%20process%20of%20its%20own.%20On%20a%20slow%20phone%20that%20is%20a%20gap%20in%20the%20music%20and%20then%20a%20jump%2C%20each%20time%20the%20screen%20goes%20off%20or%20on%2C%20and%20once%20more%20three%20seconds%20later.%0A%0A%23%23%20How%20it%20was%20tested%0A%0ADevice%20and%20version%3A%20Redmi%204A%20%28xiaomi-rolex%29%2C%20Cheip%20OS%200.6.42%20with%20an%20earlier%20form%20of%20this%20change%2C%20which%20did%20it%20for%20every%20sound%20of%20the%20system%0A%0AWhat%20you%20saw%3A%20the%20music%20goes%20on%20without%20a%20gap%20when%20the%20screen%20goes%20off%20and%20on.%20It%20has%20been%20on%20this%20phone%20since%2019%20December.%0A%0AOn%20today%27s%20main%20it%20compiles%20for%20the%20phone%20%28%60--features%20device%60%29%20and%20the%20shell%27s%20tests%20pass.%20Nothing%20on%20the%20screen%20changes%2C%20so%20there%20are%20no%20screenshots.%0A%0A-%20%5B%20%5D%20I%20license%20this%20under%20GPL-3.0-or-later%0A)
- [Buka PR Skia](https://github.com/cheipstudio-cmyk/cheip-os/compare/main...Ydnerr:cheip-os:skia-aarch64?quick_pull=1&title=CI%3A%20the%20shell%20for%2064-bit%20phones%20has%20the%20Skia%20renderer%20too&body=%23%23%20What%0A%0AThe%20official%20shell%20for%2064-bit%20phones%20has%20the%20Skia%20renderer%20too%2C%20as%20the%20one%20for%2032-bit%20phones%20already%20does.%20A%20phone%20gets%20it%20when%20its%20%60shell.env%60%20asks%20for%20it%20%28%60SLINT_BACKEND%3Dlinuxkms-skia-opengl%60%29.%20For%20all%20others%20nothing%20changes.%0A%0A-%20%60release.yml%60%2C%20%60port-images.yml%60%20and%20%60shell-dev.yml%60%20build%20%60device-skia%60%20for%20aarch64%2C%20with%20cache%20keys%20of%20their%20own.%0A-%20%60scripts%2Fcross-env.sh%60%20makes%20that%20compile.%20%60skia-bindings%60%20takes%20%60aarch64-unknown-linux-musl%60%20for%20a%20build%20on%20Alpine%20itself%20and%20adds%20the%20C%2B%2B%20headers%20of%20the%20%60g%2B%2B%60%20it%20finds%2C%20which%20on%20the%20runner%20are%20Ubuntu%27s.%20A%20small%20%60g%2B%2B%60%20in%20front%20of%20it%20names%20a%20version%20that%20is%20not%20there%2C%20and%20clang%20uses%20the%20headers%20of%20the%20sysroot.%20armv7%20is%20not%20affected%3A%20its%20target%20ends%20in%20%60musleabihf%60.%0A%0A%23%23%20Why%0A%0AFive%2064-bit%20ports%20already%20ask%20for%20Skia%20in%20their%20%60shell.env%60%3A%20samsung-gtowifi%2C%20samsung-gtaxllte%2C%20xiaomi-lavender%2C%20xiaomi-nitrogen%20and%20xiaomi-rolex.%20The%20official%20shell%20does%20not%20have%20it%2C%20so%20they%20get%20FemtoVG.%0A%0AOn%20the%20Redmi%204A%20a%20frame%20of%20a%20scrolling%20page%20takes%2029%20ms%20with%20FemtoVG%20and%2016%20ms%20with%20Skia%3A%2030%20fps%20or%2060.%0A%0A%23%23%20How%20it%20was%20tested%0A%0ADevice%20and%20version%3A%20Redmi%204A%20%28xiaomi-rolex%29%2C%20Cheip%20OS%200.6.42%20with%20the%20shell%20built%20this%20way%2C%20in%20use%20since%2020%20December%0A%0AWhat%20you%20saw%3A%20the%20shell%20draws%20with%20Skia%2C%20and%20scrolling%20goes%20from%2030%20fps%20to%2060.%0A%0AThe%20steps%20of%20%60shell-aarch64%60%20in%20%60release.yml%60%2C%20run%20with%20this%20branch%3A%2021%20minutes%20the%20first%20time%20%2816%20without%20Skia%29%2C%20after%20that%20Skia%20comes%20from%20the%20cache.%20The%20binary%20has%20both%20renderers%20and%20grows%20from%2063%20to%2068%20MB.%0A%0A-%20%5B%20%5D%20I%20license%20this%20under%20GPL-3.0-or-later%0A)

Tidak dibuat PR: jaga 3 detik tombol power (mengganggu HP lain, tetap di build kita), batas atas speaker 0 dB (cuma 4 dB).

main Cheip bergerak 23 Des 22:04 WIB (703b5c7): rilis mereka gagal karena paket Alpine `wl-clipboard-x11` tidak bisa dipasang, jadi `xclip` diminta
langsung di packaging/postmarketos-ui-cheip. Image kita yang memakai source sebelum itu bisa gagal di hal yang sama. #370-#374 tetap menempel.
