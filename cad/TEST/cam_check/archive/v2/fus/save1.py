exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/common.py').read())
def main():
    which = globals().get('WHICH', 'both')
    if which in ('hub', 'both'):
        d, cam = act('Motor_Hub_CAM')
        bad = [o.name for s in cam.setups for o in s.allOperations if not o.isToolpathValid]
        assert not bad, bad
        ok = d.save(globals().get('HUBMSG', 'Hub CAM rebuilt: half inch end mill does the outside, one NC program per tool load, 4500 rpm'))
        for _ in range(50): adsk.doEvents()
        print('hub save', ok, 'modified' if d.isModified else 'saved', 'v%s' % d.dataFile.versionNumber)
    if which in ('fix', 'both'):
        d, cam = act('Hub_Fixture_revB')
        bad = [o.name for s in cam.setups for o in s.allOperations if not o.isToolpathValid]
        assert not bad, bad
        progs = sorted([p for p in cam.ncPrograms], key=lambda p: p.name)
        if hasattr(progs[0], 'moveAfter'):
            for a, b in zip(progs, progs[1:]):
                b.moveAfter(a)
        print('fixture programs:', [p.name[:6] for p in cam.ncPrograms])
        ok = d.save('Fixture CAM rebuilt: half inch end mill for all milling, inch drills, one NC program per tool load, 4500 rpm')
        for _ in range(50): adsk.doEvents()
        print('fixture save', ok, 'modified' if d.isModified else 'saved', 'v%s' % d.dataFile.versionNumber)
