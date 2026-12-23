# Ghidra postScript (Jython): export function list name\taddress -> args[0]
# @category FirmVerdict
import os

out_path = getScriptArgs()[0]
f = open(out_path, 'w')
fm = currentProgram.getFunctionManager()
for func in fm.getFunctions(True):
    f.write('%s\t%s\n' % (func.getName(), func.getEntryPoint()))
f.close()
print('fv_listfuncs: wrote %s' % out_path)
