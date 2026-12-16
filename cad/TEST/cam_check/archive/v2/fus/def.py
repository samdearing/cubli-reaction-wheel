import adsk.core, adsk.fusion, adsk.cam, time, os
app = adsk.core.Application.get()
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/Hub'
PLAN = [('D', 'T6', 15, 'rough_inside_upper', '0.5 in end mill - rough the inside, upper levels'),
        ('D', 'T7', 16, 'rough_inside_lower_and_finish_inner_face', '0.375 in long end mill - rough the inside lower levels, finish the inner face'),
        ('D', 'T8', 17, 'ball_seats', '0.375 in ball end mill - ball seats and shank reliefs'),
        ('E', 'T8', 18, 'ball_seats', '0.375 in ball end mill - ball seats and shank reliefs'),
        ('E', 'T7', 19, 'finish_inner_face', '0.375 in long end mill - finish the inner face'),
        ('F', 'T7', 20, 'finish_inner_face', '0.375 in long end mill - finish the inner face'),
        ('F', 'T8', 21, 'ball_seats', '0.375 in ball end mill - ball seats and shank reliefs')]

def setp(o, n, e):
    p = o.parameters.itemByName(n)
    if p is None: raise Exception('no param %s on %s' % (n, o.name))
    p.expression = e

def feeds(op, rpm, cut, ramp, plunge):
    setp(op, 'tool_spindleSpeed', '%g rpm' % rpm)
    for k in ('tool_feedCutting', 'tool_feedEntry', 'tool_feedExit'):
        setp(op, k, '%g mm/min' % cut)
    setp(op, 'tool_feedRamp', '%g mm/min' % ramp)
    setp(op, 'tool_feedPlunge', '%g mm/min' % plunge)
    p = op.parameters.itemByName('tool_rampSpindleSpeed')
    if p: p.expression = 'tool_spindleSpeed'

def main():
    doc = app.activeDocument
    assert doc.name.startswith('Motor_Hub_CAM'), doc.name
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    RET = globals().get('RET', 'minimum')
    for L in 'DEF':
        S = [s for s in cam.setups if s.name.startswith(L + ' ')][0]
        for o in S.allOperations:
            tag = o.name.split('  ')[1]
            if tag == 'T6':
                feeds(o, 4500, 975, 300, 150)
            elif tag == 'T7' and o.strategy == 'adaptive':
                feeds(o, 4500, 690, 200, 100)
            elif tag == 'T7':
                feeds(o, 4500, 450, 200, 100)
            elif tag == 'T8' and o.strategy == 'drill':
                feeds(o, 4500, 90, 45, 90)
            elif tag == 'T8':
                feeds(o, 4500, 270, 135, 90)
            p = o.parameters.itemByName('retractionPolicy')
            if p is not None and o.strategy in ('adaptive', 'horizontal'): p.expression = "'%s'" % RET
        o7 = [o for o in S.allOperations if '  T7  ' in o.name]; o8 = [o for o in S.allOperations if '  T8  ' in o.name]
        if L == 'E':
            # ball seats first (T8 is still in the spindle from D), then the inner face
            first7 = o7[0]
            for o in o8: o.moveBefore(first7)
            S.name = S.name.replace('(T7 T8)', '(T8 T7)')
        f = cam.generateToolpath(S)
        t0 = time.time()
        while not f.isGenerationCompleted and time.time() - t0 < 900:
            adsk.doEvents(); time.sleep(0.2)
        print(L, 'gen %.0fs' % (time.time() - t0), [(o.name.split('  ')[1], o.strategy[:5], o.isToolpathValid, o.hasWarning) for o in S.allOperations])
    tmpl = [p for p in cam.ncPrograms if p.name.startswith('HUB_')][0]
    for L, tag, idx, short, desc in PLAN:
        S = [s for s in cam.setups if s.name.startswith(L + ' ')][0]
        oplist = [o for o in S.allOperations if ('  ' + tag + '  ') in o.name]
        fn = '%02d_%s_%s_%s' % (idx, L, tag, short)
        ex = [p for p in cam.ncPrograms if p.name == fn]
        if ex: p = ex[0]
        else:
            have = [q.operationId for q in cam.ncPrograms]
            tmpl.duplicate(); adsk.doEvents()
            p = [q for q in cam.ncPrograms if q.operationId not in have][0]
        p.operations = oplist
        setp(p, 'nc_program_filename', "'%s'" % fn); setp(p, 'nc_program_name', "'%d'" % (3000 + idx))
        setp(p, 'nc_program_comment', "'%s  %s'" % (S.name.split(' - ')[0], desc))
        setp(p, 'nc_program_output_folder', "'%s'" % OUT); setp(p, 'nc_program_openInEditor', 'false')
        p.name = fn
        ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        fp = OUT + '/' + fn + '.nc'
        print('  ', fn, ok, os.path.getsize(fp) if os.path.exists(fp) else 'MISSING', len(oplist))
