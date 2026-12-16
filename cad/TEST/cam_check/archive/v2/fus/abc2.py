import adsk.core, adsk.fusion, adsk.cam, time, os

app = adsk.core.Application.get()
SETUPS = globals().get('SETUPS')
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/Hub'
NCP = {'T6': ('rough_and_finish', '0.5 in end mill - rough and finish'), 'T2': ('small_features_and_motor_holes', '0.125 in end mill - small features and motor holes'), 'T4': ('drill_M3_holes', 'No. 40 drill - M3 tap holes')}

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

def dup(setup, op):
    ids = [o.operationId for o in setup.allOperations]
    op.duplicate(); adsk.doEvents()
    new = [o for o in setup.allOperations if o.operationId not in ids]
    assert len(new) == 1, len(new)
    return new[0]

def main():
    doc = app.activeDocument
    assert doc.name.startswith('Motor_Hub_CAM'), doc.name
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    SA = [s for s in cam.setups if s.name.startswith('A ')][0]
    T6 = [o for o in SA.allOperations if '  T6  ' in o.name][0].tool
    T2 = [o for o in SA.allOperations if '  T2  ' in o.name][0].tool
    T4 = [o for o in SA.allOperations if '  T4  ' in o.name][0].tool
    for L, SD, idx in SETUPS:
        S = [s for s in cam.setups if s.name.startswith(L + ' ')][0]
        ops = {}
        for o in S.allOperations:
            ops[o.name.split('  ')[1] + '|' + o.strategy] = o
        if 'T1|adaptive' in ops:
            rough = ops['T1|adaptive']; flats = ops['T1|horizontal']; walls = ops['T1|contour3d']
            t2fin = ops['T2|contour3d']; spot = ops['T3|drill']; d4 = ops['T4|drill']; d5 = ops['T5|drill']
            rough.tool = T6; flats.tool = T6; walls.tool = T6
            rough.name = L + '  T6  Rough the outside to 1 mm below the inner face'
            flats.name = L + '  T6  Finish flats - land tops and outer face'
            walls.name = L + '  T6  Finish walls - outline'
            t2r = dup(S, rough)
            t2r.tool = T2; t2fin.tool = T2; d5.tool = T2
            t2r.name = L + '  T2  Rest rough what the half inch cannot reach'
            t2fin.name = L + '  T2  Finish - slots, land corners and walls the half inch cannot reach'
            d5.name = L + '  T2  Plunge the 4 motor holes - 0.5 mm past the inner face'
            t2r.moveAfter(walls); t2fin.moveAfter(t2r); d5.moveAfter(t2fin)
            spot.deleteMe()
            d4.tool = T4
            d4.name = L + '  T4  Drill for M3 - 4 mm past the inner face, tap M3 before unclamping'
            st = dup(S, d4)
            st.name = L + '  T4  Start the 4 M3 holes slowly - 0.8 deep'
            st.moveAfter(d5); d4.moveAfter(st)
            S.name = S.name.replace('(T1 T2 T3 T4 T5)', '(T6 T2 T4)')
        o6 = [o for o in S.allOperations if '  T6  ' in o.name]; o2 = [o for o in S.allOperations if '  T2  ' in o.name]; o4 = [o for o in S.allOperations if '  T4  ' in o.name]
        rough, flats, walls = o6; t2r, t2fin, d5 = o2; st, d4 = o4
        feeds(rough, 4500, 1000, 400, 250)
        setp(rough, 'optimalLoad', '2.5 mm'); setp(rough, 'maximumStepdown', '%g mm' % SD); setp(rough, 'stockToLeave', '0.2 mm'); setp(rough, 'verticalStockToLeave', '0.1 mm'); setp(rough, 'retractionPolicy', "'minimum'")
        feeds(flats, 4500, 650, 325, 250)
        setp(flats, 'useStockToLeave', 'true'); setp(flats, 'stockToLeave', '0 mm'); setp(flats, 'verticalStockToLeave', '0 mm'); setp(flats, 'maximumStepover', '6 mm'); setp(flats, 'retractionPolicy', "'minimum'")
        feeds(walls, 4500, 650, 325, 250); setp(walls, 'maximumStepdown', '10 mm'); setp(walls, 'retractionPolicy', "'minimum'")
        feeds(t2r, 4500, 400, 150, 300)
        p = t2r.parameters.itemByName('defineStockBy')
        if p is not None: p.expression = "'rest'"
        else: setp(t2r, 'useRestMachining', 'true')
        setp(t2r, 'restMaterialSource', "'previousOperations'")
        setp(t2r, 'optimalLoad', '0.4 mm'); setp(t2r, 'maximumStepdown', '7 mm'); setp(t2r, 'stockToLeave', '0.1 mm'); setp(t2r, 'verticalStockToLeave', '0 mm'); setp(t2r, 'retractionPolicy', "'minimum'")
        feeds(t2fin, 4500, 350, 150, 300)
        setp(t2fin, 'restMaterialCutterDiameter', '12.7 mm'); setp(t2fin, 'restMaterialCornerRadius', '0.381 mm'); setp(t2fin, 'maximumStepdown', '1.5 mm'); setp(t2fin, 'retractionPolicy', "'minimum'")
        feeds(d5, 4500, 90, 45, 90)
        setp(d5, 'cycleType', "'deep-drilling'"); setp(d5, 'peckingDepth', '0.8 mm'); setp(d5, 'drillTipThroughBottom', 'false'); setp(d5, 'breakThroughDepth', '0 mm')
        setp(d5, 'bottomHeight_mode', "'from hole bottom'"); setp(d5, 'bottomHeight_offset', '-0.5 mm')
        setp(st, 'cycleType', "'drilling'"); setp(st, 'drillTipThroughBottom', 'false'); setp(st, 'breakThroughDepth', '0 mm'); setp(st, 'bottomHeight_mode', "'from hole top'"); setp(st, 'bottomHeight_offset', '-0.8 mm')
        feeds(st, 4500, 70, 35, 70); feeds(d4, 4500, 225, 112, 225)
        f = cam.generateToolpath(S)
        t0 = time.time()
        while not f.isGenerationCompleted and time.time() - t0 < 900:
            adsk.doEvents(); time.sleep(0.2)
        print('SETUP', S.name[:44], 'gen %.0fs' % (time.time() - t0), [(o.name.split('  ')[1], o.isToolpathValid, o.hasWarning) for o in S.allOperations])
        tmpl = [p for p in cam.ncPrograms if p.name.startswith('HUB_')][0]
        for j, tag in enumerate(('T6', 'T2', 'T4')):
            oplist = [o for o in S.allOperations if ('  ' + tag + '  ') in o.name]
            fn = '%02d_%s_%s_%s' % (idx + j, L, tag, NCP[tag][0])
            ex = [p for p in cam.ncPrograms if p.name == fn]
            if ex: p = ex[0]
            else:
                have = [q.operationId for q in cam.ncPrograms]
                tmpl.duplicate(); adsk.doEvents()
                p = [q for q in cam.ncPrograms if q.operationId not in have][0]
            p.operations = oplist
            setp(p, 'nc_program_filename', "'%s'" % fn); setp(p, 'nc_program_name', "'%d'" % (3000 + idx + j))
            setp(p, 'nc_program_comment', "'%s  %s'" % (S.name.split(' - ')[0], NCP[tag][1]))
            setp(p, 'nc_program_output_folder', "'%s'" % OUT); setp(p, 'nc_program_openInEditor', 'false')
            p.name = fn
            ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
            fp = OUT + '/' + fn + '.nc'
            print('  ', fn, ok, os.path.getsize(fp) if os.path.exists(fp) else 'MISSING')
