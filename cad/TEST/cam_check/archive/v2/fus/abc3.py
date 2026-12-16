import adsk.core, adsk.fusion, adsk.cam, time, os
app = adsk.core.Application.get()
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/Hub/'
BAND = {'A': (-1.0, -2.75), 'B': (-12.72, -14.47), 'C': (-12.97, -14.72)}
LET = globals().get('LET', 'ABC')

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

def main():
    doc = app.activeDocument
    assert doc.name.startswith('Motor_Hub_CAM'), doc.name
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    first = True
    for L in LET:
        S = [s for s in cam.setups if s.name.startswith(L + ' ')][0]
        for o in [o for o in S.allOperations if 'Clear the recess' in o.name]:
            o.deleteMe()
        t2fin, d5 = [o for o in S.allOperations if '  T2  ' in o.name]
        T2 = t2fin.tool
        oi = S.operations.createInput('pocket_clearing'); oi.tool = T2
        oi.displayName = L + '  T2  Clear the recess between the lands'
        op = S.operations.add(oi)
        if first:
            P = op.parameters
            print({P.item(i).name: P.item(i).expression[:28] for i in range(P.count) if any(k in P.item(i).name for k in ('tepover', 'useRest', 'defineStock', 'rampType', 'rampAngle', 'elicalRampDiameter', 'StockToLeave', 'useStock', 'retractionPolicy', 'flatArea', 'fineStepdown', 'direction', 'smooth'))})
            first = False
        feeds(op, 4500, 350, 150, 300)
        setp(op, 'topHeight_mode', "'from wcs'"); setp(op, 'topHeight_offset', '%g mm' % BAND[L][0])
        setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % BAND[L][1])
        setp(op, 'maximumStepdown', '1 mm')
        for n in ('maximumStepover', 'stepover'):
            p = op.parameters.itemByName(n)
            if p is not None: p.expression = '1.5 mm'
        setp(op, 'useStockToLeave', 'true'); setp(op, 'stockToLeave', '0 mm'); setp(op, 'verticalStockToLeave', '0 mm')
        p = op.parameters.itemByName('defineStockBy')
        if p is not None: p.expression = "'rest'"
        else: setp(op, 'useRestMachining', 'true')
        setp(op, 'restMaterialSource', "'previousOperations'")
        p = op.parameters.itemByName('retractionPolicy')
        if p is not None: p.expression = "'minimum'"
        op.moveBefore(t2fin)
        setp(t2fin, 'restMaterialSource', "'previousOperations'")
        t2fin.name = L + '  T2  Finish what the half inch cannot reach - land walls, slots, corners'
        f = cam.generateToolpath(S)
        t0 = time.time()
        while not f.isGenerationCompleted and time.time() - t0 < 600:
            adsk.doEvents(); time.sleep(0.2)
        p = [q for q in cam.ncPrograms if q.name[3:7] == L + '_T2'][0]
        p.operations = [op, t2fin, d5]
        ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        print(L, 'gen %.0fs' % (time.time() - t0), [(o.name.split('  ')[1], o.strategy[:6], o.isToolpathValid, o.hasWarning) for o in S.allOperations], ok, os.path.getsize(OUT + p.name + '.nc'))
