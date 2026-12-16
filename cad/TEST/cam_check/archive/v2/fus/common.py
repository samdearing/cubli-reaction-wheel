import adsk.core, adsk.fusion, adsk.cam, time, os
app = adsk.core.Application.get()
def camof(d):
    try: return adsk.cam.CAM.cast(d.products.itemByProductType('CAMProductType'))
    except Exception: return None
def find(prefix):
    """the WORKING copy of a document (the fixture is also loaded a second time as the hub's reference - skip that one)"""
    best = None
    for i in range(app.documents.count):
        d = app.documents.item(i)
        if not d.name.startswith(prefix): continue
        c = camof(d)
        if c is None: continue
        if prefix.startswith('Hub_Fixture'):
            if any('(run' in s.name for s in c.setups): best = d
        else: best = d
    if best is None: raise Exception('working doc not found: ' + prefix)
    return best
def act(prefix):
    d = find(prefix)
    if not d.isActive: d.activate()
    for _ in range(20): adsk.doEvents()
    return d, camof(d)
def gen(cam, setup):
    f = cam.generateToolpath(setup); t0 = time.time()
    while not f.isGenerationCompleted and time.time() - t0 < 1200:
        adsk.doEvents(); time.sleep(0.2)
    return time.time() - t0
def setp(o, n, e):
    p = o.parameters.itemByName(n)
    if p is None: raise Exception('no param %s on %s' % (n, o.name))
    p.expression = e
FEEDK = ['tool_spindleSpeed', 'tool_rampSpindleSpeed', 'tool_feedCutting', 'tool_feedEntry', 'tool_feedExit', 'tool_feedRamp', 'tool_feedPlunge', 'tool_feedRetract', 'tool_feedTransition', 'tool_coolant']
def snap(o):
    return {k: o.parameters.itemByName(k).expression for k in FEEDK if o.parameters.itemByName(k) is not None}
def retool(ops, comment):
    """one shared Tool object on every op in ops, with a new comment; feeds and speeds kept exactly as they were"""
    snaps = [snap(o) for o in ops]
    t = ops[0].tool
    t.parameters.itemByName('tool_comment').value.value = comment
    for o, s in zip(ops, snaps):
        o.tool = t
        for k, e in s.items():
            p = o.parameters.itemByName(k)
            if p.expression != e: p.expression = e
    return [(o.name[:24], k, o.parameters.itemByName(k).expression, e) for o, s in zip(ops, snaps) for k, e in s.items() if o.parameters.itemByName(k).expression != e]
def post(cam, names, out):
    res = []
    for fn in names:
        p = [q for q in cam.ncPrograms if q.name == fn][0]
        setp(p, 'nc_program_output_folder', "'%s'" % out); setp(p, 'nc_program_openInEditor', 'false')
        fp = out + '/' + fn + '.nc'
        if os.path.exists(fp): os.remove(fp)
        ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        res.append((fn, ok, os.path.getsize(fp) if os.path.exists(fp) else 'MISSING'))
    return res
