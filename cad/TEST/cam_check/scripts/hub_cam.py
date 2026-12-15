"""Motor hub rev F - CAM generator for Motor_Hub_CAM (Fusion).  Run through run_hub.py (exec).

Setups (tool numbers are the same in every setup):
  A  +Z outside, vise          T1 T2 T3 T4 T5
  B  +X outside, vise          T1 T2 T3 T4 T5
  C  -Y outside, vise          T1 T2 T3 T4 T5
  D  +Z plate on fixture       T6 T7 T8   (interior rough, +Z inner face, Lz Uz EAR seats)
  E  +X plate on fixture       T7 T8      (+X inner face, Lx Ux seats)
  F  -Y plate on fixture       T7 T8      (-Y inner face, Ly Uy seats)
Body coordinates of the hub occurrence are identity (mm in comments; Fusion API works in cm).
"""
import adsk.core, adsk.fusion, adsk.cam, time, math, os, shutil, json

TL = adsk.cam.CAMManager.get().libraryManager.toolLibraries
ACIC = 'toollibraryroot://Local/ACIC Fusion 360 Tool Library'
MILL_IN = 'systemlibraryroot://Samples/Milling Tools (Inch)'
HOLE_IN = 'systemlibraryroot://Samples/Hole Making Tools (Inch)'
HOLE_MM = 'systemlibraryroot://Samples/Hole Making Tools (Metric)'
OUTDIR = r'C:\Users\Samue\Desktop\cubli-reaction-wheel\cad\TEST\cam_check\hub'
NCSRC = os.path.join(os.path.expanduser('~'), 'Documents', 'Fusion 360', 'NC Programs')

XI, XO, LT = 15.57, 19.57, 21.32            # inner face, outer face, land tops (mm from the hub centre)
RB = 4.7625                                   # 3/8 ball radius = seat radius
SEAT = {'Lz': (-25.0, 12.5, 15.31), 'Uz': (9.5, 24.0, 15.31), 'EAR': (25.0, -25.0, 15.31),
        'Lx': (15.31, 8.5, -21.0), 'Ux': (15.31, -7.5, -22.0),
        'Ly': (-21.0, -15.31, -15.0), 'Uy': (-21.5, -15.31, 6.5)}
RELIEF = {'Lz': ((-25.0, 12.5, 12.01), (-22.167, 7.786, 12.01)), 'Uz': ((9.5, 24.0, 12.01), (4.737, 21.249, 12.01)),
          'Lx': ((12.01, 8.5, -21.0), (12.01, 3.88, -18.015)), 'Ux': ((12.01, -7.5, -22.0), (12.01, -2.785, -19.168)),
          'Ly': ((-21.0, -12.01, -15.0), (-17.586, -12.01, -10.688)), 'Uy': ((-21.5, -12.01, 6.5), (-18.677, -12.01, 1.78))}
NRM = {'z': (0, 0, 1), 'x': (1, 0, 0), 'y': (0, -1, 0)}
PLATE_SEATS = {'z': ['Lz', 'Uz', 'EAR'], 'x': ['Lx', 'Ux'], 'y': ['Ly', 'Uy']}

NAMES = {
    'A': 'A  +Z outside - vise on block Y faces, block on vise floor (T1 T2 T3 T4 T5)',
    'B': 'B  +X outside - fixed jaw on +Z land tops, block -X face down (T1 T2 T3 T4 T5)',
    'C': 'C  -Y outside - fixed jaw on +Z land tops, block +Y face down (T1 T2 T3 T4 T5)',
    'D': 'D  +Z plate on fixture - interior rough, +Z inner face, Lz Uz EAR seats (T6 T7 T8)',
    'E': 'E  +X plate on fixture - +X inner face, Lx Ux seats (T7 T8)',
    'F': 'F  -Y plate on fixture - -Y inner face, Ly Uy seats (T7 T8)'}
NCNAME = {'A': 'HUB_A_plusZ_outside', 'B': 'HUB_B_plusX_outside', 'C': 'HUB_C_minusY_outside',
          'D': 'HUB_D_fixture_plusZ_plate', 'E': 'HUB_E_fixture_plusX_plate', 'F': 'HUB_F_fixture_minusY_plate'}
PROG = {'A': '2001', 'B': '2002', 'C': '2003', 'D': '2004', 'E': '2005', 'F': '2006'}
ORDER = 'ABCDEF'


def P(x, y, z):
    return adsk.core.Point3D.create(x / 10.0, y / 10.0, z / 10.0)


def pv(t, k):
    p = t.parameters.itemByName(k)
    return None if p is None else p.value.value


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


def setsel(obj, name, items):
    p = obj.parameters.itemByName(name)
    assert p is not None, 'no parameter ' + name
    p.value.value = items


def coll(*items):
    c = adsk.core.ObjectCollection.create()
    for it in items:
        c.add(it)
    return c


# ------------------------------------------------------------------ tools
def lib_tool(url, idx, ttype, dia_mm):
    lib = TL.toolLibraryAtURL(adsk.core.URL.create(url))
    t = lib.item(idx)
    assert pv(t, 'tool_type') == ttype and abs(pv(t, 'tool_diameter') * 10 - dia_mm) < 0.02, (url, idx, pv(t, 'tool_type'), pv(t, 'tool_diameter'))
    return adsk.cam.Tool.createFromJson(t.toJson())


def tset(t, k, expr):
    p = t.parameters.itemByName(k)
    assert p is not None, k
    p.expression = expr


def lengths(t, flute, shoulder, body, oal):
    tset(t, 'tool_fluteLength', '%g mm' % flute)
    tset(t, 'tool_shoulderLength', '%g mm' % shoulder)
    tset(t, 'tool_bodyLength', '%g mm' % body)
    tset(t, 'tool_overallLength', '%g mm' % oal)


def make_tools():
    T = {}
    t = lib_tool(ACIC, 3, 'flat end mill', 6.35)
    tset(t, 'tool_number', '1'); tset(t, 'tool_comment', "'0.250in 3FL carbide 0.75in LOC (Tormach 03-0083) - stickout 25 mm'")
    T[1] = t
    t = lib_tool(MILL_IN, 3, 'flat end mill', 3.175)
    tset(t, 'tool_number', '2'); tset(t, 'tool_comment', "'0.125in 3FL carbide 0.375in LOC - stickout 20 mm'")
    lengths(t, 9.525, 9.525, 12.7, 38.1)
    T[2] = t
    t = lib_tool(HOLE_IN, 262, 'spot drill', 6.35)
    tset(t, 'tool_number', '3'); tset(t, 'tool_comment', "'0.250in 90deg spot drill - spots and 0.3 chamfers'")
    T[3] = t
    t = lib_tool(HOLE_MM, 203, 'drill', 2.5)
    tset(t, 'tool_number', '4'); tset(t, 'tool_comment', "'2.5 mm jobber drill (M3 tap drill, 40 ok)'")
    lengths(t, 30, 30, 32, 57)
    T[4] = t
    t = lib_tool(HOLE_MM, 63, 'drill', 3.1)
    tset(t, 'tool_number', '5'); tset(t, 'tool_comment', "'3.1 mm jobber drill (motor screw clearance, 31 or 0.125in ok)'")
    lengths(t, 36, 36, 38, 65)
    T[5] = t
    t = lib_tool(ACIC, 7, 'bull nose end mill', 12.7)
    tset(t, 'tool_number', '6'); tset(t, 'tool_comment', "'0.500in 3FL carbide 1.25in LOC 3in OAL - stickout 42 mm'")
    T[6] = t
    t = lib_tool(MILL_IN, 58, 'flat end mill', 9.525)
    tset(t, 'tool_number', '7'); tset(t, 'tool_comment', "'0.375in 3FL carbide LONG 2in LOC 4in OAL - stickout 52 mm'")
    lengths(t, 50.8, 50.8, 60, 101.6)
    T[7] = t
    t = lib_tool(MILL_IN, 9, 'ball end mill', 9.525)
    tset(t, 'tool_number', '8'); tset(t, 'tool_comment', "'0.375in ball carbide LONG 4in OAL - stickout 52 mm'")
    lengths(t, 28.6, 28.6, 60, 101.6)
    T[8] = t
    return T


def feeds(op, rpm, cut, ramp=None, plunge=None):
    setp(op, 'tool_spindleSpeed', '%g rpm' % rpm)
    setp(op, 'tool_feedCutting', '%g mm/min' % cut)
    setp(op, 'tool_feedEntry', '%g mm/min' % cut)
    setp(op, 'tool_feedExit', '%g mm/min' % cut)
    setp(op, 'tool_feedPlunge', '%g mm/min' % (plunge if plunge else cut * 0.3))
    setp(op, 'tool_feedRamp', '%g mm/min' % (ramp if ramp else cut * 0.5))
    setp(op, 'tool_coolant', "'flood'")


def rest_from_tool(op, dia):
    """rest material = what a flat end mill of this diameter cannot reach (geometric, no stock simulation)"""
    setp(op, 'useRestMachining', 'true')
    setp(op, 'restMaterialSource', "'tool'")
    for k, v in (('restMaterialCutterDiameter', '%g mm' % dia), ('restMaterialCornerRadius', '0 mm')):
        if op.parameters.itemByName(k) is not None:
            setp(op, k, v)


def add_op(s, strategy, tool, name):
    oi = s.operations.createInput(strategy)
    oi.tool = tool
    oi.displayName = name
    return s.operations.add(oi)


def chain(op, pname, edges, reverted=False):
    pval = op.parameters.itemByName(pname).value
    sels = pval.getCurveSelections()
    sels.clear()
    ch = sels.createNewChainSelection()
    ch.inputGeometry = edges
    ch.isReverted = reverted
    pval.applyCurveSelections(sels)


def generate(cam, target):
    fut = cam.generateToolpath(target)
    t0 = time.time()
    while not fut.isGenerationCompleted and time.time() - t0 < 1500:
        adsk.doEvents()
        time.sleep(0.25)
    return time.time() - t0


# ------------------------------------------------------------------ geometry helpers
class Faces:
    def __init__(self, body):
        self.planes = []
        self.cyls = []
        for f in body.faces:
            g = f.geometry
            if isinstance(g, adsk.core.Plane):
                ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
                self.planes.append((f, (n.x, n.y, n.z)))
            elif isinstance(g, adsk.core.Cylinder):
                self.cyls.append((f, g))

    @staticmethod
    def centre(f, ax):
        b = f.boundingBox
        return ((b.minPoint.x + b.maxPoint.x) / 2, (b.minPoint.y + b.maxPoint.y) / 2, (b.minPoint.z + b.maxPoint.z) / 2)[ax] * 10

    def plane(self, nrm, level, biggest=False):
        ax = [i for i in range(3) if nrm[i] != 0][0]
        res = [f for f, n in self.planes if all(abs(n[i] - nrm[i]) < 1e-6 for i in range(3)) and abs(self.centre(f, ax) - level) < 0.01]
        assert res, ('no plane', nrm, level)
        if biggest:
            return max(res, key=lambda f: f.area)
        return res

    def holes(self, ax, radius):
        res = [f for f, g in self.cyls if abs(abs((g.axis.x, g.axis.y, g.axis.z)[ax]) - 1) < 1e-6 and abs(g.radius * 10 - radius) < 0.005
               and 15.0 < abs(self.centre(f, ax)) < 22.0]
        return res


def ensure_component(root, name, boxes, design):
    for o in root.occurrences:
        if o.component.name == name:
            return o
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    tbm = adsk.fusion.TemporaryBRepManager.get()
    parametric = design.designType == adsk.fusion.DesignTypes.ParametricDesignType
    bf = None
    if parametric:
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
    for (x0, x1, y0, y1, z0, z1) in boxes:
        c = P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        ob = adsk.core.OrientedBoundingBox3D.create(c, adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
                                                     (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10)
        b = tbm.createBox(ob)
        if parametric:
            comp.bRepBodies.add(b, bf)
        else:
            comp.bRepBodies.add(b)
    if parametric:
        bf.finishEdit()
    occ.isLightBulbOn = False
    return occ


def ensure_sketch(root, name):
    for sk in root.sketches:
        if sk.name == name:
            return sk, False
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = name
    return sk, True


def geometry(root, design):
    """WCS origin points, seat points, relief lines, E boundary, vise jaws.  Created once, found afterwards."""
    G = {}
    sk, new = ensure_sketch(root, 'HUB CAM - WCS origins')
    want = {'B': (XO, 0, LT), 'C': (XO, -XO, LT), 'D': (0, 0, LT), 'E': (LT, 0, 0), 'F': (0, -LT, 0)}
    if new:
        for k, p in want.items():
            sk.sketchPoints.add(P(*p))
    pts = list(sk.sketchPoints)
    for k, p in want.items():
        m = [q for q in pts if abs(q.worldGeometry.x * 10 - p[0]) < 1e-4 and abs(q.worldGeometry.y * 10 - p[1]) < 1e-4 and abs(q.worldGeometry.z * 10 - p[2]) < 1e-4]
        assert m, ('origin point', k)
        G['origin_' + k] = m[0]
    # seat plunge points on the inner faces and relief lines at the ball-tip height
    sk, new = ensure_sketch(root, 'HUB CAM - ball seats and reliefs')
    tips = {}
    for nm, S in SEAT.items():
        pl = [k for k, v in PLATE_SEATS.items() if nm in v][0]
        n = NRM[pl]
        ax = [i for i in range(3) if n[i] != 0][0]
        top = list(S); top[ax] = n[ax] * XI                     # on the inner face
        tips[nm] = top
    lines = {}
    for nm, (p0, p1) in RELIEF.items():
        pl = [k for k, v in PLATE_SEATS.items() if nm in v][0]
        n = NRM[pl]
        a = [p0[i] + RB * n[i] for i in range(3)]               # ball tip = centre + R along the plate normal (towards the plate)
        b = [p1[i] + RB * n[i] for i in range(3)]
        lines[nm] = (a, b)
    if new:
        for nm, top in tips.items():
            sk.sketchPoints.add(P(*top))
        for nm, (a, b) in lines.items():
            sk.sketchCurves.sketchLines.addByTwoPoints(P(*a), P(*b))
    pts = list(sk.sketchPoints)
    for nm, top in tips.items():
        m = [q for q in pts if abs(q.worldGeometry.x * 10 - top[0]) < 1e-4 and abs(q.worldGeometry.y * 10 - top[1]) < 1e-4 and abs(q.worldGeometry.z * 10 - top[2]) < 1e-4]
        assert m, ('seat point', nm)
        G['seat_' + nm] = m[0]
    for nm, (a, b) in lines.items():
        m = []
        for ln in sk.sketchCurves.sketchLines:
            s0, e0 = ln.startSketchPoint.worldGeometry, ln.endSketchPoint.worldGeometry
            if abs(s0.x * 10 - a[0]) < 1e-4 and abs(s0.y * 10 - a[1]) < 1e-4 and abs(s0.z * 10 - a[2]) < 1e-4 and abs(e0.x * 10 - b[0]) < 1e-4:
                m.append(ln)
        assert len(m) == 1, ('relief line', nm, len(m))
        G['relief_' + nm] = m[0]
    # E floor finish boundary: keep T7 0.32 mm off the -Y inner face (F finishes that wall later)
    sk, new = ensure_sketch(root, 'HUB CAM - E floor boundary')
    yb = -XI + 0.32
    corners = [(XI, yb, -45), (XI, 45, -45), (XI, 45, 45), (XI, yb, 45)]
    if new:
        for i in range(4):
            sk.sketchCurves.sketchLines.addByTwoPoints(P(*corners[i]), P(*corners[(i + 1) % 4]))
    G['E_boundary'] = list(sk.sketchCurves.sketchLines)
    assert len(G['E_boundary']) == 4
    # vise jaws for the outside setups (block on the vise floor, 38.1 mm (1.5 in) jaws, 101.6 mm wide)
    stock_x0, stock_x1, stock_y, stock_z0 = -34.54, 34.04, 34.29, -33.56
    jtopA = stock_z0 + 38.1
    G['jaws_A'] = ensure_component(root, 'A vise jaws (grip the block Y faces)', [
        (-51.05, 50.55, stock_y, stock_y + 20, jtopA - 38.1, jtopA),
        (-51.05, 50.55, -stock_y - 20, -stock_y, jtopA - 38.1, jtopA)], design)
    jtopB = stock_x0 + 38.1
    G['jaws_B'] = ensure_component(root, 'B vise jaws (fixed jaw on the +Z land tops)', [
        (jtopB - 38.1, jtopB, -50.8, 50.8, LT, LT + 20),
        (jtopB - 38.1, jtopB, -50.8, 50.8, stock_z0 - 20, stock_z0)], design)
    jtopC = stock_y - 38.1                       # C: +Y face of the block on the vise floor, tool from -Y
    G['jaws_C'] = ensure_component(root, 'C vise jaws (fixed jaw on the +Z land tops)', [
        (-50.8, 50.8, jtopC, jtopC + 38.1, LT, LT + 20),
        (-50.8, 50.8, jtopC, jtopC + 38.1, stock_z0 - 20, stock_z0)], design)
    return G


# ------------------------------------------------------------------ setups
def make_setups(cam, hub, F, G, fixtures):
    while cam.setups.count:
        cam.setups.item(0).deleteMe()
    S = {}
    for k in ORDER:
        si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation)
        si.models = [hub]
        si.name = NAMES[k]
        s = cam.setups.add(si)
        S[k] = s
        setp(s, 'job_programName', "'%s'" % PROG[k])
        setp(s, 'job_programComment', "'Cubli hub rev F setup %s'" % k)
        setp(s, 'radialFixtureClearanceSetup', '0.5 mm'); setp(s, 'axialFixtureClearanceSetup', '0.5 mm')
        if k == 'A':
            setp(s, 'wcs_orientation_mode', "'modelOrientation'")
            setp(s, 'job_stockMode', "'fixedbox'")
            setp(s, 'job_stockFixedX', '68.58 mm'); setp(s, 'job_stockFixedY', '68.58 mm'); setp(s, 'job_stockFixedZ', '55.88 mm')
            setp(s, 'job_stockFixedXMode', "'center'"); setp(s, 'job_stockFixedYMode', "'center'")
            setp(s, 'job_stockFixedZMode', "'top'"); setp(s, 'job_stockFixedZOffset', '1 mm')
            setp(s, 'wcs_origin_mode', "'stockPoint'")
            setp(s, 'wcs_origin_boxPoint', "'top center'")
        else:
            setp(s, 'job_stockMode', "'previoussetup'")
            setp(s, 'wcs_orientation_mode', "'axesZX'")
            zx = {'B': (F.plane((1, 0, 0), XO, True), False, F.plane((0, 1, 0), 17.5, True), False),
                  'C': (F.plane((0, -1, 0), -XO, True), False, F.plane((1, 0, 0), XO, True), False),
                  'D': (F.plane((0, 0, -1), XI, True), False, F.plane((1, 0, 0), XO, True), False),
                  'E': (F.plane((-1, 0, 0), XI, True), False, F.plane((0, -1, 0), -XO, True), False),
                  'F': (F.plane((0, 1, 0), -XI, True), False, F.plane((0, 0, 1), XO, True), False)}[k]
            setsel(s, 'wcs_orientation_axisZ', [zx[0]]); setp(s, 'wcs_orientation_flipZ', 'true' if zx[1] else 'false')
            setsel(s, 'wcs_orientation_axisX', [zx[2]]); setp(s, 'wcs_orientation_flipX', 'true' if zx[3] else 'false')
            setp(s, 'wcs_origin_mode', "'point'")
            setsel(s, 'wcs_origin_point', [G['origin_' + k]])
        s.fixtureEnabled = True
        if k in 'ABC':
            s.fixtures = coll(G['jaws_' + k])
        else:
            s.fixtures = coll(fixtures[k])
    return S


# ------------------------------------------------------------------ outside setups A B C
def outside_ops(s, T, F, plate):
    """plate 'z' | 'x' | 'y'.  WCS Z of the outer face: A -1.0 (origin on the stock top), B/C 0.0 (origin on the outer face)."""
    zo = -1.0 - 1.75 if plate == 'z' else 0.0          # Z of the outer face in this setup
    zbot = zo - 5.0                                     # 1 mm below the inner face
    ax = {'z': 2, 'x': 0, 'y': 1}[plate]

    op = add_op(s, 'adaptive', T[1], 'T1  Rough to 1 mm below the inner face')
    feeds(op, 7500, 1300, ramp=400, plunge=250)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'optimalLoad', '0.8 mm'); setp(op, 'maximumStepdown', '9.5 mm')
    setp(op, 'flatAreaMachining', 'true')
    if op.parameters.itemByName('machineShallowAreas'): setp(op, 'machineShallowAreas', 'false')
    setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0.1 mm')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % zbot)
    setp(op, 'helicalRampDiameter', '3.0 mm'); setp(op, 'minimumRampDiameter', '1.0 mm')
    setp(op, 'tolerance', '0.02 mm')

    op = add_op(s, 'horizontal', T[1], 'T1  Finish flats - land tops and outer face')
    feeds(op, 7500, 760)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'maximumStepover', '2.5 mm')
    setp(op, 'useStockToLeave', 'true'); setp(op, 'stockToLeave', '0.15 mm'); setp(op, 'verticalStockToLeave', '0 mm')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % zbot)

    op = add_op(s, 'contour3d', T[1], 'T1  Finish walls - outline, lands')
    feeds(op, 7500, 760)
    setp(op, 'boundaryMode', "'bounding-box'"); setp(op, 'boundaryContainment', "'outside'")
    setp(op, 'maximumStepdown', '1.0 mm')
    setp(op, 'useStockToLeave', 'false')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % zbot)
    setp(op, 'tolerance', '0.01 mm')

    op = add_op(s, 'contour3d', T[2], 'T2  Rest - slots, R1.7 land corners, R2 corners (where the 1-4 in cannot reach)')
    feeds(op, 7500, 350, ramp=200, plunge=100)
    setp(op, 'rampType', "'plunge'")
    setp(op, 'boundaryMode', "'bounding-box'"); setp(op, 'boundaryContainment', "'outside'")
    rest_from_tool(op, 6.35)
    setp(op, 'maximumStepdown', '0.5 mm')
    setp(op, 'useStockToLeave', 'false')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % zbot)
    setp(op, 'tolerance', '0.01 mm')

    m3 = F.holes(ax, 1.264)
    mot = F.holes(ax, 1.55)
    assert len(m3) == 4 and len(mot) == 4, (plate, len(m3), len(mot))
    op = add_op(s, 'drill', T[3], 'T3  Spot and 0.3 chamfer - 4 motor holes, 4 M3 holes')
    feeds(op, 3000, 150, plunge=150)
    setsel(op, 'holeFaces', m3 + mot)
    setp(op, 'bottomHeight_mode', "'to chamfer width'")
    setp(op, 'toChamferWidth', '0.3 mm')

    op = add_op(s, 'drill', T[4], 'T4  Drill 2.5 for M3 - 4 mm past the inner face, tap M3 before unclamping')
    feeds(op, 5500, 275, plunge=275)
    setsel(op, 'holeFaces', m3)
    setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.0 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'")
    setp(op, 'drillTipThroughBottom', 'true'); setp(op, 'breakThroughDepth', '4.0 mm')

    op = add_op(s, 'drill', T[5], 'T5  Drill 3.1 motor holes - 1.5 mm past the inner face')
    feeds(op, 4500, 270, plunge=270)
    setsel(op, 'holeFaces', mot)
    setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.3 mm')
    setp(op, 'bottomHeight_mode', "'from hole bottom'")
    setp(op, 'drillTipThroughBottom', 'true'); setp(op, 'breakThroughDepth', '1.5 mm')


# ------------------------------------------------------------------ fixture setups D E F
def inside_ops(s, T, G, F, k):
    floor = LT - XI                                     # Z of the inner face in the fixture WCS (5.75)
    if k == 'D':
        op = add_op(s, 'adaptive', T[6], 'T6  Rough interior - upper levels (to Z 24)')
        feeds(op, 6000, 1300, ramp=400, plunge=200)
        setp(op, 'boundaryMode', "'none'")
        setp(op, 'optimalLoad', '1.2 mm'); setp(op, 'maximumStepdown', '15.5 mm')
        setp(op, 'flatAreaMachining', 'false')
        if op.parameters.itemByName('machineShallowAreas'): setp(op, 'machineShallowAreas', 'false')
        setp(op, 'stockToLeave', '0.5 mm'); setp(op, 'verticalStockToLeave', '0.3 mm')
        setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '24 mm')
        setp(op, 'helicalRampDiameter', '6.0 mm'); setp(op, 'minimumRampDiameter', '2.0 mm')
        setp(op, 'tolerance', '0.05 mm')

        op = add_op(s, 'adaptive', T[7], 'T7  Rough interior - lower levels to the +Z inner face')
        feeds(op, 6500, 1000, ramp=300, plunge=150)
        setp(op, 'boundaryMode', "'none'")
        setp(op, 'useRestMachining', 'true'); setp(op, 'restMaterialSource', "'previousOperations'")
        setp(op, 'optimalLoad', '0.9 mm'); setp(op, 'maximumStepdown', '9.0 mm')
        setp(op, 'flatAreaMachining', 'true')
        if op.parameters.itemByName('machineShallowAreas'): setp(op, 'machineShallowAreas', 'false')
        setp(op, 'stockToLeave', '0.12 mm'); setp(op, 'verticalStockToLeave', '0.1 mm')
        setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % floor)
        setp(op, 'helicalRampDiameter', '5.0 mm'); setp(op, 'minimumRampDiameter', '2.0 mm')
        setp(op, 'tolerance', '0.03 mm')
    label = {'D': '+Z', 'E': '+X', 'F': '-Y'}[k]
    # flat finish right up to the walls (2 in LOC: no shank above the flutes along any wall), plunge entry so the
    # small corners between the motor holes and the walls are not skipped
    op = add_op(s, 'horizontal', T[7], 'T7  Finish the %s inner face - right up to the walls' % label)
    feeds(op, 6500, 650, ramp=300, plunge=150)
    setp(op, 'boundaryMode', "'none'")
    setp(op, 'maximumStepover', '5.0 mm')
    setp(op, 'useStockToLeave', 'true'); setp(op, 'stockToLeave', '0 mm'); setp(op, 'verticalStockToLeave', '0 mm')
    setp(op, 'rampType', "'plunge'")
    setp(op, 'topHeight_mode', "'from wcs'"); setp(op, 'topHeight_offset', '%g mm' % (floor + 0.05))
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % (floor - 0.05))

    names = PLATE_SEATS[{'D': 'z', 'E': 'x', 'F': 'y'}[k]]
    op = add_op(s, 'drill', T[8], 'T8  Ball seats %s - plunge to centre depth' % ' '.join(names))
    feeds(op, 5000, 100, plunge=100)
    setp(op, 'holeMode', "'selection-points'")
    setsel(op, 'holePoints', [G['seat_' + n] for n in names])
    setp(op, 'cycleType', "'deep-drilling'"); setp(op, 'peckingDepth', '1.0 mm')
    setp(op, 'bottomHeight_mode', "'from wcs'"); setp(op, 'bottomHeight_offset', '%g mm' % (LT - (XI - 0.26 + RB)))
    rl = [n for n in names if n in RELIEF]
    for n in rl:
        op = add_op(s, 'trace', T[8], 'T8  Shank relief %s - 1.2 deep, 5.5 long' % n)
        feeds(op, 5000, 300, plunge=100)
        chain(op, 'curves', [G['relief_' + n]])
        setp(op, 'axialOffset', '0 mm')
        setp(op, 'feedHeight_mode', "'from wcs'"); setp(op, 'feedHeight_offset', '%g mm' % (floor + 3.0))


def report(cam, S, keys):
    tot = 0
    for k in keys:
        s = S[k]
        print(s.name)
        for i in range(s.operations.count):
            o = s.operations.item(i)
            mt = cam.getMachiningTime(o, 1.0, 2794.0, 10.0).machiningTime / 60.0 if o.hasToolpath else 0
            tot += mt
            msg = (' ERROR: ' + o.error if o.hasError else '') + (' WARN: ' + o.warning if o.hasWarning else '')
            print('   %-70s %s %6.2f min%s' % (o.name, 'ok' if o.hasToolpath else 'NO PATH', mt, msg))
    print('total %.1f min' % tot)


def post(cam, S, keys):
    os.makedirs(OUTDIR, exist_ok=True)
    pl = adsk.cam.CAMManager.get().libraryManager.postLibrary
    q = pl.createQuery(adsk.cam.LibraryLocations.Fusion360LibraryLocation)
    q.vendor = 'Tormach'
    postc = [c for c in q.execute() if c.description == 'Tormach PathPilot'][0]
    for k in keys:
        nm = NCNAME[k]
        for i in range(cam.ncPrograms.count - 1, -1, -1):
            if cam.ncPrograms.item(i).name == nm:
                cam.ncPrograms.item(i).deleteMe()
        ni = cam.ncPrograms.createInput()
        ni.displayName = nm
        p = ni.parameters
        p.itemByName('nc_program_filename').value.value = nm
        p.itemByName('nc_program_openInEditor').value.value = False
        ni.operations = [S[k]]
        prog = cam.ncPrograms.add(ni)
        prog.postConfiguration = postc
        prog.postProcess(adsk.cam.NCProgramPostProcessOptions.create())
        shutil.copy2(os.path.join(NCSRC, nm + '.nc'), os.path.join(OUTDIR, nm + '.nc'))
        print('posted', nm, os.path.getsize(os.path.join(OUTDIR, nm + '.nc')))


def main(ctl):
    app = adsk.core.Application.get()
    doc = app.activeDocument
    assert doc.name.startswith('Motor_Hub_CAM'), doc.name
    des = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType'))
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    root = des.rootComponent
    hub = root.occurrences.itemByName('Motor_Hub_revF:1')
    F = Faces(hub.bRepBodies.item(0))
    G = geometry(root, des)
    fixtures = {'D': root.occurrences.itemByName('Hub_Fixture:1'), 'E': root.occurrences.itemByName('Hub_Fixture:2'),
                'F': root.occurrences.itemByName('Hub_Fixture:3')}
    revb = [o for o in root.occurrences if o.name.startswith('Hub_Fixture_revB')]
    if len(revb) >= 3:
        for o in revb:
            zc = o.transform2.getAsCoordinateSystem()[3]
            key = {(0, 0, -1): 'D', (-1, 0, 0): 'E', (0, 1, 0): 'F'}.get((round(zc.x), round(zc.y), round(zc.z)))
            if key:
                fixtures[key] = o
        print('fixtures:', {k: v.name for k, v in fixtures.items()})
    T = make_tools()
    if ctl.get('rebuild_setups'):
        S = make_setups(cam, hub, F, G, fixtures)
    else:
        S = {}
        for k in ORDER:
            m = [s for s in cam.setups if s.name.startswith(k + '  ')]
            assert len(m) == 1, k
            S[k] = m[0]
    if ctl.get('refresh_fixtures'):
        for k in 'DEF':
            S[k].fixtures = coll(fixtures[k])
    for k in ctl.get('build', []):
        s = S[k]
        while s.operations.count:
            s.operations.item(0).deleteMe()
        if k in 'ABC':
            outside_ops(s, T, F, {'A': 'z', 'B': 'x', 'C': 'y'}[k])
        else:
            inside_ops(s, T, G, F, k)
        print('built', k, s.operations.count, 'ops')
    for k in ORDER:
        print(k, 'WCS', [round(v, 3) for v in S[k].workCoordinateSystem.asArray()[:12]])
    if ctl.get('generate'):
        coll_ = adsk.core.ObjectCollection.create()
        for k in ctl['generate']:
            for i in range(S[k].operations.count):
                coll_.add(S[k].operations.item(i))
        cam.generateToolpath(coll_)
        print('generation started for', ctl['generate'], '- poll with status')
    if ctl.get('status'):
        busy = 0
        for k in ctl['status']:
            for i in range(S[k].operations.count):
                o = S[k].operations.item(i)
                if o.isGenerating or not o.hasToolpath:
                    busy += 1
        print('ops still generating or without toolpath:', busy)
        report(cam, S, ctl['status'])
    if ctl.get('post'):
        post(cam, S, ctl['post'])
    if ctl.get('save'):
        print('saved', doc.save(ctl['save']))
