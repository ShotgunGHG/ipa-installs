#!/usr/bin/env python3
# Convert an Apple CgBI PNG to a standard PNG (needs Pillow). Usage: cgbi_to_png.py in.png out.png
import struct, zlib, sys
from PIL import Image
d = open(sys.argv[1], "rb").read()
pos = 8; idat = b""; w = h = None; ct = None
while pos < len(d):
    ln, typ = struct.unpack(">I4s", d[pos:pos+8]); data = d[pos+8:pos+8+ln]; pos += 12 + ln
    if typ == b"IHDR": w, h, bd, ct = struct.unpack(">IIBB", data[:10])
    if typ == b"IDAT": idat += data
raw = zlib.decompressobj(-15).decompress(idat)
bpp = 4; stride = w * bpp
out = bytearray(); prev = bytearray(stride); p = 0
for y in range(h):
    f = raw[p]; line = bytearray(raw[p+1:p+1+stride]); p += 1 + stride
    for i in range(stride):
        a = line[i-bpp] if i >= bpp else 0; b = prev[i]; c = prev[i-bpp] if i >= bpp else 0
        if f == 1: line[i] = (line[i] + a) & 255
        elif f == 2: line[i] = (line[i] + b) & 255
        elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
        elif f == 4:
            pp = a + b - c; pa, pb, pc = abs(pp-a), abs(pp-b), abs(pp-c)
            pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
            line[i] = (line[i] + pr) & 255
    out += line; prev = line
for i in range(0, len(out), 4):
    out[i], out[i+2] = out[i+2], out[i]
    al = out[i+3]
    if 0 < al < 255:
        for k in range(3): out[i+k] = min(255, out[i+k] * 255 // al)
Image.frombytes("RGBA", (w, h), bytes(out)).save(sys.argv[2], optimize=True)
