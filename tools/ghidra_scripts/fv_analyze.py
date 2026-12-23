# Ghidra postScript (Jython): summary after analysis completes
# @category FirmVerdict
fm = currentProgram.getFunctionManager()
print('fv_analyze: %s | functions=%d' % (currentProgram.getName(), fm.getFunctionCount()))
