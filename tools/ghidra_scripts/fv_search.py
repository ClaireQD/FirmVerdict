# Ghidra postScript (Jython): search a string and output functions referencing it -> stdout
# -*- coding: utf-8 -*-
# @category FirmVerdict
from ghidra.program.model.data import StringDataType

target = getScriptArgs()[0]
listing = currentProgram.getListing()
ref_mgr = currentProgram.getReferenceManager()
fm = currentProgram.getFunctionManager()

found = 0
for di in listing.getDefinedData(True):
    val = di.getValue()
    if val is None:
        continue
    try:
        s = str(val)
    except Exception:
        continue
    if target in s:
        found += 1
        print('DATA @ %s: %s' % (di.getAddress(), s[:120]))
        for ref in ref_mgr.getReferencesTo(di.getAddress()):
            func = fm.getFunctionContaining(ref.getFromAddress())
            if func is not None:
                print('  REFERENCED BY: %s @ %s (from %s)' % (func.getName(), func.getEntryPoint(), ref.getFromAddress()))
print('fv_search: %d hits for %r' % (found, target))
