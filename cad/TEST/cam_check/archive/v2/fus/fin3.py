exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/common.py').read())
BASE = 'C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/'
SIDE = {'A': 'A  plus Z outside', 'B': 'B  plus X outside', 'C': 'C  minus Y outside', 'D': 'D  plus Z plate on the fixture', 'E': 'E  plus X plate on the fixture', 'F': 'F  minus Y plate on the fixture'}
def main():
    sub = globals().get('SUB', 'final2')
    d, cam = act('Motor_Hub_CAM')
    for p in cam.ncPrograms:
        c = p.parameters.itemByName('nc_program_comment').value.value
        L = p.name[3]
        desc = c.split('  ')[-1]
        setp(p, 'nc_program_comment', "'%s - %s'" % (SIDE[L], desc))
    out = BASE + sub + '/Hub'
    if not os.path.isdir(out): os.makedirs(out)
    res = post(cam, [p.name for p in cam.ncPrograms], out)
    print('hub posted', len(res), all(r[1] for r in res), sum(r[2] for r in res))
    print('  ', [p.parameters.itemByName('nc_program_comment').value.value for p in cam.ncPrograms][::5])
    d2, cam2 = act('Hub_Fixture_revB')
    out = BASE + sub + '/Hub_fixture'
    if not os.path.isdir(out): os.makedirs(out)
    res = post(cam2, [p.name for p in cam2.ncPrograms], out)
    print('fixture posted', len(res), all(r[1] for r in res), sum(r[2] for r in res))
