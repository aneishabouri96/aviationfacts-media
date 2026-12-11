"""Colour-grade LUTs for the AF4590 3D shots (.cube, 33^3, input = display-referred sRGB/BT.709 frames).
Apply with ffmpeg:  -vf "lut3d=grade_A_doku.cube,vignette=PI/5,noise=alls=5:allf=t"
Usage: python make_luts.py out_dir"""
import sys, os
import numpy as np

N = 33
def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)

def lum(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722

def s_curve(x, k):
    # filmic S around 0.5, k = strength
    return np.clip(x + k * (x - 0.5) * (1 - np.abs(2 * x - 1)) * 1.0, 0, 1)

def sat(c, s, mask=None):
    L = lum(c)[..., None]; out = L + (c - L) * s
    return out if mask is None else c + (out - c) * mask[..., None]

def look_A(c):
    """Doku-cinematic: deeper contrast, teal-blue shadows, warm highlights, calmer sky/greens, fire kept hot."""
    L = lum(c)
    c = s_curve(c, 0.32)
    sh = (1 - smooth(L, 0.05, 0.5))[..., None]; hi = smooth(L, 0.45, 1.0)[..., None]
    c = c + sh * np.array([-0.035, 0.0, 0.03]) + hi * np.array([0.04, 0.015, -0.035])
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    warm = smooth(r - b, 0.15, 0.5)                   # fire / orange
    cool = smooth(b - r, 0.02, 0.25)                  # sky
    green = smooth(g - np.maximum(r, b), 0.02, 0.15)  # fields / trees
    c = sat(c, 1.18, warm); c = sat(c, 0.85, cool); c = sat(c, 0.8, green)
    c = c * 0.98 + 0.012                              # tiny black lift, soft roll-off
    return np.clip(c, 0, 1)

def look_B(c):
    """Late-90s film stock: warmer, stronger contrast, slightly green-olive mids, muted blues, rich reds."""
    L = lum(c)
    c = s_curve(c, 0.42)
    mid = (smooth(L, 0.15, 0.45) * (1 - smooth(L, 0.55, 0.85)))[..., None]
    hi = smooth(L, 0.5, 1.0)[..., None]; sh = (1 - smooth(L, 0.05, 0.4))[..., None]
    c = c + mid * np.array([0.01, 0.02, -0.02]) + hi * np.array([0.05, 0.03, -0.04]) + sh * np.array([0.0, 0.01, 0.02])
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    warm = smooth(r - b, 0.15, 0.5); cool = smooth(b - r, 0.02, 0.25)
    c = sat(c, 1.25, warm); c = sat(c, 0.7, cool); c = sat(c, 0.9)
    c = c * 0.96 + 0.025
    return np.clip(c, 0, 1)

def write_cube(path, fn, title):
    g = np.linspace(0, 1, N)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")        # .cube: red varies fastest
    rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
    out = fn(rgb.reshape(-1, 1, 3)).reshape(-1, 3)
    with open(path, "w") as f:
        f.write(f'TITLE "{title}"\nLUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        for v in out: f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")

def look_A2(c):
    """A + more cinematic contrast: deeper blacks, stronger S-curve, a touch more teal/orange split."""
    c = look_A(c)
    L = lum(c)
    c = s_curve(c, 0.28)
    sh = (1 - smooth(L, 0.05, 0.45))[..., None]
    c = c - sh * 0.025 + sh * np.array([-0.01, 0.0, 0.012])
    return np.clip(c, 0, 1)

if __name__ == "__main__":
    od = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    os.makedirs(od, exist_ok=True)
    write_cube(os.path.join(od, "grade_A_doku.cube"), look_A, "AF4590 A Doku")
    write_cube(os.path.join(od, "grade_B_film2000.cube"), look_B, "AF4590 B Film 2000")
    write_cube(os.path.join(od, "grade_A2_doku_kontrast.cube"), look_A2, "AF4590 A2 Doku Kontrast")
    print("written", od)
