import adsk.core, adsk.fusion, adsk.cam
app = adsk.core.Application.get()
def act(prefix):
    for i in range(app.documents.count):
        d = app.documents.item(i)
        if d.name.startswith(prefix):
            if app.activeDocument.name != d.name: d.activate()
            return d
    raise Exception('doc not open: ' + prefix)
def main():
    for prefix in globals().get('DOCS', ['Hub_Fixture_revB', 'Motor_Hub_CAM']):
        doc = act(prefix)
        cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
        print('==', doc.name, 'modified' if doc.isModified else 'saved')
        for s in cam.setups:
            print(' S|' + s.name)
            for o in s.allOperations:
                t = o.tool
                tc = t.parameters.itemByName('tool_comment').value.value if t.parameters.itemByName('tool_comment') else ''
                td = t.parameters.itemByName('tool_description').value.value if t.parameters.itemByName('tool_description') else ''
                print('   O|%s || T%s c=%s d=%s' % (o.name, t.parameters.itemByName('tool_number').value.value, tc, td))
        for p in cam.ncPrograms:
            c = p.parameters.itemByName('nc_program_comment').value.value
            print(' P|%s | %s | %s | %s' % (p.name, p.parameters.itemByName('nc_program_filename').value.value, p.parameters.itemByName('nc_program_name').value.value, c))
