import adsk.core, adsk.fusion, adsk.cam, time
app = adsk.core.Application.get()
def top(d):
    try:
        d.isUpToDate
        return True
    except Exception:
        return False
def camof(d):
    try: return adsk.cam.CAM.cast(d.products.itemByProductType('CAMProductType'))
    except Exception: return None
def pump(sec):
    t0 = time.time()
    while time.time() - t0 < sec:
        adsk.doEvents(); time.sleep(0.1)
def listing(tag):
    out = []
    for i in range(app.documents.count):
        d = app.documents.item(i); c = camof(d)
        out.append((i, d.name, 'TOP' if top(d) else 'ref', 'MOD' if d.isModified else 'saved', 'ACT' if d.isActive else '', 'v%s/%s' % (d.dataFile.versionNumber, d.dataFile.latestVersionNumber), c.ncPrograms.count if c else '-'))
    print(tag, out)
def main():
    step = globals().get('STEP')
    listing('before')
    if step == 'save_close_hub':
        hub = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith('Motor_Hub_CAM') and top(app.documents.item(i))][0]
        hub.activate(); pump(3)
        ok = hub.save('Hub CAM final: 16 NC programs, one per tool load, verified by simulation'); pump(25)
        print('hub save', ok, 'MOD' if hub.isModified else 'saved', 'v%s' % hub.dataFile.versionNumber)
        ok = hub.close(False); pump(5)
        print('hub closed', ok)
    if step == 'fix_fixture':
        fx = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith('Hub_Fixture_revB') and top(app.documents.item(i))]
        print('top-level fixture docs:', len(fx))
        d = fx[-1]; d.activate(); pump(3)
        cam = camof(d)
        assert cam.ncPrograms.count == 5 and any('(run' in s.name for s in cam.setups)
        for p in cam.ncPrograms:
            p.parameters.itemByName('nc_program_output_folder').expression = "'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/fusion_post/Hub_fixture'"
        ok = d.save('Fixture CAM final: 5 NC programs, one per tool load, verified by simulation'); pump(25)
        print('fixture save', ok, 'MOD' if d.isModified else 'saved', 'v%s/%s' % (d.dataFile.versionNumber, d.dataFile.latestVersionNumber), [p.name[:2] for p in cam.ncPrograms])
    listing('after')
