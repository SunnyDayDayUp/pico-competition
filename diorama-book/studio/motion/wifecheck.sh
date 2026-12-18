set -e
node motion/wifecheck.mjs family
../../../归家-材质样板/tools/Blender.app/Contents/MacOS/Blender -b -t 3 --python-exit-code 1 -P motion/wifecheck.py
