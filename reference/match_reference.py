#!/usr/bin/env python3
"""Analyse a reference image's look and plan how to match it on a target image.

Runs anywhere with Python 3 + numpy + Pillow (Claude runs it in its cloud workspace on copies
of the images; nothing here touches Photoshop, Lightroom or the originals).

    python3 match_reference.py REFERENCE [TARGET] --out DIR [--name "Warm dusk"] [--strength 0.8]

Writes to DIR:
    report.md        plain-language description of the reference look (and the plan, with a target)
    plan.json        every measurement and every planned layer with its numbers
    apply.jsx        (with TARGET) Photoshop script: builds the non-destructive layer group
    preset.xmp       (with TARGET) Camera Raw / Lightroom Classic preset with the same look
    preview.png      (with TARGET) target | simulated match | reference, side by side

The simulation follows Photoshop's own maths for Curves, Luminosity and Color blend modes, so the
preview is close to what apply.jsx produces; Hue/Saturation, vignette and grain are approximate.
See REFERENCE-MATCHING.md for the workflow and for how to read the numbers.
"""
import argparse
import json
import math
import os
import sys
import uuid

import numpy as np
from PIL import Image

ANALYSIS_LONG_SIDE = 1600          # both images are measured at this size so grain/blur compare fairly
CURVE_INPUTS = [0, 32, 64, 96, 128, 160, 192, 224, 255]
HUE_RANGES = {                     # Photoshop Hue/Saturation ranges (centre hue in degrees)
    "reds": 0, "yellows": 60, "greens": 120, "cyans": 180, "blues": 240, "magentas": 300,
}


# ---------------------------------------------------------------- image helpers
def load(path, long_side=ANALYSIS_LONG_SIDE):
    im = Image.open(path)
    im = im.convert("RGB")
    w, h = im.size
    s = long_side / max(w, h)
    if s < 1:
        im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    return np.asarray(im).astype(np.float64) / 255.0


def lum_ps(rgb):
    """Photoshop's blend-mode luminosity (0.3/0.59/0.11)."""
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11


def clip_color(c):
    l = lum_ps(c)[..., None]
    n = c.min(axis=-1, keepdims=True)
    x = c.max(axis=-1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        c = np.where(n < 0, l + (c - l) * l / np.maximum(l - n, 1e-9), c)
        c = np.where(x > 1, l + (c - l) * (1 - l) / np.maximum(x - l, 1e-9), c)
    return np.clip(c, 0, 1)


def set_lum(c, l):
    d = l - lum_ps(c)
    return clip_color(c + d[..., None])


def srgb_to_lab(rgb):
    a = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16
    A = 500 * (f[..., 0] - f[..., 1])
    B = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, A, B], axis=-1)


def box_blur(x, r):
    """Separable box blur of a 2-D array, radius r (edge-padded)."""
    k = 2 * r + 1
    p = np.pad(x, r, mode="edge")
    c = np.cumsum(np.cumsum(p, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return s / (k * k)


def hsv_hue_sat(rgb):
    mx = rgb.max(-1)
    mn = rgb.min(-1)
    d = mx - mn
    sat = np.where(mx > 0, d / np.maximum(mx, 1e-9), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4))
    h = np.nan_to_num(h) * 60.0
    return h, sat


# ---------------------------------------------------------------- measurements
def measure(rgb):
    L = srgb_to_lab(rgb)
    Ls, As, Bs = L[..., 0], L[..., 1], L[..., 2]
    y = lum_ps(rgb) * 255
    h, w = y.shape
    pct = {str(p): round(float(np.percentile(y, p)), 1) for p in (0.5, 1, 5, 25, 50, 75, 95, 99, 99.5)}

    zones = {}
    for name, lo, hi in (("shadows", 0, 30), ("midtones", 30, 70), ("highlights", 70, 101)):
        m = (Ls >= lo) & (Ls < hi)
        frac = float(m.mean())
        zones[name] = {
            "share": round(frac, 3),
            "a_green_magenta": round(float(As[m].mean()), 2) if frac > 0.01 else None,
            "b_blue_yellow": round(float(Bs[m].mean()), 2) if frac > 0.01 else None,
        }

    chroma = np.hypot(As, Bs)
    hue, sat = hsv_hue_sat(rgb)
    ranges = {}
    for name, centre in HUE_RANGES.items():
        dist = np.abs((hue - centre + 180) % 360 - 180)
        m = (dist < 30) & (sat > 0.12)
        frac = float(m.mean())
        ranges[name] = {
            "share": round(frac, 3),
            "mean_hue": round(float(centre + np.angle(np.exp(1j * np.radians(hue[m] - centre)).mean(), deg=True)) % 360, 1) if frac > 0.005 else None,
            "mean_saturation": round(float(sat[m].mean()), 3) if frac > 0.005 else None,
        }

    # vignette: mean luminance of the outer ring of corners vs the centre ellipse
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    centre = y[rr < 0.5].mean()
    corners = y[rr > 1.15].mean() if (rr > 1.15).any() else y[rr > 0.9].mean()
    vignette = float(corners / max(centre, 1e-6))

    # grain: residual after a small blur, in flat areas only (lowest 30 % of local detail)
    g = y / 255
    resid = g - box_blur(g, 1)
    detail = box_blur(np.abs(g - box_blur(g, 3)), 3)
    flat = detail < np.percentile(detail, 30)
    mid = (g > 0.15) & (g < 0.85)
    sel = flat & mid if (flat & mid).sum() > 500 else flat
    grain_sd = float(resid[sel].std() * 255)

    # sharpness: strength of fine detail at the strongest edges, relative to coarse contrast there
    fine = np.abs(g - box_blur(g, 1))
    coarse = np.abs(g - box_blur(g, 6)) + 1e-4
    edges = coarse > np.percentile(coarse, 95)
    sharpness = float((fine[edges] / coarse[edges]).mean())

    # local contrast ("clarity"): spread of mid-scale detail
    clarity = float((g - box_blur(g, 12)).std() * 255)

    return {
        "size_measured": [w, h],
        "luminance_percentiles": pct,
        "black_point": pct["0.5"], "white_point": pct["99.5"],
        "contrast_p5_p95": round(pct["95"] - pct["5"], 1),
        "lightness_mean": round(float(Ls.mean()), 1),
        "colour_by_zone": zones,
        "saturation_mean_chroma": round(float(chroma.mean()), 2),
        "hue_ranges": ranges,
        "vignette_corner_to_centre": round(vignette, 3),
        "grain_sd_levels": round(grain_sd, 2),
        "sharpness_index": round(sharpness, 3),
        "local_contrast": round(clarity, 2),
    }


def describe(m):
    """Plain-language description of a look from its measurements."""
    out = []
    bp, wp = m["black_point"], m["white_point"]
    c = m["contrast_p5_p95"]
    out.append(f"- **Contrast:** {'low / flat' if c < 120 else 'high, punchy' if c > 190 else 'moderate'} "
               f"(middle 90 % of tones spans {c:.0f} of 255 levels).")
    if bp > 18:
        out.append(f"- **Blacks are lifted** (darkest tones sit at {bp:.0f}, not 0): a faded / matte finish.")
    if wp < 235:
        out.append(f"- **Whites are held down** (brightest at {wp:.0f}): soft, filmic highlights.")
    out.append(f"- **Brightness:** {'dark, low-key' if m['lightness_mean'] < 38 else 'bright, high-key' if m['lightness_mean'] > 65 else 'mid-key'} "
               f"(average lightness {m['lightness_mean']:.0f}/100).")
    for zone, v in m["colour_by_zone"].items():
        if v["a_green_magenta"] is None:
            continue
        a, b = v["a_green_magenta"], v["b_blue_yellow"]
        bits = []
        if b > 4: bits.append("warm (yellow/orange)")
        if b < -4: bits.append("cool (blue)")
        if a > 4: bits.append("magenta/pink")
        if a < -4: bits.append("green/teal")
        if bits:
            out.append(f"- **{zone.capitalize()}** lean {' and '.join(bits)} (a {a:+.0f}, b {b:+.0f}).")
    s = m["saturation_mean_chroma"]
    out.append(f"- **Saturation:** {'muted' if s < 10 else 'rich' if s > 25 else 'natural'} (average chroma {s:.0f}).")
    v = m["vignette_corner_to_centre"]
    if v < 0.8:
        out.append(f"- **Vignette:** corners are about {100 * (1 - v):.0f} % darker than the centre "
                   "(partly the subject itself; check by eye).")
    if m["grain_sd_levels"] > 3:
        out.append(f"- **Grain/noise** is visible in flat areas (about {m['grain_sd_levels']:.1f} levels).")
    out.append(f"- **Detail:** {'soft / slightly blurred' if m['sharpness_index'] < 0.30 else 'crisp' if m['sharpness_index'] > 0.45 else 'normal'} "
               f"(sharpness index {m['sharpness_index']:.2f}); local contrast {m['local_contrast']:.1f}.")
    return "\n".join(out)


# ---------------------------------------------------------------- planning
def quantile_lut(src, ref, strength):
    """Curve mapping src levels to ref levels by matching their distributions (0..1 arrays)."""
    qs = np.linspace(0.005, 0.995, 199)
    s = np.quantile(src, qs) * 255
    r = np.quantile(ref, qs) * 255
    s = np.maximum.accumulate(s + np.arange(len(s)) * 1e-6)
    x = np.arange(256, dtype=np.float64)
    lut = np.interp(x, s, r)
    # outside the target's own range, run linearly to the reference's ends
    lo, hi = s[0], s[-1]
    r_min, r_max = np.quantile(ref, 0.0005) * 255, np.quantile(ref, 0.9995) * 255
    lut = np.where(x < lo, r_min + (r[0] - r_min) * x / max(lo, 1e-6), lut)
    lut = np.where(x > hi, r[-1] + (r_max - r[-1]) * (x - hi) / max(255 - hi, 1e-6), lut)
    lut = np.convolve(np.pad(lut, 8, mode="edge"), np.ones(17) / 17, mode="valid")  # smooth
    lut = np.maximum.accumulate(np.clip(lut, 0, 255))
    return x + strength * (lut - x)


def curve_points(lut):
    pts = [[i, int(round(lut[i]))] for i in CURVE_INPUTS]
    for k in range(1, len(pts)):                        # keep strictly increasing outputs
        pts[k][1] = max(pts[k][1], pts[k - 1][1])
    return pts


def apply_points(channel01, pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return np.interp(channel01 * 255, xs, ys) / 255


def is_identity(pts, tol=3):
    return all(abs(a - b) <= tol for a, b in pts)


def plan(ref, tgt, strength, name):
    layers = []
    cur = tgt.copy()

    # 1 vignette first (bottom of the group): the tone match below then sees the darker corners
    mr, mc = measure(ref), measure(cur)
    dv = mr["vignette_corner_to_centre"] - mc["vignette_corner_to_centre"]
    if dv < -0.08:
        amount = float(np.clip(-dv * strength, 0, 0.5))
        h, w = cur.shape[:2]
        mask = vignette_mask(w, h)
        cur = np.clip(cur * (1 - amount * mask[..., None]), 0, 1)
        layers.append({"kind": "vignette", "name": "Vignette - match reference", "blend": "normal",
                       "opacity": 100, "darken": round(amount, 3),
                       "midpoint_out": int(round(128 * (1 - amount))),
                       "why": "Darker corners as in the reference: a Curves layer pulled down, masked by a soft ellipse. "
                              "Check by eye: a dark subject in the reference's corners also reads as 'vignette'."})

    # 2 tone: composite curve, Luminosity mode
    lut = quantile_lut(lum_ps(cur), lum_ps(ref), strength)
    tone = curve_points(lut)
    if not is_identity(tone):
        blended = np.stack([apply_points(cur[..., i], tone) for i in range(3)], -1)
        cur = set_lum(cur, lum_ps(blended))
        layers.append({"kind": "curves", "name": "Tone - match reference contrast", "blend": "luminosity",
                       "opacity": 100, "composite": tone,
                       "why": "Matches the reference's black point, white point and contrast without changing colour."})

    # 3 colour: per-channel curves, Color mode
    chans = {}
    for i, ch in enumerate(("red", "green", "blue")):
        chans[ch] = curve_points(quantile_lut(cur[..., i], ref[..., i], strength))
    if not all(is_identity(p) for p in chans.values()):
        graded = np.stack([apply_points(cur[..., i], chans[c]) for i, c in enumerate(("red", "green", "blue"))], -1)
        cur = set_lum(graded, lum_ps(cur))
        layers.append({"kind": "curves", "name": "Colour - match reference grade", "blend": "color",
                       "opacity": 100, **chans,
                       "why": "Per-channel curves give the reference's colour in shadows, midtones and highlights; "
                              "Color mode keeps the tones from the layer below."})

    # 4 saturation per hue range (Hue/Saturation)
    mc = measure(cur)
    hs = {"master": [0, 0, 0]}
    for rng in HUE_RANGES:
        a, b = mr["hue_ranges"][rng], mc["hue_ranges"][rng]
        if a["mean_saturation"] is None or b["mean_saturation"] is None or min(a["share"], b["share"]) < 0.01:
            continue
        ds = int(np.clip(round((a["mean_saturation"] / b["mean_saturation"] - 1) * 100 * strength), -60, 60))
        dh = int(np.clip(round(((a["mean_hue"] - b["mean_hue"] + 180) % 360 - 180) * strength), -15, 15))
        if abs(ds) >= 6 or abs(dh) >= 4:
            hs[rng] = [dh if abs(dh) >= 4 else 0, ds if abs(ds) >= 6 else 0, 0]
    if len(hs) > 1:
        cur = simulate_huesat(cur, hs)
        layers.append({"kind": "huesat", "name": "Saturation - match reference by colour", "blend": "normal",
                       "opacity": 100, "ranges": hs,
                       "why": "Per-colour saturation (and small hue shifts) so e.g. greens or blues are as rich "
                              "or muted as in the reference. Values are [hue, saturation, lightness]."})

    # 5 grain
    mc = measure(cur)
    gr, gc = mr["grain_sd_levels"], mc["grain_sd_levels"]
    if gr > gc + 1.0:
        add = math.sqrt(max(gr ** 2 - gc ** 2, 0)) * strength
        rng = np.random.default_rng(1)
        n = rng.normal(0, add / 255, cur.shape[:2])
        cur = np.clip(cur + n[..., None], 0, 1)
        layers.append({"kind": "grain", "name": "Grain - match reference", "blend": "overlay",
                       "opacity": 100, "added_sd_levels": round(add, 2),
                       "add_noise_amount_start": round(add * 0.9, 1),
                       "why": "Film-like grain on a 50 % grey Overlay layer. The Add Noise amount is a starting value: "
                              "measure after applying and adjust (see lessons)."})

    # 6 softness / sharpness / clarity: advice only (needs a pixel copy or smart filter)
    mc = measure(cur)
    advice = []
    if mr["sharpness_index"] < mc["sharpness_index"] - 0.06:
        advice.append("The reference is softer: add a little blur or glow as a smart filter on a smart-object copy "
                      "(Gaussian Blur 0.5-1.5 px at 30-60 % opacity), or lower Texture/Clarity in Camera Raw.")
    elif mr["sharpness_index"] > mc["sharpness_index"] + 0.06:
        advice.append("The reference is crisper: Smart Sharpen (or Camera Raw Texture/Sharpening) as a smart filter.")
    if mr["local_contrast"] > mc["local_contrast"] * 1.2:
        advice.append("The reference has more local contrast: Camera Raw Clarity +10 to +25 as a smart filter.")
    elif mr["local_contrast"] < mc["local_contrast"] * 0.8:
        advice.append("The reference has less local contrast (dreamier): Camera Raw Clarity -10 to -25 / Dehaze -5.")

    return layers, cur, advice, mc


def simulate_huesat(rgb, hs):
    hue, sat = hsv_hue_sat(rgb)
    factor = np.ones(hue.shape)
    for rng, (dh, ds, dl) in hs.items():
        if rng == "master":
            factor *= 1 + ds / 100
            continue
        dist = np.abs((hue - HUE_RANGES[rng] + 180) % 360 - 180)
        wgt = np.clip((45 - dist) / 30, 0, 1)            # Photoshop's 30-degree core + 15-degree fall-off
        factor *= 1 + wgt * ds / 100
    l = lum_ps(rgb)[..., None]
    out = l + (rgb - l) * factor[..., None]
    return clip_color(out)


def vignette_mask(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    return np.clip((rr - 0.55) / 0.75, 0, 1) ** 1.5


# ---------------------------------------------------------------- outputs
def write_jsx(path, layers, group_name):
    lib = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "match-layers.jsx"), encoding="utf-8").read()
    calls = json.dumps({"group": group_name, "layers": layers}, indent=1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(lib)
        f.write("\n// ---- generated plan\nbuildMatchGroup(" + calls + ");\n")


def write_xmp(path, ref, tgt, strength, layers, name):
    """Camera Raw / Lightroom preset. Lightroom has no blend modes, so the curves are direct per-channel
    matches (tone and colour together)."""
    chans = {}
    for i, ch in enumerate(("Red", "Green", "Blue")):
        chans[ch] = curve_points(quantile_lut(tgt[..., i], ref[..., i], strength))
    hs = next((l["ranges"] for l in layers if l["kind"] == "huesat"), {})
    vig = next((l for l in layers if l["kind"] == "vignette"), None)
    gr = next((l for l in layers if l["kind"] == "grain"), None)
    lr_names = {"reds": "Red", "yellows": "Yellow", "greens": "Green", "cyans": "Aqua",
                "blues": "Blue", "magentas": "Magenta"}
    attrs = {
        "PresetType": "Normal", "UUID": uuid.uuid4().hex.upper(), "SupportsAmount": "True",
        "SupportsColor": "True", "SupportsMonochrome": "False", "SupportsHighDynamicRange": "True",
        "SupportsNormalDynamicRange": "True", "SupportsSceneReferred": "True", "SupportsOutputReferred": "True",
        "Version": "15.0", "ProcessVersion": "11.0", "HasSettings": "True",
        "ToneCurveName2012": "Custom",
    }
    for rng, lr in lr_names.items():
        if rng in hs:
            attrs[f"HueAdjustment{lr}"] = str(hs[rng][0])
            attrs[f"SaturationAdjustment{lr}"] = str(hs[rng][1])
    if vig:
        attrs.update({"PostCropVignetteStyle": "1", "PostCropVignetteAmount": str(-int(round(vig["darken"] * 150))),
                      "PostCropVignetteMidpoint": "50", "PostCropVignetteFeather": "70",
                      "PostCropVignetteRoundness": "0"})
    if gr:
        attrs.update({"GrainAmount": str(int(np.clip(round(gr["added_sd_levels"] * 6), 5, 80))),
                      "GrainSize": "25", "GrainFrequency": "50"})
    a = "\n".join(f'   crs:{k}="{v}"' for k, v in attrs.items())

    def seq(tag, pts):
        lis = "".join(f"\n     <rdf:li>{x}, {y}</rdf:li>" for x, y in pts)
        return f"   <crs:{tag}>\n    <rdf:Seq>{lis}\n    </rdf:Seq>\n   </crs:{tag}>"

    ident = [[0, 0], [255, 255]]
    xml = f"""<x:xmpmeta xmlns:x="adobe:ns:meta/" x:xmptk="PSMCP reference match">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:crs="http://ns.adobe.com/camera-raw-settings/1.0/"
{a}>
   <crs:Name>
    <rdf:Alt>
     <rdf:li xml:lang="x-default">{name}</rdf:li>
    </rdf:Alt>
   </crs:Name>
   <crs:Group>
    <rdf:Alt>
     <rdf:li xml:lang="x-default">PSMCP reference matches</rdf:li>
    </rdf:Alt>
   </crs:Group>
{seq("ToneCurvePV2012", ident)}
{seq("ToneCurvePV2012Red", chans["Red"])}
{seq("ToneCurvePV2012Green", chans["Green"])}
{seq("ToneCurvePV2012Blue", chans["Blue"])}
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)


def side_by_side(images, path, height=600):
    tiles = []
    for im in images:
        p = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))
        p = p.resize((max(1, round(p.width * height / p.height)), height), Image.LANCZOS)
        tiles.append(p)
    gap = 12
    out = Image.new("RGB", (sum(t.width for t in tiles) + gap * (len(tiles) - 1), height), (255, 255, 255))
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width + gap
    out.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference")
    ap.add_argument("target", nargs="?")
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="Reference match")
    ap.add_argument("--strength", type=float, default=1.0,
                    help="0-1: how far to go towards the reference (layer opacity does the same later)")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)

    ref = load(a.reference)
    mref = measure(ref)
    result = {"name": a.name, "reference": os.path.basename(a.reference), "reference_look": mref}
    lines = [f"# {a.name}: reference analysis", "", f"Reference: `{os.path.basename(a.reference)}`", "",
             "## The reference look", "", describe(mref), ""]

    if a.target:
        tgt = load(a.target)
        mt = measure(tgt)
        layers, sim, advice, msim = plan(ref, tgt, a.strength, a.name)
        result.update({"target": os.path.basename(a.target), "target_look": mt, "strength": a.strength,
                       "layers": layers, "advice": advice, "simulated_result": msim})
        lines += ["## The target now", "", describe(mt), "", "## Plan (bottom to top inside the new group)", ""]
        for i, l in enumerate(layers, 1):
            lines.append(f"{i}. **{l['name']}** ({l['blend']}): {l['why']}")
        if not layers:
            lines.append("The target already matches closely; nothing to add.")
        if advice:
            lines += ["", "## By hand or as a smart filter", ""] + [f"- {x}" for x in advice]
        lines += ["", "## How close the simulation gets", "",
                  "| | Reference | Target | Simulated |", "|---|---|---|---|"]
        for key, label in (("black_point", "Black point"), ("white_point", "White point"),
                           ("contrast_p5_p95", "Contrast (p5-p95)"), ("lightness_mean", "Mean lightness"),
                           ("saturation_mean_chroma", "Mean chroma"), ("vignette_corner_to_centre", "Corner/centre"),
                           ("grain_sd_levels", "Grain (sd)"), ("sharpness_index", "Sharpness")):
            lines.append(f"| {label} | {mref[key]} | {mt[key]} | {msim[key]} |")
        group = f"{a.name} - match"
        write_jsx(os.path.join(a.out, "apply.jsx"), layers, group)
        write_xmp(os.path.join(a.out, "preset.xmp"), ref, tgt, a.strength, layers, a.name)
        side_by_side([tgt, sim, ref], os.path.join(a.out, "preview.png"))

    with open(os.path.join(a.out, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1)
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
