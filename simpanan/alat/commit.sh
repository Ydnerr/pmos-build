#!/bin/sh
# commit.sh PESAN_FILE : commit yang ditandatangani di repo sekarang
GNUPGHOME=/root/.gnupg-ydnerr git -c user.name=Ydnerr -c user.email=161765315+Ydnerr@users.noreply.github.com -c gpg.format=openpgp -c gpg.program=/root/gpg-ydnerr -c commit.gpgsign=true -c user.signingkey=DAAEFD673DEBEAC8 commit -q --trailer "Co-authored-by: Claude <noreply@anthropic.com>" -F "$1" && git log -1 --format='%h %G? %s'
