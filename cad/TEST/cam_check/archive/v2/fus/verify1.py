exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/common.py').read())
BASE = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/'
def main():
    sub = globals().get('SUB', 'verify')
    ui = app.userInterface
    for prefix, folder in (('Motor_Hub_CAM', 'Hub'), ('Hub_Fixture_revB', 'Hub_fixture')):
        if globals().get('ONLY') and globals()['ONLY'] != folder: continue
        d, cam = act(prefix)
        if ui.activeWorkspace.id != 'CAMEnvironment':
            ui.workspaces.itemById('CAMEnvironment').activate()
            for _ in range(200): adsk.doEvents()
        states = {}
        for s in cam.setups:
            for o in s.allOperations:
                states.setdefault((o.operationState, o.isToolpathValid, o.hasToolpath), []).append(o.name[:12])
        print(prefix, 'modified' if d.isModified else 'saved', 'ws', ui.activeWorkspace.id, '| op states:', {str(k): len(v) for k, v in states.items()})
        out = BASE + sub + '/' + folder
        if not os.path.isdir(out): os.makedirs(out)
        names = [p.name for p in cam.ncPrograms]
        res = post(cam, names, out)
        print('  posted', len(res), all(r[1] for r in res), sum(r[2] for r in res), 'bytes ->', sub + '/' + folder)
