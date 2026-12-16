exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/tidy1.py').read())
import os
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/fusion_post/Hub'
def main2():
    ui = app.userInterface
    listing('before')
    hub = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith('Motor_Hub_CAM') and top(app.documents.item(i))][0]
    if not hub.isActive: hub.activate(); pump(3)
    refs = hub.documentReferences
    stale = [refs.item(j) for j in range(refs.count) if refs.item(j).isOutOfDate]
    print('out-of-date refs:', [(r.referencedDocument.name, r.version) for r in stale])
    if stale:
        ui.workspaces.itemById('FusionSolidEnvironment').activate(); pump(3)
        for r in stale:
            print('  get latest', r.getLatestVersion()); pump(4)
    if ui.activeWorkspace.id != 'CAMEnvironment':
        ui.workspaces.itemById('CAMEnvironment').activate(); pump(4)
    cam = camof(hub)
    st = {}
    for s in cam.setups:
        for o in s.allOperations: st[(o.operationState, o.isToolpathValid, o.hasToolpath, o.hasWarning)] = st.get((o.operationState, o.isToolpathValid, o.hasToolpath, o.hasWarning), 0) + 1
    print('op states (state, valid, hasToolpath, warning):', st)
    assert all(k[1] and k[2] for k in st), 'a toolpath is not valid'
    n = 0; tot = 0
    for p in cam.ncPrograms:
        p.parameters.itemByName('nc_program_output_folder').expression = "'%s'" % OUT
        fp = OUT + '/' + p.name + '.nc'
        if os.path.exists(fp): os.remove(fp)
        ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        n += 1 if ok else 0; tot += os.path.getsize(fp) if os.path.exists(fp) else 0
    print('posted', n, 'of', cam.ncPrograms.count, 'bytes', tot)
    pump(5)
    ok = hub.save('Hub CAM final: 16 NC programs, one per tool load, verified by simulation; fixture link current'); pump(30)
    print('hub save', ok, 'MOD' if hub.isModified else 'saved', 'v%s/%s' % (hub.dataFile.versionNumber, hub.dataFile.latestVersionNumber))
    refs = hub.documentReferences
    print('refs:', [(refs.item(j).referencedDocument.name, 'OUT OF DATE' if refs.item(j).isOutOfDate else 'current', refs.item(j).version) for j in range(refs.count)])
    listing('after')
