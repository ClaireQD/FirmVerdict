# Ghidra postScript (Jython): decompile the given function -> args[1]
# @category FirmVerdict
from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor

func_name = getScriptArgs()[0]
out_path = getScriptArgs()[1]

fm = currentProgram.getFunctionManager()
func = None
for f in fm.getFunctions(True):
    if f.getName() == func_name:
        func = f
        break
if func is None:
    print('fv_decompile: function not found: %s' % func_name)
else:
    di = DecompInterface()
    di.openProgram(currentProgram)
    res = di.decompileFunction(func, 120, ConsoleTaskMonitor())
    with open(out_path, 'w') as fh:
        if res.decompileCompleted():
            fh.write(res.getDecompiledFunction().getC())
        else:
            fh.write('// decompile failed: %s\n' % res.getErrorMessage())
    print('fv_decompile: %s -> %s' % (func_name, out_path))
