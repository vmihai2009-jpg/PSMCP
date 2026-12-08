// psmcp.jsx - PSMCP helper library for Photoshop (ExtendScript, ES3).
//
// Loaded at the start of every DoJavaScript call by PSMCP.psm1 ($.evalFile costs a few ms), so every
// session uses the same tested steps instead of retyping them. Every public function returns a JSON
// string. Nothing here saves, exports over or closes a user file; exportView writes only to the
// path it is given, from a throwaway duplicate.
//
// Layer paths are "Group/Sub group/Layer" strings or arrays of names (use an array when a name
// contains "/").

$.global.PSMCP = (function () {
    var P = { version: '1.0.0' };

    function s2t(s) { return stringIDToTypeID(s); }
    function t2s(t) { return typeIDToStringID(t); }
    function px(v) { return (typeof v === 'number') ? v : v.as('px'); }

    // ---------- JSON (ExtendScript has no JSON object) ----------
    function q(s) {
        return '"' + String(s).replace(/[\\"]/g, '\\$&').replace(/\n/g, '\\n').replace(/\r/g, '\\r')
            .replace(/\t/g, '\\t').replace(/[\x00-\x1f]/g, function (c) {
                return '\\u' + ('000' + c.charCodeAt(0).toString(16)).slice(-4);
            }) + '"';
    }
    P.json = function (v) {
        if (v === null || v === undefined) return 'null';
        var t = typeof v;
        if (t === 'number') return isFinite(v) ? String(v) : 'null';
        if (t === 'boolean') return v ? 'true' : 'false';
        if (t === 'string') return q(v);
        if (v instanceof Array) {
            var a = [];
            for (var i = 0; i < v.length; i++) a.push(P.json(v[i]));
            return '[' + a.join(',') + ']';
        }
        var o = [];
        for (var k in v) if (v.hasOwnProperty(k) && typeof v[k] !== 'function') o.push(q(k) + ':' + P.json(v[k]));
        return '{' + o.join(',') + '}';
    };

    // ---------- setup and error envelope ----------
    P.init = function () {
        app.displayDialogs = DialogModes.NO;
        app.preferences.rulerUnits = Units.PIXELS;
        app.preferences.typeUnits = TypeUnits.POINTS;
    };

    // Runs fn and returns {"ok":true,"result":...} or {"ok":false,"error":...,"line":...} as JSON.
    P.call = function (fn) {
        try {
            return P.json({ ok: true, result: fn() });
        } catch (e) {
            return P.json({ ok: false, error: String(e), line: e.line });
        }
    };

    // One history step (one Undo) for a whole named change; also faster than many history states.
    P.step = function (label, fn) {
        P.__fn = fn; P.__res = null; P.__err = null;
        app.activeDocument.suspendHistory(label,
            'try { PSMCP.__res = PSMCP.__fn(); } catch (e) { PSMCP.__err = e; }');
        if (P.__err) throw P.__err;
        return P.__res;
    };

    // ---------- finding layers ----------
    function parts(path) { return (path instanceof Array) ? path : String(path).split('/'); }

    P.layer = function (path, doc) {
        var c = doc || app.activeDocument, names = parts(path);
        for (var i = 0; i < names.length; i++) c = c.layers.getByName(names[i]);
        return c;
    };

    function bounds(L) {
        var b = L.bounds;
        return [px(b[0]), px(b[1]), px(b[2]), px(b[3])];
    }
    P.bounds = function (path) { return bounds(P.layer(path)); };

    // ---------- state: the whole layer stack in one call (Action Manager: fast on big stacks) ----------
    function docGet(key) {
        var r = new ActionReference();
        r.putProperty(s2t('property'), s2t(key));
        r.putEnumerated(s2t('document'), s2t('ordinal'), s2t('targetEnum'));
        return executeActionGet(r);
    }

    P.layers = function () {
        var n = docGet('numberOfLayers').getInteger(s2t('numberOfLayers'));
        var hasBg = docGet('hasBackgroundLayer').getBoolean(s2t('hasBackgroundLayer'));
        var out = [], stack = [], first = hasBg ? 0 : 1;
        for (var i = n; i >= first; i--) {          // top of the stack first
            var r = new ActionReference();
            r.putIndex(s2t('layer'), i);
            var d = executeActionGet(r);
            var sect = d.hasKey(s2t('layerSection')) ? t2s(d.getEnumerationValue(s2t('layerSection'))) : 'layerSectionContent';
            if (sect === 'layerSectionEnd') { stack.pop(); continue; }
            var name = d.getString(s2t('name'));
            var e = {
                path: stack.concat([name]).join('/'),
                name: name,
                id: d.getInteger(s2t('layerID')),
                group: sect === 'layerSectionStart',
                depth: stack.length,
                visible: d.getBoolean(s2t('visible')),
                opacity: Math.round(d.getInteger(s2t('opacity')) * 100 / 255),
                blend: d.hasKey(s2t('mode')) ? t2s(d.getEnumerationValue(s2t('mode'))) : null,
                mask: d.hasKey(s2t('hasUserMask')) ? d.getBoolean(s2t('hasUserMask')) : false
            };
            if (d.hasKey(s2t('bounds'))) {
                var b = d.getObjectValue(s2t('bounds'));
                e.bounds = [b.getUnitDoubleValue(s2t('left')), b.getUnitDoubleValue(s2t('top')),
                            b.getUnitDoubleValue(s2t('right')), b.getUnitDoubleValue(s2t('bottom'))];
            }
            out.push(e);
            if (e.group) stack.push(name);
        }
        return out;
    };

    P.state = function () {
        if (app.documents.length === 0) return { documents: [] };
        var d = app.activeDocument, docs = [];
        for (var i = 0; i < app.documents.length; i++) docs.push(app.documents[i].name);
        var path = null;
        try { path = d.fullName.fsName; } catch (e) { path = null; }   // unsaved document
        return {
            documents: docs,
            name: d.name, path: path, saved: d.saved,
            width: px(d.width), height: px(d.height), resolution: d.resolution,
            mode: String(d.mode), bits: String(d.bitsPerChannel),
            activeLayer: d.activeLayer.name,
            layers: P.layers()
        };
    };

    // ---------- export a view of the composite for measuring and checking ----------
    // o.rect = [left, top, right, bottom] crops first (much faster than whole-image exports),
    // o.scale > 1 enlarges with nearest neighbour (zoomed check crops), < 1 shrinks (overview).
    // Uses a non-merged duplicate + flatten (a merged duplicate drops alpha channels).
    P.exportView = function (path, o) {
        o = o || {};
        var x = app.activeDocument.duplicate('psmcp_view', false), res;
        try {
            if (o.rect) x.crop([o.rect[0], o.rect[1], o.rect[2], o.rect[3]]);
            x.flatten();
            // Wide-gamut documents (Lightroom sends ProPhoto RGB) look orange and flat when their
            // numbers are read as sRGB: convert the throwaway copy so previews match the screen.
            try { if (x.colorProfileName !== 'sRGB IEC61966-2.1')
                x.convertProfile('sRGB IEC61966-2.1', Intent.RELATIVECOLORIMETRIC, true, false); } catch (eP) {}
            if (o.scale && o.scale !== 1) {
                x.resizeImage(UnitValue(Math.round(px(x.width) * o.scale), 'px'), null, null,
                    o.scale > 1 ? ResampleMethod.NEARESTNEIGHBOR : ResampleMethod.BICUBIC);
            }
            var opt = new PNGSaveOptions();
            try { opt.compression = (o.compression === undefined) ? 0 : o.compression; } catch (e1) {}
            opt.interlaced = false;
            try { opt.embedColorProfile = true; } catch (eE) {}
            x.saveAs(new File(path), opt, true);
            res = { path: path, width: px(x.width), height: px(x.height), rect: o.rect || null, scale: o.scale || 1 };
        } finally {
            x.close(SaveOptions.DONOTSAVECHANGES);
        }
        return res;
    };

    // ---------- option groups (standing rule 1) ----------
    // Makes group `name` just above the top-level item holding the first listed layer, copies each
    // listed layer into it (same order, same names) and hides the originals. List layers top first.
    P.newOption = function (name, paths) {
        var d = app.activeDocument, firstTop = P.layer(parts(paths[0])[0]);
        return P.step('PSMCP option: ' + name, function () {
            var g = d.layerSets.add();
            g.name = name;
            g.move(firstTop, ElementPlacement.PLACEBEFORE);
            var made = [];
            for (var i = 0; i < paths.length; i++) {
                var L = P.layer(paths[i]);
                var c = L.duplicate(g, ElementPlacement.PLACEATEND);
                c.name = L.name;
                L.visible = false;
                made.push(name + '/' + c.name);
            }
            return { group: name, copies: made, hidden: paths };
        });
    };

    // ---------- placing a computed patch (pixel pipeline step 4) ----------
    // o.left/o.top = where the PNG's top-left corner goes in the document. Paste trims transparent
    // margins, so the content offset inside the PNG is measured and added: no more off-by-margin.
    // o.above = layer path to paste above; o.name = layer name; o.replace = delete an older sibling
    // with the same name first (redo by replacing, rule 2). Only ever deletes a same-named sibling.
    P.placePatch = function (png, o) {
        var d = app.activeDocument;
        var p = app.open(new File(png)), off;
        try {
            off = bounds(p.activeLayer);
            p.selection.selectAll();
            p.selection.copy();
        } finally {
            p.close(SaveOptions.DONOTSAVECHANGES);
        }
        app.activeDocument = d;
        return P.step('PSMCP patch: ' + (o.name || png), function () {
            var old = null;
            if (o.above) d.activeLayer = P.layer(o.above);
            if (o.replace && o.name) {
                var parent = d.activeLayer.parent;
                try { old = parent.layers.getByName(o.name); } catch (e) { old = null; }
            }
            var L = d.paste();
            var b = bounds(L);
            L.translate(o.left + off[0] - b[0], o.top + off[1] - b[1]);
            if (o.name) L.name = o.name;
            if (old && old !== L) old.remove();
            return { name: L.name, bounds: bounds(L), replaced: !!old };
        });
    };

    return P;
})();
