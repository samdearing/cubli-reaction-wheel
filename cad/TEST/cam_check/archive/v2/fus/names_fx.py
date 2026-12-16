exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/tidy1.py').read())
import os
OUT = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/fusion_post/Hub_fixture'
SETUP = {'FX2': 'FX2  Bottom side up (run first) - plain 2.5 in block (T1)',
         'FX1': 'FX1  Top side up (run second) - block must stick up 0.75 in above the jaws (T2 T3 T4 T5)'}
OPS = [('Start the 4 holes', 'FX2  T1  Drill 0.250 in dia - start the 4 holes slowly, 1.5 deep'),
       ('counterbores - head seat', 'FX2  T1  Drill 0.250 in dia - counterbores, head seat 15.25 below the island top'),
       ('Face 0.5', 'FX1  T2  Face 0.5 to the pad tops'), ('Rough island', 'FX1  T2  Rough island, pad bars and base top'),
       ('Finish flats and walls', 'FX1  T2  Finish flats and walls - pads, island, base top'),
       ('Center drill', 'FX1  T3  Center drill No. 1 0.125 in body - 2.3 deep - 3 pin holes, 4 screw holes'),
       ('Drill No. 31', 'FX1  T4  Drill No. 31 0.120 in dia - pin holes 8.5 deep'),
       ('Drill No. 29', 'FX1  T5  Drill No. 29 0.136 in dia - screw holes into the counterbores')]
PROG = {'01_': ('01_FX2_T1_quarter_drill_counterbores', 'FX2 bottom up - T1 0.250 in drill - counterbores'),
        '02_': ('02_FX1_T2_half_mill_island_and_pads', 'FX1 top up - T2 0.5 in end mill - all milling'),
        '03_': ('03_FX1_T3_center_drill', 'FX1 top up - T3 No. 1 center drill - 7 holes'),
        '04_': ('04_FX1_T4_No31_drill_pin_holes', 'FX1 top up - T4 No. 31 drill 0.120 in - 3 pin holes'),
        '05_': ('05_FX1_T5_No29_drill_screw_holes', 'FX1 top up - T5 No. 29 drill 0.136 in - 4 screw holes')}
def main4():
    d = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith('Hub_Fixture_revB') and top(app.documents.item(i))][-1]
    if not d.isActive: d.activate(); pump(3)
    cam = camof(d)
    for s in cam.setups:
        s.name = SETUP[s.name[:3]]
        for o in s.allOperations:
            hit = [new for key, new in OPS if key in o.name]
            assert len(hit) == 1, (o.name, hit)
            tn = o.tool.parameters.itemByName('tool_number').value.value
            assert ('  T%d  ' % tn) in hit[0], (o.name, tn, hit[0])
            o.name = hit[0]
    for p in cam.ncPrograms:
        fn, c = PROG[p.name[:3]]
        p.parameters.itemByName('nc_program_filename').expression = "'%s'" % fn
        p.parameters.itemByName('nc_program_comment').expression = "'%s'" % c
        p.parameters.itemByName('nc_program_output_folder').expression = "'%s'" % OUT
        p.name = fn
    bad = [o.name for s in cam.setups for o in s.allOperations if not (o.isToolpathValid and o.hasToolpath)]
    assert not bad, bad
    n = 0
    for p in cam.ncPrograms:
        fp = OUT + '/' + p.name + '.nc'
        ok = p.postProcess(adsk.cam.NCProgramPostProcessOptions.create()); n += 1 if ok and os.path.exists(fp) else 0
    print('fixture posted', n, 'of', cam.ncPrograms.count)
    pump(5)
    ok = d.save('Fixture CAM: tools renumbered in order of use (T1 to T5), drill sizes in the operation names'); pump(25)
    print('fixture save', ok, 'MOD' if d.isModified else 'saved', 'v%s/%s' % (d.dataFile.versionNumber, d.dataFile.latestVersionNumber))
    for s in cam.setups:
        print(' S|' + s.name)
        for o in s.allOperations: print('    ' + o.name)
    print([p.name for p in cam.ncPrograms])
