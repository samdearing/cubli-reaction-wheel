exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/common.py').read())
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/Hub_fixture'
def main():
    d, cam = act('Hub_Fixture_revB')
    assert d.isModified and cam.setups.count == 2
    ops = {}
    for s in cam.setups:
        for o in s.allOperations: ops.setdefault(o.name.split('  ')[1], []).append(o)
    print({k: len(v) for k, v in ops.items()})
    bad = []
    bad += retool(ops['T11'], '0.250 in jobber drill - counterbores - 0.266 in also ok')
    bad += retool(ops['T3'], 'No. 1 center drill - 0.125 in body - stickout 17 mm or more')
    bad += retool(ops['T9'], 'No. 31 jobber drill 0.120 in - pin holes')
    bad += retool(ops['T10'], 'No. 29 jobber drill 0.136 in - M3 clearance')
    print('feed mismatches after retool:', bad)
    REN = {'Drill 1/4 in counterbores': 'FX2  T11  Drill 0.25 in counterbores - head seat 15.25 below the island top',
           'Drill #31': 'FX1  T9  Drill No. 31 pin holes 8.5 deep', 'Drill #29': 'FX1  T10  Drill No. 29 screw holes into the counterbores'}
    for s in cam.setups:
        for o in s.allOperations:
            for k, v in REN.items():
                if k in o.name: o.name = v
            if o.strategy == 'adaptive': setp(o, 'optimalLoad', '2.5 mm')
    PC = {'01_': 'FX2 bottom up - T11 0.25 in drill - counterbores', '02_': 'FX1 top up - T6 0.5 in end mill - all milling', '03_': 'FX1 top up - T3 center drill - 7 holes',
          '04_': 'FX1 top up - T9 No. 31 drill - 3 pin holes', '05_': 'FX1 top up - T10 No. 29 drill - 4 screw holes'}
    for p in cam.ncPrograms:
        setp(p, 'nc_program_comment', "'%s'" % PC[p.name[:3]])
    for s in cam.setups:
        t = gen(cam, s)
        print(s.name[:4], 'gen %.0fs' % t, [(o.name.split('  ')[1], o.strategy[:5], o.isToolpathValid, o.hasWarning) for o in s.allOperations])
    names = sorted(p.name for p in cam.ncPrograms)
    print(post(cam, names, OUT))
    for s in cam.setups:
        for o in s.allOperations:
            print('  ', o.name, '|', o.tool.parameters.itemByName('tool_comment').value.value, '|', o.parameters.itemByName('tool_spindleSpeed').expression, o.parameters.itemByName('tool_feedCutting').expression, o.parameters.itemByName('tool_feedPlunge').expression)
