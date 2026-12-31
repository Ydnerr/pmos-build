#!/bin/sh
# Baru ngintip: setelan kernel HP yang dipakai tes GPS, dan memshare-nya modul atau bukan
set -eu
apk add -q bash grep coreutils gzip xz zstd kmod findutils binutils curl
mkdir -p /tmp/k /w/hasil
tar -xzf /w/kernel.apk -C /tmp/k 2> /dev/null || apk extract --allow-untrusted --destination /tmp/k /w/kernel.apk
curl -fsSL https://raw.githubusercontent.com/msm89x7-mainline/linux/v7.1.3-r1/scripts/extract-ikconfig -o /tmp/ik
bash /tmp/ik "$(find /tmp/k -name 'vmlinuz*' -type f | head -n 1)" > /w/hasil/config.txt
grep -E 'DEVMEM|CONFIG_DEBUG_FS|GPIO_CDEV|GPIO_SYSFS|MEMSHARE|DYNAMIC_DEBUG|MODVERSIONS|MODULE_SIG|REGULATOR_USERSPACE|REGULATOR_VIRTUAL|LOG_BUF|CONFIG_KPROBES|MODULE_FORCE|KEXEC=|QCOM_SCM|QCOM_TZMEM|CONFIG_CFI|SPMI|RPMSG|QRTR|LOCKDOWN|CMA|QCOM_Q6V5' /w/hasil/config.txt
find /tmp/k -name '*memshare*' -o -name 'rpmsg_c*' -o -name 'virtual.ko*' -o -name 'userspace-consumer*'
