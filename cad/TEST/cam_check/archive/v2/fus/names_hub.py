exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/renum.py').read())
import os
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/fusion_post/Hub'
MAP = {6: 2, 2: 6, 4: 7, 7: 8, 8: 9}
COMMENT = {4: 'No. 40 jobber drill 0.098 in - M3 tap drill - No. 39 0.0995 in also ok', 8: '0.375in ball carbide LONG 4in OAL - stickout 56 mm'}
SETUP = {'A': 'A  +Z outside - raw block, 2.200 in side vertical (T2 T6 T7)',
         'B': 'B  +X outside - lands from A against the fixed jaw, block on the fixture plate (T2 T6 T7)',
         'C': 'C  -Y outside - lands from A against the fixed jaw, block on the fixture plate (T2 T6 T7)',
         'D': 'D  +Z plate on fixture - interior rough, +Z inner face, Lz Uz EAR seats (T2 T8 T9)',
         'E': 'E  +X plate on fixture - +X inner face, Lx Ux seats (T9 T8)',
         'F': 'F  -Y plate on fixture - -Y inner face, Ly Uy seats (T8 T9)'}
SIDE = {'A': 'A  plus Z outside', 'B': 'B  plus X outside', 'C': 'C  minus Y outside', 'D': 'D  plus Z plate on the fixture', 'E': 'E  plus X plate on the fixture', 'F': 'F  minus Y plate on the fixture'}
HALF = 'T2 0.5 in end mill'; EIGHTH = 'T6 0.125 in end mill'; DRL = 'T7 No. 40 drill 0.098 in'; LONG = 'T8 0.375 in long end mill'; BALL = 'T9 0.375 in ball end mill'
PROG = {6: ('06_A_T2_half_mill_rough_and_finish', HALF + ' - rough and finish'), 7: ('07_A_T6_eighth_mill_small_features', EIGHTH + ' - small features and motor holes'), 8: ('08_A_T7_No40_drill_M3_holes', DRL + ' - M3 tap holes'),
        9: ('09_B_T2_half_mill_rough_and_finish', HALF + ' - rough and finish'), 10: ('10_B_T6_eighth_mill_small_features', EIGHTH + ' - small features and motor holes'), 11: ('11_B_T7_No40_drill_M3_holes', DRL + ' - M3 tap holes'),
        12: ('12_C_T2_half_mill_rough_and_finish', HALF + ' - rough and finish'), 13: ('13_C_T6_eighth_mill_small_features', EIGHTH + ' - small features and motor holes'), 14: ('14_C_T7_No40_drill_M3_holes', DRL + ' - M3 tap holes'),
        15: ('15_D_T2_half_mill_rough_inside_upper', HALF + ' - rough the inside, upper levels'), 16: ('16_D_T8_long_mill_rough_lower_finish_face', LONG + ' - rough the inside lower levels, finish the inner face'),
        17: ('17_D_T9_ball_mill_seats', BALL + ' - ball seats and shank reliefs'), 18: ('18_E_T9_ball_mill_seats', BALL + ' - ball seats and shank reliefs'),
        19: ('19_E_T8_long_mill_finish_face', LONG + ' - finish the inner face'), 20: ('20_F_T8_long_mill_finish_face', LONG + ' - finish the inner face'), 21: ('21_F_T9_ball_mill_seats', BALL + ' - ball seats and shank reliefs')}
def newrest(rest):
    if 'Start the 4 M3 holes' in rest: return 'Drill No. 40 0.098 in dia - start the 4 M3 holes slowly, 0.8 deep'
    if 'Drill for M3' in rest: return 'Drill No. 40 0.098 in dia - M3 tap holes 4 mm past the inner face, tap M3 before unclamping'
    if 'Plunge the 4 motor holes' in rest: return 'Plunge the 4 motor holes 0.125 in dia - 0.5 mm past the inner face'
    return rest.replace('+Z inner face', 'plus Z inner face').replace('+X inner face', 'plus X inner face').replace('-Y inner face', 'minus Y inner face')
def main5():
    ui = app.userInterface
    d = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith('Motor_Hub_CAM') and top(app.documents.item(i))][-1]
    if not d.isActive: d.activate(); pump(3)
    refs = d.documentReferences
    stale = [refs.item(j) for j in range(refs.count) if refs.item(j).isOutOfDate]
    if stale:
        ui.workspaces.itemById('FusionSolidEnvironment').activate(); pump(3)
        for r in stale: print('get latest', r.referencedDocument.name, r.getLatestVersion()); pump(4)
    if ui.activeWorkspace.id != 'CAMEnvironment':
        ui.workspaces.itemById('CAMEnvironment').activate(); pump(4)
    cam = camof(d)
    before = {o.operationId: (o.isToolpathValid, o.hasToolpath, o.operationState) for s in cam.setups for o in s.allOperations}
    assert all(v[0] and v[1] for v in before.values()), 'a toolpath was invalid before the change'
    lib, tl = tools(cam)
    for r in sorted(tl, key=lambda r: -r[0]):
        if r[8] == 0: lib.remove(r[0])
    lib, tl = tools(cam)
    for r in tl:
        t = r[1]; old = r[2]; new = MAP[old]
        for n in ('tool_number', 'tool_lengthOffset', 'tool_diameterOffset'): t.parameters.itemByName(n).value.value = new
        if old in COMMENT: t.parameters.itemByName('tool_comment').value.value = COMMENT[old]
        assert lib.update(t, False)
    pump(2)
    after = {o.operationId: (o.isToolpathValid, o.hasToolpath, o.operationState) for s in cam.setups for o in s.allOperations}
    print('tools in the document now:', sorted(set((r[2], r[7][:22]) for r in tools(cam)[1])), '| entries', lib.count)
    print('toolpath states changed by the renumbering: %d of %d' % (sum(1 for k in before if before[k] != after[k]), len(before)), sorted(set(after.values())))
    for s in cam.setups:
        L = s.name[0]; s.name = SETUP[L]
        for o in s.allOperations:
            tn = o.tool.parameters.itemByName('tool_number').value.value
            rest = o.name.split('  ', 2)[2]
            o.name = '%s  T%d  %s' % (L, tn, newrest(rest))
    for p in cam.ncPrograms:
        idx = int(p.name[:2]); fn, c = PROG[idx]; L = fn[3]
        p.parameters.itemByName('nc_program_filename').expression = "'%s'" % fn
        p.parameters.itemByName('nc_program_comment').expression = "'%s - %s'" % (SIDE[L], c)
        p.parameters.itemByName('nc_program_output_folder').expression = "'%s'" % OUT
        if p.name != fn: p.name = fn
        tn = sorted(set(o.tool.parameters.itemByName('tool_number').value.value for o in p.operations))
        assert tn == [int(fn.split('_')[2][1:])], (fn, tn)
    names = [p.name for p in cam.ncPrograms]
    assert names == [PROG[i][0] for i in range(6, 22)], names
    n = 0
    for p in cam.ncPrograms:
        ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        n += 1 if ok and os.path.exists(OUT + '/' + p.name + '.nc') else 0
    print('hub posted', n, 'of', cam.ncPrograms.count)
    pump(5)
    ok = d.save('Hub CAM: tools renumbered in order of use (T2, T6 to T9), drill and hole sizes in the operation names'); pump(30)
    print('hub save', ok, 'MOD' if d.isModified else 'saved', 'v%s/%s' % (d.dataFile.versionNumber, d.dataFile.latestVersionNumber))
    refs = d.documentReferences
    print('refs:', [(refs.item(j).referencedDocument.name, 'OUT OF DATE' if refs.item(j).isOutOfDate else 'current', refs.item(j).version) for j in range(refs.count)])
    for s in cam.setups:
        print(' S|' + s.name)
        for o in s.allOperations: print('    ' + o.name + (' [warning]' if o.hasWarning else ''))
