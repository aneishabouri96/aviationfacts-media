"""Part 3 ground clean-up: the photo classifier reads dark mown grass east of 26R as pavement (grey blobs).
Inside the filmed area (runway-local box) set the mask to plain grass; part3.py draws the real taxiways
there as clean geometry. usage: python3 make_mask_p3.py <cdg2000_z17_mask.png> <out.png>"""
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
Image.MAX_IMAGE_PIXELS = None
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA"); a = np.asarray(im).copy()
ORG = (16032.0/2, 2485.0/2)                       # runway east end in mask pixels (mask = half of z17)
MPX = 1.194328566955879*math.cos(math.radians(48.996))*2   # metres per mask pixel
def px(xr, yr):                                   # runway-local (x along take-off dir, y south) -> mask px
    x = -0.9968*xr + 0.0802*yr; y = -0.0802*xr - 0.9968*yr   # world metres, +x east +y north
    return (ORG[0] + x/MPX, ORG[1] - y/MPX)
poly = [px(-150, -700), px(2560, -700), px(2560, 330), px(-150, 330)]
m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(poly, fill=255)
m = np.asarray(m.filter(ImageFilter.GaussianBlur(12))).astype(np.float32)/255.0
for c in range(3): a[..., c] = (a[..., c]*(1 - m)).astype(np.uint8)
Image.fromarray(a, "RGBA").save(dst, optimize=True); print("saved", dst)
