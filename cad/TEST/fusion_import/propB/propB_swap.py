"""Swap the rev B items into Cubli_Assembly_revA (Fusion).  Run through exec: main({'step': ...}).
steps: 'star' (7 star-point parts), 'tray' (tray rev I body), 'wires' (17 rerouted conductors), 'ubec' (move -1.5 mm in x),
       'verify' (interference checks), 'save' (save with a description)."""
import adsk.core, adsk.fusion, os, json

DIR = r'C:\Users\Samue\Desktop\cubli-reaction-wheel\cad\TEST\fusion_import\propB'
ASM = 'Cubli_Assembly_revA'


def _doc(app):
    return [d for d in app.documents if d.name == ASM][0]


def _find_child(occ_or_comp, name):
    occs = occ_or_comp.childOccurrences if isinstance(occ_or_comp, adsk.fusion.Occurrence) else occ_or_comp.occurrences
    key = name[:45]
    hits = [o for o in occs if o.component.name[:45] == key or o.name[:45] == key]
    return hits


def _swap(app, parent_occ, item):
    """delete the old occurrence under parent_occ and import the new STEP into the parent's component"""
    comp = parent_occ.component
    old = [o for o in comp.occurrences if o.component.name[:45] == item['old'][:45]]
    if len(old) != 1:
        raise RuntimeError('old item not unique/found: %s -> %s' % (item['old'], [o.component.name for o in comp.occurrences]))
    old[0].deleteMe()
    n0 = comp.occurrences.count
    im = app.importManager
    opts = im.createSTEPImportOptions(os.path.join(DIR, item['file']))
    im.importToTarget(opts, comp)
    new = [comp.occurrences.item(i) for i in range(n0, comp.occurrences.count)]
    names = [(o.name, o.component.bRepBodies.count) for o in new]
    return names


def main(ctl):
    app = adsk.core.Application.get()
    prev = app.activeDocument
    doc = _doc(app)
    if ctl.get('step') in ('star', 'tray', 'wires', 'ubec'):
        doc.activate()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    root = des.rootComponent
    items = json.load(open(os.path.join(DIR, ctl.get('list', 'swap_list.json'))))
    pa = root.occurrences.itemByName('Proposal A - harness + power (review):1')
    power = [o for o in pa.childOccurrences if o.name.startswith('Proposal A - power and switch')][0]
    harness = [o for o in pa.childOccurrences if o.name.startswith('Proposal A - harness')][0]
    tray = [o for o in pa.childOccurrences if o.name.startswith('Tray rev I proposal')][0]
    step = ctl.get('step')
    if step == 'star':
        star = [o for o in power.childOccurrences if o.name.startswith('Star point')][0]
        for it in items:
            if it['kind'] == 'part':
                print('star', it['new'][:50], _swap(app, star, it))
    if step == 'tray':
        for it in items:
            if it['kind'] == 'tray':
                print('tray', _swap(app, tray, it))
    if step == 'wires':
        runs = {o.name.split(' ')[0]: o for o in harness.childOccurrences}
        for it in items:
            if it['kind'] == 'wire':
                print('wire', it['run'], it['new'][:44], _swap(app, runs[it['run']], it))
    if step == 'ubec':
        elec = root.occurrences.itemByName('Electronics:1')
        u = elec.component.occurrences.itemByName('UBEC 5V 3A:1').createForAssemblyContext(elec)
        m = u.transform2
        t = m.translation
        if abs(t.x) < 1e-6:
            t.x = t.x - 0.15
            m.translation = t
            u.transform2 = m
        print('UBEC translation now (mm)', [round(v * 10, 3) for v in (u.transform2.translation.x, u.transform2.translation.y, u.transform2.translation.z)])
        if des.snapshots.hasPendingSnapshot:
            des.snapshots.add()
            print('position captured')
    if step == 'verify':
        def occ(name):
            return [o for o in root.allOccurrences if o.name.startswith(name)][0]
        pairs = [('Bulk cap 470 uF 35 V low-ESR (10 x 16', 'Corner block 2:1'), ('Electronics tray rev I (proposal body)', 'Corner block 2:1'),
                 ('UBEC 5V 3A:1', 'Electronics tray rev I (proposal body)'), ('Bulk cap 470 uF 35 V low-ESR (10 x 16', 'SimpleFOC Mini 1:1'),
                 ('Star board (perfboard 10 x 10', 'SimpleFOC Mini 3:1'), ('Electronics tray rev I (proposal body)', 'SimpleFOC Mini 1:1')]
        for a, b in pairs:
            coll = adsk.core.ObjectCollection.create()
            coll.add(occ(a).bRepBodies.item(0)); coll.add(occ(b).bRepBodies.item(0))
            ii = des.createInterferenceInput(coll); ii.areCoincidentFacesIncluded = False
            res = des.analyzeInterference(ii)
            vol = sum(res.item(i).interferenceBody.volume * 1000 for i in range(res.count))
            print('%-45s | %-40s interference %.3f mm3' % (a[:45], b[:40], vol))
        n = 0
        for o in root.allOccurrences:
            if o.name.startswith(('Bulk cap', 'Star ', 'Electronics tray rev I', 'main feed', 'VM pair', 'ctl M2', 'UBEC')):
                n += 1
        print('occurrences found', n)
    if step == 'save':
        print('saved', doc.save(ctl.get('msg', 'Proposal A rev B')))
    if prev and prev.name != doc.name and ctl.get('step') in ('star', 'tray', 'wires', 'ubec'):
        prev.activate()
    print('active', app.activeDocument.name)
