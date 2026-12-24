#!/bin/sh
# An Adreno 3xx draws out of order otherwise: the screen flickers black at a touch
export FD_MESA_DEBUG="${FD_MESA_DEBUG-inorder}"
exec /usr/lib/streamtube/streamtube "$@"
