// audit.jsx - numbers for a photo audit (PHOTO-AUDIT.md). Step body for psmcp-mac.sh.
// Measures the visible composite of the active document on a small sRGB copy; changes nothing.
var d = app.activeDocument, x = d.duplicate('psmcp_audit', false), out = { name: d.name };
function stats(h) {
    var n = 0, t = 0, i, c = 0, p2 = -1, p50 = -1, p98 = -1;
    for (i = 0; i < 256; i++) { n += h[i]; t += i * h[i]; }
    for (i = 0; i < 256; i++) { c += h[i];
        if (p2 < 0 && c >= n * 0.02) p2 = i; if (p50 < 0 && c >= n * 0.5) p50 = i; if (p98 < 0 && c >= n * 0.98) p98 = i; }
    return { mean: Math.round(t / n), p2: p2, median: p50, p98: p98,
             black: Math.round((h[0] + h[1] + h[2]) / n * 1000) / 10, white: Math.round((h[253] + h[254] + h[255]) / n * 1000) / 10 };
}
try {
    x.flatten();
    try { x.convertProfile('sRGB IEC61966-2.1', Intent.RELATIVECOLORIMETRIC, true, false); } catch (e) {}
    x.resizeImage(UnitValue(600, 'px'), null, null, ResampleMethod.BICUBIC);
    x.bitsPerChannel = BitsPerChannelType.EIGHT;
    out.luma = stats(x.histogram);
    out.r = stats(x.channels[0].histogram).mean; out.g = stats(x.channels[1].histogram).mean; out.b = stats(x.channels[2].histogram).mean;
    x.changeMode(ChangeMode.LAB);
    var a = x.channels[1].histogram, b = x.channels[2].histogram, n = 0, sa = 0, sb = 0, ma = 0, mb = 0, i;
    for (i = 0; i < 256; i++) { n += a[i]; sa += Math.abs(i - 128) * a[i]; sb += Math.abs(i - 128) * b[i]; ma += (i - 128) * a[i]; mb += (i - 128) * b[i]; }
    out.colourfulness = Math.round((sa + sb) / n * 10) / 10;          // mean |a|+|b|; ~8 muted, ~20 punchy, 30+ neon
    out.cast = { a: Math.round(ma / n * 10) / 10, b: Math.round(mb / n * 10) / 10 }; // + a = magenta/red, + b = yellow/warm
    out.contrast = out.luma.p98 - out.luma.p2;
} finally { x.close(SaveOptions.DONOTSAVECHANGES); }
return out;
