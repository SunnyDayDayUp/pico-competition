set -e
node motion/dress-test.mjs "$1"
for i in 0 1 2 3 4;do ../../../归家-材质样板/tools/Blender.app/Contents/MacOS/Blender -b -t 2 --python-exit-code 1 -P motion/verify-dress.py -- $i >/tmp/dcheck$i 2>&1 & done
wait
grep '^dress' /tmp/dcheck[0-4]
