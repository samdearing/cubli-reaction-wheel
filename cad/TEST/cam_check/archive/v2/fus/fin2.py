exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/common.py').read())
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/final/Hub'
D6 = '0.5 in end mill'; D2 = '0.125 in end mill'; D4 = 'No. 40 drill'; D7 = '0.375 in long end mill'; D8 = '0.375 in ball end mill'
PLAN = [(6, 'A', 'T6', 'rough_and_finish', D6 + ' - rough and finish'), (7, 'A', 'T2', 'small_features_and_motor_holes', D2 + ' - small features and motor holes'), (8, 'A', 'T4', 'drill_M3_holes', D4 + ' - M3 tap holes'),
        (9, 'B', 'T6', 'rough_and_finish', D6 + ' - rough and finish'), (10, 'B', 'T2', 'small_features_and_motor_holes', D2 + ' - small features and motor holes'), (11, 'B', 'T4', 'drill_M3_holes', D4 + ' - M3 tap holes'),
        (12, 'C', 'T6', 'rough_and_finish', D6 + ' - rough and finish'), (13, 'C', 'T2', 'small_features_and_motor_holes', D2 + ' - small features and motor holes'), (14, 'C', 'T4', 'drill_M3_holes', D4 + ' - M3 tap holes'),
        (15, 'D', 'T6', 'rough_inside_upper', D6 + ' - rough the inside, upper levels'),
        (16, 'D', 'T7', 'rough_inside_lower_and_finish_inner_face', D7 + ' - rough the inside lower levels, finish the inner face'),
        (17, 'D', 'T8', 'ball_seats', D8 + ' - ball seats and shank reliefs'), (18, 'E', 'T8', 'ball_seats', D8 + ' - ball seats and shank reliefs'),
        (19, 'E', 'T7', 'finish_inner_face', D7 + ' - finish the inner face'), (20, 'F', 'T7', 'finish_inner_face', D7 + ' - finish the inner face'), (21, 'F', 'T8', 'ball_seats', D8 + ' - ball seats and shank reliefs')]
def main():
    d, cam = act('Motor_Hub_CAM')
    assert cam.setups.count == 6
    SS = {s.name[0]: s for s in cam.setups}
    # tool comment without brackets (one shared T4 across A, B, C)
    ops4 = [o for s in cam.setups for o in s.allOperations if '  T4  ' in o.name]
    print('T4 ops', len(ops4), 'feed mismatches:', retool(ops4, 'No. 40 jobber drill 0.098 in - M3 tap drill - No. 39 also ok'))
    for o in SS['D'].allOperations:
        if '(to Z 24)' in o.name: o.name = 'D  T6  Rough interior - upper levels to Z 24'
    offenders = [o.name for s in cam.setups for o in s.allOperations if any(c in o.name + o.tool.parameters.itemByName('tool_comment').value.value for c in '()/#')]
    print('names or tool comments with brackets or slashes:', offenders)
    # regenerate whatever is no longer valid
    f = cam.generateAllToolpaths(True); t0 = time.time()
    while not f.isGenerationCompleted and time.time() - t0 < 1500:
        adsk.doEvents(); time.sleep(0.3)
    print('regen %.0fs' % (time.time() - t0))
    for s in cam.setups:
        print(' ', s.name[:1], [(o.name.split('  ')[1], o.isToolpathValid, o.hasWarning) for o in s.allOperations])
    # rebuild the NC program list: 06..21 in order, nothing else
    old = [p for p in cam.ncPrograms]
    tmpl = [p for p in old if p.name == '06_A_T6_rough_and_finish'][0]
    new = {}
    for idx, L, tag, short, desc in reversed(PLAN):
        have = [q.operationId for q in cam.ncPrograms]
        tmpl.duplicate(); adsk.doEvents()
        p = [q for q in cam.ncPrograms if q.operationId not in have][0]
        S = SS[L]
        oplist = [o for o in S.allOperations if ('  ' + tag + '  ') in o.name]
        assert oplist, (L, tag)
        fn = '%02d_%s_%s_%s' % (idx, L, tag, short)
        p.operations = oplist
        setp(p, 'nc_program_filename', "'%s'" % fn); setp(p, 'nc_program_name', "'%d'" % (3000 + idx))
        setp(p, 'nc_program_comment', "'%s  %s'" % (S.name.split(' - ')[0], desc))
        p.name = 'NEW_' + fn; new[fn] = (p, len(oplist))
    for p in old: p.deleteMe()
    for fn, (p, n) in new.items(): p.name = fn
    if not os.path.isdir(OUT): os.makedirs(OUT)
    names = [p.name for p in cam.ncPrograms]
    print('programs:', len(names), names == sorted(names), names[0], names[-1])
    for r in post(cam, names, OUT): print('  ', r, new[r[0]][1])
