#!/bin/sh
# The animated background and the glass draw the whole screen several times for
# each frame: too much for an Adreno 308. Set to 0 to have them back
[ "${YTM_NO_SHADER-1}" = 0 ] && unset YTM_NO_SHADER || export YTM_NO_SHADER=1
[ "${YTM_NO_GLASS-1}" = 0 ] && unset YTM_NO_GLASS || export YTM_NO_GLASS=1
# The sign-in page draws into plain memory: it is open for a minute, and this
# asks least of the GPU and of the compositor
export WEBKIT_DISABLE_DMABUF_RENDERER="${WEBKIT_DISABLE_DMABUF_RENDERER-1}"
exec /usr/lib/ytm-rs/ytm-rs "$@"
