exec(open('C:/Users/Samue/Desktop/cubli-reaction-wheel/cad/TEST/cam_check/v2/fus/common.py').read())
def main():
    d, cam = act(globals().get('DOC', 'Hub_Fixture_revB'))
    print('==', d.name, 'modified' if d.isModified else 'saved', 'active' if d.isActive else 'NOT ACTIVE')
    for s in cam.setups:
        print(' S|' + s.name)
        for o in s.allOperations:
            t = o.tool
            print('   O|%s || T%s c=%s | valid=%s warn=%s' % (o.name, t.parameters.itemByName('tool_number').value.value, t.parameters.itemByName('tool_comment').value.value, o.isToolpathValid, o.hasWarning))
    for p in cam.ncPrograms:
        print(' P|%s | %s | %s | %s' % (p.name, p.parameters.itemByName('nc_program_filename').value.value, p.parameters.itemByName('nc_program_name').value.value, p.parameters.itemByName('nc_program_comment').value.value))
