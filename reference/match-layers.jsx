// match-layers.jsx - builds a "match the reference" option as non-destructive layers in Photoshop.
//
// Used by match_reference.py, which appends one call:  buildMatchGroup({group: "...", layers: [...]});
// Run the result through COM:  $ps.DoJavaScript([IO.File]::ReadAllText('...\apply.jsx'))
//
// What it does (Mihai's standing rules):
//  - adds ONE new layer group at the top of the stack, named after the option (plan name + date);
//  - every change is its own named adjustment layer inside it (Curves, Hue/Saturation, vignette Curves
//    with a soft elliptical mask, grain on a 50 % grey Overlay layer);
//  - touches no existing layer and saves nothing; the whole build is one History step (one Ctrl+Z);
//  - refuses if a group with the same name exists, unless plan.replace is true (redo = replace).
// Turn the group off to compare before/after; lower a layer's opacity to go part of the way.
//
// Plain ExtendScript (ES3): no forEach, no JSON object.

function cTID(s) { return charIDToTypeID(s); }
function sTID(s) { return stringIDToTypeID(s); }

var PSMCP_BLEND = { normal: BlendMode.NORMAL, luminosity: BlendMode.LUMINOSITY, color: BlendMode.COLORBLEND,
                    overlay: BlendMode.OVERLAY, softlight: BlendMode.SOFTLIGHT, multiply: BlendMode.MULTIPLY,
                    screen: BlendMode.SCREEN };

// Hue/Saturation ranges: index and the default range bounds Photoshop records (BgnR, BgnS, EndS, EndR).
var PSMCP_HS_RANGES = {
    reds: [1, 315, 345, 15, 45], yellows: [2, 15, 45, 75, 105], greens: [3, 75, 105, 135, 165],
    cyans: [4, 135, 165, 195, 225], blues: [5, 195, 225, 255, 285], magentas: [6, 255, 285, 315, 345]
};

function psmcpMakeAdjustment(typeId, name) {
    // An empty adjustment layer above the active layer (takes the current selection as its mask).
    var d = new ActionDescriptor();
    var r = new ActionReference(); r.putClass(cTID('AdjL'));
    d.putReference(cTID('null'), r);
    var l = new ActionDescriptor();
    l.putString(cTID('Nm  '), name);
    var t = new ActionDescriptor();
    if (typeId == cTID('Crvs') || typeId == cTID('HStr'))
        t.putEnumerated(sTID('presetKind'), sTID('presetKindType'), sTID('presetKindDefault'));
    l.putObject(cTID('Type'), typeId, t);
    d.putObject(cTID('Usng'), cTID('AdjL'), l);
    executeAction(cTID('Mk  '), d, DialogModes.NO);
    return app.activeDocument.activeLayer;
}

function psmcpSetAdjustment(typeId, settings) {
    // Write settings into the selected adjustment layer.
    var d = new ActionDescriptor();
    var r = new ActionReference(); r.putEnumerated(cTID('AdjL'), cTID('Ordn'), cTID('Trgt'));
    d.putReference(cTID('null'), r);
    d.putObject(cTID('T   '), typeId, settings);
    executeAction(cTID('setd'), d, DialogModes.NO);
}

function psmcpCurvesSettings(spec) {
    // spec: {composite:[[in,out],...], red:..., green:..., blue:...} (any subset), levels 0-255
    var s = new ActionDescriptor();
    s.putEnumerated(sTID('presetKind'), sTID('presetKindType'), sTID('presetKindCustom'));
    var list = new ActionList();
    var chans = [['composite', 'Cmps'], ['red', 'Rd  '], ['green', 'Grn '], ['blue', 'Bl  ']];
    for (var i = 0; i < chans.length; i++) {
        var pts = spec[chans[i][0]];
        if (!pts) continue;
        var c = new ActionDescriptor();
        var cr = new ActionReference(); cr.putEnumerated(cTID('Chnl'), cTID('Chnl'), cTID(chans[i][1]));
        c.putReference(cTID('Chnl'), cr);
        var pl = new ActionList();
        for (var k = 0; k < pts.length; k++) {
            var p = new ActionDescriptor();
            p.putDouble(cTID('Hrzn'), pts[k][0]);
            p.putDouble(cTID('Vrtc'), pts[k][1]);
            pl.putObject(cTID('Pnt '), p);
        }
        c.putList(cTID('Crv '), pl);
        list.putObject(cTID('CrvA'), c);
    }
    s.putList(cTID('Adjs'), list);
    return s;
}

function psmcpHueSatSettings(ranges) {
    // ranges: {master:[h,s,l], reds:[h,s,l], ...}
    var s = new ActionDescriptor();
    s.putEnumerated(sTID('presetKind'), sTID('presetKindType'), sTID('presetKindCustom'));
    s.putBoolean(cTID('Clrz'), false);
    var list = new ActionList();
    var m = ranges.master || [0, 0, 0];
    var md = new ActionDescriptor();
    md.putInteger(cTID('H   '), m[0]); md.putInteger(cTID('Strt'), m[1]); md.putInteger(cTID('Lght'), m[2]);
    list.putObject(cTID('Hst2'), md);
    for (var key in PSMCP_HS_RANGES) {
        if (!ranges[key]) continue;
        var b = PSMCP_HS_RANGES[key], v = ranges[key];
        var rd = new ActionDescriptor();
        rd.putInteger(cTID('LclR'), b[0]);
        rd.putInteger(cTID('BgnR'), b[1]); rd.putInteger(cTID('BgnS'), b[2]);
        rd.putInteger(cTID('EndS'), b[3]); rd.putInteger(cTID('EndR'), b[4]);
        rd.putInteger(cTID('H   '), v[0]); rd.putInteger(cTID('Strt'), v[1]); rd.putInteger(cTID('Lght'), v[2]);
        list.putObject(cTID('Hst2'), rd);
    }
    s.putList(cTID('Adjs'), list);
    return s;
}

function psmcpSelectSoftEllipse(doc, insetFrac, featherFrac) {
    // Selects everything OUTSIDE a soft ellipse (for a vignette mask).
    var w = doc.width.as('px'), h = doc.height.as('px');
    var d = new ActionDescriptor();
    var r = new ActionReference(); r.putProperty(cTID('Chnl'), cTID('fsel'));
    d.putReference(cTID('null'), r);
    var e = new ActionDescriptor();
    e.putUnitDouble(cTID('Top '), cTID('#Pxl'), h * insetFrac);
    e.putUnitDouble(cTID('Left'), cTID('#Pxl'), w * insetFrac);
    e.putUnitDouble(cTID('Btom'), cTID('#Pxl'), h * (1 - insetFrac));
    e.putUnitDouble(cTID('Rght'), cTID('#Pxl'), w * (1 - insetFrac));
    d.putObject(cTID('T   '), cTID('Elps'), e);
    d.putBoolean(cTID('AntA'), true);
    executeAction(cTID('setd'), d, DialogModes.NO);
    doc.selection.invert();
    doc.selection.feather(Math.min(1000, Math.round(Math.min(w, h) * featherFrac)));
}

function psmcpFinish(layer, spec, group) {
    if (spec.blend && PSMCP_BLEND[spec.blend]) layer.blendMode = PSMCP_BLEND[spec.blend];
    if (spec.opacity != undefined) layer.opacity = spec.opacity;
    layer.move(group, ElementPlacement.PLACEATBEGINNING);   // newest on top inside the group
    return layer.name;
}

function psmcpBuild(plan) {
    var doc = app.activeDocument;
    var today = new Date();
    var stamp = ('0' + today.getDate()).slice(-2) + '.' + ('0' + (today.getMonth() + 1)).slice(-2);
    var groupName = plan.group + ' ' + stamp;
    for (var i = 0; i < doc.layerSets.length; i++) {
        if (doc.layerSets[i].name == groupName) {
            if (!plan.replace) return 'STOPPED: a group named "' + groupName + '" already exists (set replace:true to redo it).';
            doc.layerSets[i].remove();
            break;
        }
    }
    doc.activeLayer = doc.layers[0];
    var group = doc.layerSets.add();
    group.name = groupName;
    group.move(doc.layers[0], ElementPlacement.PLACEBEFORE);
    var made = [];
    for (var n = 0; n < plan.layers.length; n++) {
        var s = plan.layers[n];
        doc.activeLayer = group;
        doc.selection.deselect();
        var lyr;
        if (s.kind == 'curves') {
            lyr = psmcpMakeAdjustment(cTID('Crvs'), s.name);
            psmcpSetAdjustment(cTID('Crvs'), psmcpCurvesSettings(s));
        } else if (s.kind == 'huesat') {
            lyr = psmcpMakeAdjustment(cTID('HStr'), s.name);
            psmcpSetAdjustment(cTID('HStr'), psmcpHueSatSettings(s.ranges));
        } else if (s.kind == 'vignette') {
            psmcpSelectSoftEllipse(doc, 0.08, 0.22);
            lyr = psmcpMakeAdjustment(cTID('Crvs'), s.name);       // mask comes from the selection
            doc.selection.deselect();
            psmcpSetAdjustment(cTID('Crvs'), psmcpCurvesSettings({ composite: [[0, 0], [128, s.midpoint_out], [255, Math.round(255 * (1 - s.darken * 0.6))]] }));
        } else if (s.kind == 'grain') {
            lyr = doc.artLayers.add();
            lyr.name = s.name;
            var grey = new SolidColor(); grey.rgb.red = 128; grey.rgb.green = 128; grey.rgb.blue = 128;
            doc.selection.selectAll(); doc.selection.fill(grey); doc.selection.deselect();
            lyr.applyAddNoise(s.add_noise_amount_start, NoiseDistribution.GAUSSIAN, true);
        } else {
            made.push('skipped unknown kind ' + s.kind);
            continue;
        }
        made.push(psmcpFinish(lyr, s, group));
    }
    doc.activeLayer = group;
    return 'Group "' + groupName + '": ' + made.join(' | ');
}

var PSMCP_PLAN = null, PSMCP_RESULT = '';
function psmcpRun() { PSMCP_RESULT = psmcpBuild(PSMCP_PLAN); }

function buildMatchGroup(plan) {
    app.displayDialogs = DialogModes.NO;
    app.preferences.rulerUnits = Units.PIXELS;
    PSMCP_PLAN = plan;
    app.activeDocument.suspendHistory('PSMCP: ' + plan.group, 'psmcpRun()');   // one undo step
    return PSMCP_RESULT;
}
