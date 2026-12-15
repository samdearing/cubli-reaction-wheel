import adsk.core, adsk.fusion, adsk.cam, time, math

TL = adsk.cam.CAMManager.get().libraryManager.toolLibraries
ACIC = 'toollibraryroot://Local/ACIC Fusion 360 Tool Library'
MILL_IN = 'systemlibraryroot://Samples/Milling Tools (Inch)'
HOLE_IN = 'systemlibraryroot://Samples/Hole Making Tools (Inch)'
HOLE_MM = 'systemlibraryroot://Samples/Hole Making Tools (Metric)'
LOG = []


def pv(t, k):
    p = t.parameters.itemByName(k)
    return None if p is None else p.value.value


def lib_tool(url, idx, ttype, dia_mm):
    lib = TL.toolLibraryAtURL(adsk.core.URL.create(url))
    t = lib.item(idx)
    assert pv(t, 'tool_type') == ttype and abs(pv(t, 'tool_diameter') * 10 - dia_mm) < 0.02, (url, idx, pv(t, 'tool_type'), pv(t, 'tool_diameter'))
    return adsk.cam.Tool.createFromJson(t.toJson())


def tset(t, k, expr):
    p = t.parameters.itemByName(k)
    assert p is not None, k
    p.expression = expr


def make_tools():
    T = {}
    t = lib_tool(ACIC, 3, 'flat end mill', 6.35)
    tset(t, 'tool_number', '1'); tset(t, 'tool_comment', "'0.250in 3FL carbide HSAM1 (Tormach 03-0083)'")
    T[1] = t
    t = lib_tool(MILL_IN, 3, 'flat end mill', 3.175)
    tset(t, 'tool_number', '2'); tset(t, 'tool_comment', "'0.125in 3FL carbide stub for Al - check at shop'")
    tset(t, 'tool_fluteLength', '9.525 mm'); tset(t, 'tool_shoulderLength', '9.525 mm'); tset(t, 'tool_bodyLength', '12.7 mm')
    T[2] = t
    t = lib_tool(HOLE_IN, 262, 'spot drill', 6.35)
    tset(t, 'tool_number', '3'); tset(t, 'tool_comment', "'0.250in 90deg spot drill - spots and 0.4 chamfers'")
    T[3] = t
    t = lib_tool(HOLE_MM, 203, 'drill', 2.5)
    tset(t, 'tool_number', '4'); tset(t, 'tool_comment', "'2.5 mm drill (M3 tap drill) - stub if available'")
    tset(t, 'tool_fluteLength', '30 mm'); tset(t, 'tool_shoulderLength', '30 mm'); tset(t, 'tool_bodyLength', '32 mm'); tset(t, 'tool_overallLength', '57 mm')
    T[4] = t
    t = lib_tool(HOLE_MM, 166, 'drill', 3.2)
    tset(t, 'tool_number', '5'); tset(t, 'tool_comment', "'3.2 mm drill (M3 clearance) - #30 ok'")
    tset(t, 'tool_fluteLength', '36 mm'); tset(t, 'tool_shoulderLength', '36 mm'); tset(t, 'tool_bodyLength', '38 mm'); tset(t, 'tool_overallLength', '65 mm')
    T[5] = t
    return T


def setp(obj, name, expr):
    p = obj.parameters.itemByName(name)
    assert p is not None, 'no parameter ' + name
    try:
        p.expression = expr
    except Exception as e:
        ch = None
        try:
            ok, names, vals = p.value.getChoices()
            ch = list(vals)
        except Exception:
            pass
        raise RuntimeError('%s <- %s failed (%s); choices %s' % (name, expr, e, ch))


def feeds(op, rpm, cut, ramp=None, plunge=None):
    setp(op, 'tool_spindleSpeed', '%g rpm' % rpm)
    setp(op, 'tool_feedCutting', '%g mm/min' % cut)
    setp(op, 'tool_feedEntry', '%g mm/min' % cut)
    setp(op, 'tool_feedExit', '%g mm/min' % cut)
    setp(op, 'tool_feedPlunge', '%g mm/min' % (plunge if plunge else cut * 0.3))
    setp(op, 'tool_feedRamp', '%g mm/min' % (ramp if ramp else cut * 0.5))
    setp(op, 'tool_coolant', "'flood'")


def add_op(s, strategy, tool, name):
    oi = s.operations.createInput(strategy)
    oi.tool = tool
    oi.displayName = name
    return s.operations.add(oi)


def face_contours(op, faces, loop, side):
    pval = op.parameters.itemByName('contours').value
    sels = pval.getCurveSelections()
    sels.clear()
    for f in faces:
        fc = sels.createNewFaceContourSelection()
        fc.inputGeometry = [f]
        fc.loopType = loop
        fc.sideType = side
    pval.applyCurveSelections(sels)


def chain_contour(op, edges, reverted=False):
    pval = op.parameters.itemByName('contours').value
    sels = pval.getCurveSelections()
    sels.clear()
    ch = sels.createNewChainSelection()
    ch.inputGeometry = edges
    ch.isReverted = reverted
    pval.applyCurveSelections(sels)


def coll(*items):
    c = adsk.core.ObjectCollection.create()
    for it in items:
        c.add(it)
    return c


def normal(f):
    ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
    return n


def planar(f, nz=None, nx=None):
    if not isinstance(f.geometry, adsk.core.Plane):
        return False
    n = normal(f)
    if nz is not None and abs(n.z - nz) > 1e-6:
        return False
    if nx is not None and abs(n.x - nx) > 1e-6:
        return False
    return True


def zc(f):
    b = f.boundingBox
    return (b.minPoint.z + b.maxPoint.z) / 2 * 10


def generate(cam, target):
    fut = cam.generateToolpath(target)
    t0 = time.time()
    while not fut.isGenerationCompleted and time.time() - t0 < 900:
        adsk.doEvents()
        time.sleep(0.25)
    return time.time() - t0


def run(_context: str):
    app = adsk.core.Application.get()
    doc = app.activeDocument
    assert doc.name.startswith('IMU_Plate_CAM_revB')
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    app.userInterface.workspaces.itemById('CAMEnvironment').activate()
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    while cam.setups.count:
        cam.setups.item(0).deleteMe()
    root = des.rootComponent
    plate = root.occurrences.itemByName('IMU_Plate_revA:1')
    occs = {o.name: o for o in root.occurrences}
    jaws1 = [o for n, o in occs.items() if n.startswith('OP1 vise jaws')][0]
    fixplate = [o for n, o in occs.items() if n.startswith('OP2 fixture plate')][0]
    screws = [o for n, o in occs.items() if n.startswith('OP2 screws')][0]
    jaws2 = [o for n, o in occs.items() if n.startswith('OP2 vise jaws')][0]

    pb = plate.bRepBodies.item(0)
    F = list(pb.faces)
    pad_tops = [f for f in F if planar(f, nz=1) and abs(zc(f) + 7.57) < 0.01]
    plate_top = [f for f in F if planar(f, nz=1) and abs(zc(f) + 10.57) < 0.01]
    plate_under = [f for f in F if planar(f, nz=-1) and abs(zc(f) + 13.07) < 0.01]
    boss_tops = [f for f in F if planar(f, nz=-1) and abs(zc(f) + 15.57) < 0.01]
    tap = [f for f in F if isinstance(f.geometry, adsk.core.Cylinder) and abs(f.geometry.radius * 10 - 1.264) < 0.01]
    clr = [f for f in F if isinstance(f.geometry, adsk.core.Cylinder) and abs(f.geometry.radius * 10 - 1.6) < 0.01]
    side_px = [f for f in F if planar(f, nx=1) and f.boundingBox.minPoint.x * 10 > 12.6]
    print('faces: pad tops %d, plate top %d, plate under %d, boss tops %d, tap %d, clr %d, +X flat %d' % (len(pad_tops), len(plate_top), len(plate_under), len(boss_tops), len(tap), len(clr), len(side_px)))
    assert (len(pad_tops), len(plate_top), len(plate_under), len(boss_tops), len(tap), len(clr), len(side_px)) == (4, 1, 1, 4, 4, 4, 1)
    # window loop on the plate underside: the inner loop that is centred and 14 x 10
    win_edges = None
    for lp in plate_under[0].loops:
        if lp.isOuter:
            continue
        b = lp.edges.item(0).boundingBox
        xs = [e.boundingBox for e in lp.edges]
        xmin = min(bb.minPoint.x for bb in xs) * 10; xmax = max(bb.maxPoint.x for bb in xs) * 10
        ymin = min(bb.minPoint.y for bb in xs) * 10; ymax = max(bb.maxPoint.y for bb in xs) * 10
        if abs(xmax - 7) < 0.01 and abs(xmin + 7) < 0.01 and abs(ymax - 5) < 0.01:
            win_edges = [lp.edges.item(i) for i in range(lp.edges.count)]
    assert win_edges and len(win_edges) == 8, win_edges
    fb = fixplate.bRepBodies.item(0)
    FF = list(fb.faces)
    fix_part_side = [f for f in FF if planar(f, nz=-1) and abs(zc(f) + 7.57) < 0.01]
    fix_px = [f for f in FF if planar(f, nx=1)]
    fix_holes = [f for f in FF if isinstance(f.geometry, adsk.core.Cylinder) and abs(f.geometry.radius * 10 - 1.6) < 0.01]
    assert (len(fix_part_side), len(fix_px), len(fix_holes)) == (1, 1, 4), (len(fix_part_side), len(fix_px), len(fix_holes))

    T = make_tools()

    # ---------------- OP1: board side up, vise ----------------
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    si.models = [plate]
    si.name = 'OP1  Board side up - vise, 5.4 mm grip, stock 1.5 x 1.25 x 0.5 in (T1 T2 T3 T4)'
    s1 = cam.setups.add(si)
    setp(s1, 'wcs_orientation_mode', "'modelOrientation'")
    setp(s1, 'wcs_origin_mode', "'modelPoint'")
    setp(s1, 'wcs_origin_boxPoint', "'top center'")
    setp(s1, 'job_stockMode', "'fixedbox'")
    setp(s1, 'job_stockFixedX', '38.1 mm'); setp(s1, 'job_stockFixedY', '31.75 mm'); setp(s1, 'job_stockFixedZ', '12.7 mm')
    setp(s1, 'job_stockFixedXMode', "'center'"); setp(s1, 'job_stockFixedYMode', "'center'")
    setp(s1, 'job_stockFixedZMode', "'top'"); setp(s1, 'job_stockFixedZOffset', '0.3 mm')
    setp(s1, 'radialFixtureClearanceSetup', '0.5 mm'); setp(s1, 'axialFixtureClearanceSetup', '0.5 mm')
    setp(s1, 'job_programName', "'1001'"); setp(s1, 'job_programComment', "'IMU plate OP1 board side'")
    s1.fixtureEnabled = True
    s1.fixtures = coll(jaws1)

    op = add_op(s1, 'face', T[1], 'T1  Face pad tops (0.3 mm)')
    feeds(op, 7000, 900)
    setp(op, 'stepover', '3.8 mm')

    op = add_op(s1, 'adaptive', T[1], 'T1  Rough - pads, plate top, window, outside down to h=2.0')
    feeds(op, 7500, 1300, ramp=400, plunge=250)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'optimalLoad', '0.8 mm'); setp(op, 'maximumStepdown', '3.0 mm')
    setp(op, 'flatAreaMachining', 'true')
    if op.parameters.itemByName('machineShallowAreas'): setp(op, 'machineShallowAreas', 'false')
    setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0.1 mm')
    setp(op, 'bottomHeight_mode', "'from surface top'"); setp(op, 'bottomHeight_offset', '-6.0 mm')
    setp(op, 'helicalRampDiameter', '3.0 mm'); setp(op, 'minimumRampDiameter', '1.0 mm')
    setp(op, 'tolerance', '0.02 mm')

    op = add_op(s1, 'horizontal', T[1], 'T1  Finish flats - plate top and pad tops')
    feeds(op, 7500, 760)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'maximumStepover', '2.5 mm')
    setp(op, 'useStockToLeave', 'true'); setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0 mm')

    op = add_op(s1, 'contour2d', T[1], 'T1  Finish outline walls to h=2.0')
    feeds(op, 7500, 760)
    face_contours(op, plate_under, adsk.cam.LoopTypes.OnlyOutsideLoops, adsk.cam.SideTypes.AlwaysOutsideSideType)
    setp(op, 'bottomHeight_mode', "'from contour'"); setp(op, 'bottomHeight_offset', '-0.5 mm')

    op = add_op(s1, 'contour2d', T[1], 'T1  Semi-finish pads from outside - 0.15 left')
    feeds(op, 7500, 760)
    face_contours(op, pad_tops, adsk.cam.LoopTypes.OnlyOutsideLoops, adsk.cam.SideTypes.AlwaysOutsideSideType)
    setp(op, 'bottomHeight_mode', "'from contour'"); setp(op, 'bottomHeight_offset', '-3.0 mm')
    setp(op, 'useStockToLeave', 'true'); setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0 mm')

    op = add_op(s1, 'contour2d', T[2], 'T2  Finish pads incl. head-clearance notches')
    feeds(op, 7500, 350)
    face_contours(op, pad_tops, adsk.cam.LoopTypes.OnlyOutsideLoops, adsk.cam.SideTypes.AlwaysOutsideSideType)
    setp(op, 'bottomHeight_mode', "'from contour'"); setp(op, 'bottomHeight_offset', '-3.0 mm')
    setp(op, 'doMultipleFinishingPasses', 'true'); setp(op, 'numberOfFinishingStepovers', '2'); setp(op, 'finishingStepover', '0.1 mm')

    op = add_op(s1, 'contour2d', T[2], 'T2  Finish window incl. R2.5 corners')
    feeds(op, 7500, 350)
    chain_contour(op, win_edges)
    setp(op, 'bottomHeight_mode', "'from contour'"); setp(op, 'bottomHeight_offset', '-0.5 mm')
    setp(op, 'doMultipleFinishingPasses', 'true'); setp(op, 'numberOfFinishingStepovers', '2'); setp(op, 'finishingStepover', '0.15 mm')

    op = add_op(s1, 'drill', T[3], 'T3  Spot and 0.4 chamfer - M3 tap holes on the pad tops')
    feeds(op, 3000, 150, plunge=150)
    op.parameters.itemByName('holeFaces').value.value = tap
    setp(op, 'bottomHeight_mode', "'to chamfer width'")

    op = add_op(s1, 'drill', T[4], 'T4  Drill 2.5 for M3x0.5 - full dia to h=0, hand tap after OP1')
    feeds(op, 5500, 275, plunge=275)
    op.parameters.itemByName('holeFaces').value.value = tap
    setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.0 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'")
    setp(op, 'drillTipThroughBottom', 'true'); setp(op, 'breakThroughDepth', '2.5 mm')


    # ---------------- OP2: hub side up, bolted to fixture ----------------
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    si.models = [plate]
    si.name = 'OP2  Hub side up - bolted to fixture plate, 4x M3x10 from below (T1 T2 T3 T5)'
    s2 = cam.setups.add(si)
    setp(s2, 'wcs_orientation_mode', "'axesZX'")
    s2.parameters.itemByName('wcs_orientation_axisZ').value.value = [pad_tops[0]]
    setp(s2, 'wcs_orientation_flipZ', 'true')
    s2.parameters.itemByName('wcs_orientation_axisX').value.value = [side_px[0]]
    setp(s2, 'wcs_orientation_flipX', 'false')
    setp(s2, 'wcs_origin_mode', "'modelPoint'")
    setp(s2, 'wcs_origin_boxPoint', "'top center'")
    setp(s2, 'job_stockMode', "'previoussetup'")
    setp(s2, 'radialFixtureClearanceSetup', '0.5 mm'); setp(s2, 'axialFixtureClearanceSetup', '0.5 mm')
    setp(s2, 'job_programName', "'1002'"); setp(s2, 'job_programComment', "'IMU plate OP2 hub side'")
    s2.fixtureEnabled = True
    s2.fixtures = coll(fixplate, jaws2)

    op = add_op(s2, 'adaptive', T[1], 'T1  Rough - face off slab, clear around bosses to the floor')
    feeds(op, 7500, 1300, ramp=400, plunge=250)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'optimalLoad', '0.8 mm'); setp(op, 'maximumStepdown', '3.5 mm')
    setp(op, 'flatAreaMachining', 'true')
    if op.parameters.itemByName('machineShallowAreas'): setp(op, 'machineShallowAreas', 'false')
    setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0.1 mm')
    setp(op, 'bottomHeight_mode', "'from surface top'"); setp(op, 'bottomHeight_offset', '-2.5 mm')
    setp(op, 'tolerance', '0.02 mm')

    op = add_op(s2, 'horizontal', T[1], 'T1  Finish flats - boss faces and floor')
    feeds(op, 7500, 760)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'maximumStepover', '2.5 mm')
    setp(op, 'useStockToLeave', 'true'); setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0 mm')

    op = add_op(s2, 'adaptive', T[2], 'T2  Rest rough between boss pairs (4 mm gaps)')
    feeds(op, 7500, 500, ramp=200, plunge=100)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'useRestMachining', 'true'); setp(op, 'restMaterialSource', "'previousOperations'")
    setp(op, 'optimalLoad', '0.25 mm'); setp(op, 'maximumStepdown', '2.6 mm')
    setp(op, 'flatAreaMachining', 'true')
    if op.parameters.itemByName('machineShallowAreas'): setp(op, 'machineShallowAreas', 'false')
    setp(op, 'stockToLeave', '0.08 mm'); setp(op, 'verticalStockToLeave', '0.05 mm')
    setp(op, 'bottomHeight_mode', "'from surface top'"); setp(op, 'bottomHeight_offset', '-2.5 mm')
    setp(op, 'helicalRampDiameter', '1.5 mm'); setp(op, 'minimumRampDiameter', '0.5 mm')
    setp(op, 'tolerance', '0.01 mm')

    op = add_op(s2, 'contour2d', T[2], 'T2  Finish bosses and the floor ring around them')
    feeds(op, 7500, 350)
    face_contours(op, boss_tops, adsk.cam.LoopTypes.OnlyOutsideLoops, adsk.cam.SideTypes.AlwaysOutsideSideType)
    setp(op, 'bottomHeight_mode', "'from contour'"); setp(op, 'bottomHeight_offset', '-2.5 mm')
    setp(op, 'doMultipleFinishingPasses', 'true'); setp(op, 'numberOfFinishingStepovers', '2'); setp(op, 'finishingStepover', '0.1 mm')

    op = add_op(s2, 'drill', T[3], 'T3  Spot and 0.4 chamfer - hub-screw holes on the boss faces')
    feeds(op, 3000, 150, plunge=150)
    op.parameters.itemByName('holeFaces').value.value = clr
    setp(op, 'bottomHeight_mode', "'to chamfer width'")

    op = add_op(s2, 'drill', T[5], 'T5  Drill 3.2 hub-screw holes through from the boss side')
    feeds(op, 4500, 270, plunge=270)
    op.parameters.itemByName('holeFaces').value.value = clr
    setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.3 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'")
    setp(op, 'drillTipThroughBottom', 'true'); setp(op, 'breakThroughDepth', '0.5 mm')

    # ---------------- FIX: fixture plate holes ----------------
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
    si.models = [fixplate]
    si.name = 'FIX  Fixture plate 2 x 2 x 0.25 in - 4 holes (or drill them on the manual mill)'
    s3 = cam.setups.add(si)
    setp(s3, 'wcs_orientation_mode', "'axesZX'")
    s3.parameters.itemByName('wcs_orientation_axisZ').value.value = [fix_part_side[0]]
    setp(s3, 'wcs_orientation_flipZ', 'false')
    s3.parameters.itemByName('wcs_orientation_axisX').value.value = [fix_px[0]]
    setp(s3, 'wcs_orientation_flipX', 'false')
    setp(s3, 'wcs_origin_mode', "'modelPoint'")
    setp(s3, 'wcs_origin_boxPoint', "'top center'")
    setp(s3, 'job_stockMode', "'fixedbox'")
    setp(s3, 'job_stockFixedX', '50.8 mm'); setp(s3, 'job_stockFixedY', '50.8 mm'); setp(s3, 'job_stockFixedZ', '6.35 mm')
    setp(s3, 'job_stockFixedXMode', "'center'"); setp(s3, 'job_stockFixedYMode', "'center'")
    setp(s3, 'job_stockFixedZMode', "'top'"); setp(s3, 'job_stockFixedZOffset', '0 mm')
    setp(s3, 'job_programName', "'1003'"); setp(s3, 'job_programComment', "'IMU plate fixture holes'")
    op = add_op(s3, 'drill', T[5], 'T5  Drill 4x 3.2 through on the 0.8 in square')
    feeds(op, 4500, 270, plunge=270)
    op.parameters.itemByName('holeFaces').value.value = fix_holes
    setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.3 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'")
    setp(op, 'drillTipThroughBottom', 'true'); setp(op, 'breakThroughDepth', '1.0 mm')

    for s in (s1, s2, s3):
        w = s.workCoordinateSystem
        print(s.name, '| WCS', [round(v, 3) for v in w.asArray()])
    print('setups created; generating...')
    gt = generate(cam, cam.setups)
    print('generated in %.0f s' % gt)
    tot = 0
    for s in (s1, s2, s3):
        print(s.name)
        for i in range(s.operations.count):
            o = s.operations.item(i)
            mt = cam.getMachiningTime(o, 1.0, 2794.0, 10.0).machiningTime / 60.0
            tot += mt
            msg = (' ERROR: ' + o.error if o.hasError else '') + (' WARN: ' + o.warning if o.hasWarning else '')
            print('   %-62s %s %5.2f min%s' % (o.name, 'ok' if o.hasToolpath else 'NO PATH', mt, msg))
    print('total %.1f min' % tot)

    import os, shutil
    OUT = r'C:\Users\Samue\Desktop\cubli-reaction-wheel\cad\TEST\cam_check\IMU_plate_revB'
    SRC = os.path.join(os.path.expanduser('~'), 'Documents', 'Fusion 360', 'NC Programs')
    pl = adsk.cam.CAMManager.get().libraryManager.postLibrary
    q = pl.createQuery(adsk.cam.LibraryLocations.Fusion360LibraryLocation)
    q.vendor = 'Tormach'
    post = [c for c in q.execute() if c.description == 'Tormach PathPilot'][0]
    while cam.ncPrograms.count:
        cam.ncPrograms.item(0).deleteMe()
    for s, nm in ((s1, 'IMU_OP1_board_side'), (s2, 'IMU_OP2_hub_side'), (s3, 'IMU_FIX_fixture_plate')):
        ni = cam.ncPrograms.createInput()
        ni.displayName = nm
        p = ni.parameters
        p.itemByName('nc_program_filename').value.value = nm
        p.itemByName('nc_program_openInEditor').value.value = False
        ni.operations = [s]
        prog = cam.ncPrograms.add(ni)
        prog.postConfiguration = post
        prog.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        shutil.copy2(os.path.join(SRC, nm + '.nc'), os.path.join(OUT, nm + '.nc'))
        print('posted', nm, os.path.getsize(os.path.join(OUT, nm + '.nc')))
    print('saved', doc.save('CAM rev B iteration'))
