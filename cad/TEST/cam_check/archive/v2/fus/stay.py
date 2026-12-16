import adsk.core, adsk.fusion, adsk.cam, time, os
app = adsk.core.Application.get()
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/Hub'
def main():
    doc = app.activeDocument
    assert doc.name.startswith('Motor_Hub_CAM'), doc.name
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    G = globals()
    L = G.get('LET', 'D'); LEVEL = G.get('LEVEL', None); DIST = G.get('DIST', None); NEF = G.get('NEF', None); POST = G.get('POST', []); EXTRA = G.get('EXTRA', {})
    S = [s for s in cam.setups if s.name.startswith(L + ' ')][0]
    for o in S.allOperations:
        if o.strategy != 'adaptive': continue
        p = o.parameters.itemByName('stayDownLevel')
        ok, names, values = p.value.getChoices()
        if G.get('SHOW'): print('choices', list(values), '| now', p.expression)
        tag = o.name.split('  ')[1]
        if LEVEL == 'MAX': p.expression = "'%s'" % list(values)[-1]
        elif LEVEL is not None: p.expression = "'%s'" % LEVEL
        if DIST is not None: o.parameters.itemByName('stayDownDistance').expression = DIST
        if NEF is not None: o.parameters.itemByName('noEngagementFeedrate').expression = NEF
        for k, v in EXTRA.get(tag, {}).items(): o.parameters.itemByName(k).expression = v
    f = cam.generateToolpath(S)
    t0 = time.time()
    while not f.isGenerationCompleted and time.time() - t0 < 900:
        adsk.doEvents(); time.sleep(0.2)
    print(L, 'gen %.0fs' % (time.time() - t0), [(o.name.split('  ')[1], o.strategy[:5], o.isToolpathValid, o.hasWarning) for o in S.allOperations])
    for fn in POST:
        p = [q for q in cam.ncPrograms if q.name == fn][0]
        ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        fp = OUT + '/' + fn + '.nc'
        print('  ', fn, ok, os.path.getsize(fp) if os.path.exists(fp) else 'MISSING')
