"""Surface class mask from an IGN 2000 orthophoto: R = pavement, G = bright concrete, B = bare soil.
Green-excess threshold (bimodal valley ~0.03), cleaned with morphology, lightly blurred for crisp-but-smooth edges."""
import sys, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, dst = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)/255.0
r, g, b = a[..., 0], a[..., 1], a[..., 2]
ge = cv2.GaussianBlur(g - (r + b)/2, (0, 0), 1.6)
val = cv2.GaussianBlur(a.max(2), (0, 0), 1.2)
re = cv2.GaussianBlur(r - g, (0, 0), 1.6)
warm = cv2.GaussianBlur(r - b, (0, 0), 1.6)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
k7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
def clean(m): return cv2.medianBlur(cv2.morphologyEx(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, k7), cv2.MORPH_CLOSE, k7), 5)
grass = clean((ge > 0.045) & (warm > 0.022))
soil = clean((~grass.astype(bool)) & (((warm > 0.08) & (ge < 0.045)) | (re > 0.06)))
paved = clean((~grass.astype(bool)) & (~soil.astype(bool)) & (val > 0.30))
conc = clean(paved.astype(bool) & (val > 0.66))
# airport weight (procedural ground only on the airfield): feathered box, pixel bounds passed as argv[3:7]
A = np.zeros(paved.shape, np.float32)
if len(sys.argv) > 6:
    x0, x1, y0, y1 = map(int, sys.argv[3:7]); A[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 1.0
    A = cv2.GaussianBlur(A, (0, 0), 120)
out = np.dstack([paved, conc, soil, A]).astype(np.float32)
out[..., :3] = cv2.GaussianBlur(out[..., :3], (0, 0), 0.8)
im = Image.fromarray((out*255).astype(np.uint8), "RGBA")
if len(sys.argv) > 7: im = im.resize((im.width//int(sys.argv[7]), im.height//int(sys.argv[7])), Image.LANCZOS)
im.save(dst, optimize=True)
print("mask", dst, "paved %.1f%%" % (paved.mean()*100), "concrete %.1f%%" % (conc.mean()*100), "soil %.1f%%" % (soil.mean()*100))
