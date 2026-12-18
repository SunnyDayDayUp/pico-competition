"""Tile images into one sheet using only Blender and NumPy.

Usage: Blender -b -P contact_sheet.py -- <out.jpg|png> <columns> <cell px> <image> [image ...]
"""
import bpy, sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
out, cols, cell, files = argv[0], int(argv[1]), int(argv[2]), argv[3:]
rows = (len(files) + cols - 1) // cols
sheet = np.zeros((rows * cell, cols * cell, 4), dtype=np.float32)
sheet[..., 3] = 1
for i, path in enumerate(files):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    ys = (np.arange(cell) * h / cell).astype(int)
    xs = (np.arange(cell) * w / cell).astype(int)
    r, c = rows - 1 - i // cols, i % cols          # image rows run bottom-up
    sheet[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = px[ys][:, xs]
res = bpy.data.images.new("sheet", cols * cell, rows * cell)
res.pixels.foreach_set(sheet.reshape(-1))
res.filepath_raw = out
res.file_format = "JPEG" if out.lower().endswith((".jpg", ".jpeg")) else "PNG"
res.save()
print("SHEET", out)
