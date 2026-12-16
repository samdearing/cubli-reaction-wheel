import adsk.core, adsk.fusion, adsk.cam
app = adsk.core.Application.get()
KEYS = ['optimalLoad', 'maximumStepdown', 'fineStepdown', 'retractionPolicy', 'stayDownLevel', 'maximumStayDownDistance', 'stayDownDistance', 'liftHeight', 'noEngagementFeedrate',
        'allowRapidRetract', 'safeDistance', 'retractHeight_value', 'clearanceHeight_value', 'topHeight_value', 'bottomHeight_value', 'useRestMachining', 'restMaterialSource',
        'stockToLeave', 'verticalStockToLeave', 'highFeedrateMode', 'highFeedrate', 'tolerance', 'useSlotClearing', 'minimumCuttingRadius', 'machineCavities', 'direction', 'flatAreaMachining']
def main():
    doc = app.activeDocument
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType('CAMProductType'))
    L = globals().get('LET', 'D'); W = globals().get('WHICH', 'adaptive'); DUMP = globals().get('DUMP', '')
    S = [s for s in cam.setups if s.name.startswith(L + ' ')][0]
    for o in S.allOperations:
        if o.strategy != W: continue
        out = []
        for k in KEYS:
            p = o.parameters.itemByName(k)
            if p is not None: out.append('%s=%s' % (k, p.expression))
        print(o.name[:40], '|', '; '.join(out))
        if DUMP:
            names = [o.parameters.item(i).name for i in range(o.parameters.count)]
            print('   ', [n for n in names if any(d in n.lower() for d in DUMP.split(','))])
