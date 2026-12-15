"""Hub fixture rev B: new design doc from STEP, its own CAM (FX1 top, FX2 bottom), and placement into Motor_Hub_CAM for D/E/F.
Run through Fusion with exec: main({'step': 'doc'|'place'|'cam', ...})"""
import adsk.core, adsk.fusion, adsk.cam, os, json

IMP = r'C:\Users\Samue\Desktop\cubli-reaction-wheel\cad\TEST\fusion_import'
FIX_NAME = 'Hub_Fixture_revB'
FRAMES = {'D': ((1, 0, 0), (0, -1, 0), (0, 0, -1), (0, 0, 21.32)),
          'E': ((0, -1, 0), (0, 0, 1), (-1, 0, 0), (21.32, 0, 0)),
          'F': ((0, 0, 1), (1, 0, 0), (0, 1, 0), (0, -21.32, 0))}


def V(v):
    return adsk.core.Vector3D.create(*v)


def P(x, y, z):
    return adsk.core.Point3D.create(x / 10.0, y / 10.0, z / 10.0)


def motor_hub_folder(app):
    proj = None
    for i in range(app.data.dataProjects.count):
        p = app.data.dataProjects.item(i)
        if p.name == 'Cubli Project':
            proj = p
    assert proj is not None
    for i in range(proj.rootFolder.dataFolders.count):
        f = proj.rootFolder.dataFolders.item(i)
        if f.name == 'Motor Hub':
            return f
    raise RuntimeError('no Motor Hub folder')


def make_doc(app):
    folder = motor_hub_folder(app)
    for i in range(folder.dataFiles.count):
        if folder.dataFiles.item(i).name == FIX_NAME:
            print('exists already:', FIX_NAME)
            return
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    des.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    root = des.rootComponent
    im = app.importManager
    for fn in ('Hub_Fixture_revB.step', 'Hub_Fixture_revB_pins.step'):
        im.importToTarget(im.createSTEPImportOptions(os.path.join(IMP, fn)), root)
    names = []
    for o in root.occurrences:
        for b in o.bRepBodies:
            names.append((o.name, b.name, round(b.volume * 1000, 1)))
    for b in root.bRepBodies:
        names.append(('root', b.name, round(b.volume * 1000, 1)))
    print('imported', names)
    doc.saveAs(FIX_NAME, folder, 'Hub fixture rev B: pad bars at Y +-9.5, M3x20 SHCS from below in 6.5 counterbores (head seat 15.25 below the island top), '
               '3 pin holes 3.0 x 8.5 (two locating pins in the motor holes, one orientation pin at X -10 in the connector slot). '
               'Frame: Z0 = island top = land tops of the mounted plate; same frame as hub CAM setups D, E, F.', '')
    print('saved', FIX_NAME)


def place(app):
    cam_doc = [d for d in app.documents if d.name.startswith('Motor_Hub_CAM')][0]
    cam_doc.activate()
    des = adsk.fusion.Design.cast(cam_doc.products.itemByProductType('DesignProductType'))
    root = des.rootComponent
    folder = motor_hub_folder(app)
    df = [folder.dataFiles.item(i) for i in range(folder.dataFiles.count) if folder.dataFiles.item(i).name == FIX_NAME][0]
    have = [o for o in root.occurrences if o.name.startswith(FIX_NAME)]
    if len(have) >= 3:
        print('already placed', [o.name for o in have])
        return
    for k in 'DEF':
        X, Y, Z, O = FRAMES[k]
        m = adsk.core.Matrix3D.create()
        m.setWithCoordinateSystem(P(*O), V(X), V(Y), V(Z))
        occ = root.occurrences.addByInsert(df, m, True)
        occ.isLightBulbOn = False
        print('placed', occ.name, 'for setup', k)


def main(ctl):
    app = adsk.core.Application.get()
    if ctl.get('step') == 'doc':
        make_doc(app)
    if ctl.get('step') == 'place':
        place(app)
    if ctl.get('step') == 'cam':
        fixture_cam(app, ctl)


# ------------------------------------------------------------------ fixture CAM (in the Hub_Fixture_revB document)
def _hub_lib():
    hc_path = r'C:\Users\Samue\Desktop\cubli-reaction-wheel\cad\TEST\cam_check\scripts\hub_cam.py'
    g = {'__name__': 'hubcam_lib'}
    exec(compile(open(hc_path, encoding='utf-8').read(), hc_path, 'exec'), g)
    return g


def _fixture_doc(app):
    docs = [d for d in app.documents if d.name.startswith(FIX_NAME)]
    if docs:
        return docs[0]
    folder = motor_hub_folder(app)
    df = [folder.dataFiles.item(i) for i in range(folder.dataFiles.count) if folder.dataFiles.item(i).name == FIX_NAME][0]
    return app.documents.open(df, True)


def fixture_cam(app, ctl):
    g = _hub_lib()
    setp, setsel, add_op, feeds, lib_tool, tset, lengths = (g[n] for n in ('setp', 'setsel', 'add_op', 'feeds', 'lib_tool', 'tset', 'lengths'))
    doc = _fixture_doc(app)
    doc.activate()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    app.userInterface.workspaces.itemById('CAMEnvironment').activate()
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    if ctl.get('build'):
        build_fixture_cam(g, des, cam)
    S = {}
    for i in range(cam.setups.count):
        s = cam.setups.item(i)
        S[s.name[2]] = s          # 'FX1 ...' -> '1'
    if ctl.get('generate'):
        cam.generateAllToolpaths(False)
        print('generation started')
        return
    if ctl.get('status'):
        busy = [s.operations.item(i).name for s in S.values() for i in range(s.operations.count)
                if s.operations.item(i).isGenerating or not s.operations.item(i).isToolpathValid]
        if busy:
            print('busy', busy)
            return
        for s in S.values():
            print(s.name, [round(v, 3) for v in s.workCoordinateSystem.asArray()[:12]])
        g['report'](cam, S, sorted(S))
    if ctl.get('post'):
        g['NCNAME'] = {'1': 'HUB_FIX_1_top', '2': 'HUB_FIX_2_bottom'}
        g['post'](cam, S, sorted(S))
    if ctl.get('save'):
        print('saved', doc.save(ctl['save']))


def build_fixture_cam(g, des, cam):
    setp, setsel, add_op, feeds, lib_tool, tset, lengths = (g[n] for n in ('setp', 'setsel', 'add_op', 'feeds', 'lib_tool', 'tset', 'lengths'))
    root = des.rootComponent
    occs = list(root.occurrences)
    body_occ = [o for o in occs if any(abs(b.volume * 1000 - 113922.9) < 5 for b in o.bRepBodies)]
    assert body_occ, [(o.name, [round(b.volume * 1000, 1) for b in o.bRepBodies]) for o in occs]
    fx = body_occ[0]
    fb = [b for b in fx.bRepBodies if abs(b.volume * 1000 - 113922.9) < 5][0]
    cyl = lambda r: [f for f in fb.faces if isinstance(f.geometry, adsk.core.Cylinder) and abs(f.geometry.radius * 10 - r) < 0.005]
    pin_holes = cyl(1.5); screw = cyl(1.7); cbore = cyl(3.25)
    print('holes: pins %d, 3.4 %d, 6.5 %d' % (len(pin_holes), len(screw), len(cbore)))
    assert (len(pin_holes), len(screw), len(cbore)) == (3, 4, 4)
    bottom = [f for f in fb.faces if isinstance(f.geometry, adsk.core.Plane) and abs(f.boundingBox.maxPoint.z * 10 + 39.4) < 0.01][0]
    side_px = [f for f in fb.faces if isinstance(f.geometry, adsk.core.Plane) and abs(f.boundingBox.minPoint.x * 10 - 31.75) < 0.01][0]
    T = {}
    T[1] = g['make_tools']()[1]
    t = lib_tool(g['HOLE_IN'], 262, 'spot drill', 6.35); tset(t, 'tool_number', '3'); tset(t, 'tool_comment', "'0.250in 90deg spot drill'"); T[3] = t
    t = lib_tool(g['HOLE_MM'], 18, 'drill', 3.0); tset(t, 'tool_number', '9'); tset(t, 'tool_comment', "'3.0 mm jobber drill - pin holes'"); lengths(t, 33, 33, 35, 61); T[9] = t
    t = lib_tool(g['HOLE_MM'], 180, 'drill', 3.4); tset(t, 'tool_number', '10'); tset(t, 'tool_comment', "'3.4 mm jobber drill - M3 clearance'"); lengths(t, 39, 39, 41, 70); T[10] = t
    t = lib_tool(g['HOLE_MM'], 252, 'drill', 6.5); tset(t, 'tool_number', '11'); tset(t, 'tool_comment', "'6.5 mm jobber drill - counterbores'"); lengths(t, 63, 63, 65, 101); T[11] = t
    while cam.setups.count:
        cam.setups.item(0).deleteMe()
    # FX1 top side up: stock 2.5 x 2.5 in, faced to 41.65 tall (0.5 above the pad tops), origin on the stock top centre
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models = [fx]
    si.name = 'FX1  Top side up - vise on the base sides, block faced to 41.65 tall (T1 T3 T9 T10)'
    s1 = cam.setups.add(si)
    setp(s1, 'wcs_orientation_mode', "'modelOrientation'")
    setp(s1, 'job_stockMode', "'fixedbox'")
    setp(s1, 'job_stockFixedX', '63.5 mm'); setp(s1, 'job_stockFixedY', '63.5 mm'); setp(s1, 'job_stockFixedZ', '41.65 mm')
    setp(s1, 'job_stockFixedXMode', "'center'"); setp(s1, 'job_stockFixedYMode', "'center'")
    setp(s1, 'job_stockFixedZMode', "'top'"); setp(s1, 'job_stockFixedZOffset', '0.5 mm')
    setp(s1, 'wcs_origin_mode', "'stockPoint'"); setp(s1, 'wcs_origin_boxPoint', "'top center'")
    setp(s1, 'job_programName', "'2010'"); setp(s1, 'job_programComment', "'Hub fixture rev B top'")
    op = add_op(s1, 'face', T[1], 'FX1  T1  Face 0.5 to the pad tops'); feeds(op, 7000, 900); setp(op, 'stepover', '3.8 mm')
    op = add_op(s1, 'adaptive', T[1], 'FX1  T1  Rough island, pad bars and base top')
    feeds(op, 7500, 1300, ramp=400, plunge=250)
    setp(op, 'boundaryMode', "'none'"); setp(op, 'optimalLoad', '0.8 mm'); setp(op, 'maximumStepdown', '8 mm')
    setp(op, 'flatAreaMachining', 'true')
    if op.parameters.itemByName('machineShallowAreas'): setp(op, 'machineShallowAreas', 'false')
    setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0.1 mm')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '-16.25 mm')
    op = add_op(s1, 'horizontal', T[1], 'FX1  T1  Finish flats - pads, island top, base top'); feeds(op, 7500, 760)
    setp(op, 'boundaryMode', "'none'"); setp(op, 'maximumStepover', '2.5 mm')
    setp(op, 'useStockToLeave', 'true'); setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0 mm')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '-16.25 mm')
    op = add_op(s1, 'contour3d', T[1], 'FX1  T1  Finish walls - island and pad bars'); feeds(op, 7500, 760)
    setp(op, 'boundaryMode', "'bounding-box'"); setp(op, 'boundaryContainment', "'outside'")
    setp(op, 'maximumStepdown', '1.0 mm'); setp(op, 'useStockToLeave', 'false')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '-16.25 mm')
    op = add_op(s1, 'drill', T[3], 'FX1  T3  Spot - 3 pin holes, 4 screw holes'); feeds(op, 3000, 150, plunge=150)
    setsel(op, 'holeFaces', pin_holes + screw); setp(op, 'bottomHeight_mode', "'to chamfer width'"); setp(op, 'toChamferWidth', '0.2 mm')
    op = add_op(s1, 'drill', T[9], 'FX1  T9  Drill 3.0 x 8.5 pin holes'); feeds(op, 5000, 250, plunge=250)
    setsel(op, 'holeFaces', pin_holes); setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.0 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'")
    op = add_op(s1, 'drill', T[10], 'FX1  T10  Drill 3.4 screw holes into the counterbores'); feeds(op, 4500, 270, plunge=270)
    setsel(op, 'holeFaces', screw); setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.5 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'"); setp(op, 'drillTipThroughBottom', 'true'); setp(op, 'breakThroughDepth', '1.0 mm')
    # FX2 bottom side up: base ledge on parallels either side of the island, origin on the bottom face centre
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models = [fx]
    si.name = 'FX2  Bottom up - base ledge on 0.75 in parallels, vise on the base sides (T3 T11)'
    s2 = cam.setups.add(si)
    setp(s2, 'job_stockMode', "'previoussetup'")
    setp(s2, 'wcs_orientation_mode', "'axesZX'")
    setsel(s2, 'wcs_orientation_axisZ', [bottom]); setp(s2, 'wcs_orientation_flipZ', 'false')
    setsel(s2, 'wcs_orientation_axisX', [side_px]); setp(s2, 'wcs_orientation_flipX', 'false')
    setp(s2, 'wcs_origin_mode', "'modelPoint'"); setp(s2, 'wcs_origin_boxPoint', "'top center'")
    setp(s2, 'job_programName', "'2011'"); setp(s2, 'job_programComment', "'Hub fixture rev B bottom'")
    op = add_op(s2, 'drill', T[3], 'FX2  T3  Spot - 4 counterbores'); feeds(op, 3000, 150, plunge=150)
    setsel(op, 'holeFaces', cbore); setp(op, 'bottomHeight_mode', "'to chamfer width'"); setp(op, 'toChamferWidth', '0.2 mm')
    # full 6.5 diameter 0.3 short of the modelled seat: the drill-point cone then meets a 5.5 SHCS head edge at the seat (15.25 below the island top)
    op = add_op(s2, 'drill', T[11], 'FX2  T11  Drill 6.5 counterbores - head seat 15.25 below the island top'); feeds(op, 3500, 280, plunge=280)
    setsel(op, 'holeFaces', cbore); setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '2.0 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'"); setp(op, 'drillTipThroughBottom', 'true'); setp(op, 'breakThroughDepth', '0 mm')
    setp(op, 'bottomHeight_offset', '0.3 mm')
    for s in (s1, s2):
        print(s.name, [round(v, 3) for v in s.workCoordinateSystem.asArray()[:12]])
