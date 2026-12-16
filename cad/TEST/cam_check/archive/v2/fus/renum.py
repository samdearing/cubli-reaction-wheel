exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/tidy1.py').read())
def pv(t, n):
    p = t.parameters.itemByName(n)
    return p.value.value if p is not None else None
def tools(cam):
    lib = cam.documentToolLibrary
    out = []
    for i in range(lib.count):
        t = lib.item(i)
        ops = lib.operationsByTool(t)
        out.append((i, t, pv(t, 'tool_number'), pv(t, 'tool_lengthOffset'), pv(t, 'tool_diameterOffset'), round(pv(t, 'tool_diameter') * 10, 3), pv(t, 'tool_type'), (pv(t, 'tool_comment') or '')[:34], len(ops)))
    return lib, out
def main3():
    G = globals()
    prefix = G.get('DOC'); MAP = G.get('MAP', {}); COMMENT = G.get('COMMENT', {})
    d = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith(prefix) and top(app.documents.item(i))][-1]
    if not d.isActive: d.activate(); pump(3)
    cam = camof(d)
    lib, tl = tools(cam)
    for r in tl: print('  lib[%d] T%s H%s D%s dia %.3f mm %s "%s" ops=%d' % (r[0], r[2], r[3], r[4], r[5], r[6], r[7], r[8]))
    if not MAP: return
    # remove library entries no operation uses (highest index first)
    if G.get('PRUNE'):
        for r in sorted(tl, key=lambda r: -r[0]):
            if r[8] == 0:
                print('  removing unused lib[%d] T%s "%s":' % (r[0], r[2], r[7]), lib.remove(r[0]))
        lib, tl = tools(cam)
    before = {o.operationId: (o.isToolpathValid, o.operationState) for s in cam.setups for o in s.allOperations}
    for r in tl:
        t = r[1]; old = r[2]
        if r[8] == 0 or old not in MAP: continue
        new = MAP[old]
        for n in ('tool_number', 'tool_lengthOffset', 'tool_diameterOffset'):
            t.parameters.itemByName(n).value.value = new
        if old in COMMENT: t.parameters.itemByName('tool_comment').value.value = COMMENT[old]
        ok = lib.update(t, False)
        print('  T%s -> T%s update:' % (old, new), ok)
    pump(2)
    after = {o.operationId: (o.isToolpathValid, o.operationState) for s in cam.setups for o in s.allOperations}
    changed = sum(1 for k in before if before[k] != after[k])
    print('  operations whose toolpath state changed: %d of %d' % (changed, len(before)), '| states now:', sorted(set(after.values())))
    for s in cam.setups:
        print('  ', s.name[:3], [(o.tool.parameters.itemByName('tool_number').value.value, o.parameters.itemByName('tool_spindleSpeed').expression, o.parameters.itemByName('tool_feedCutting').expression) for o in s.allOperations])
