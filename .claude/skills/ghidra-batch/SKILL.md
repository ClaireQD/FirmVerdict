---
name: ghidra-batch
description: Operations manual for Ghidra headless batch analysis: bulk decompilation, function search, export. The primary tool of binary-locator.
---

# Ghidra Headless Operations Manual

## Environment conventions (inside container)
- Ghidra: `/opt/ghidra` (entry point `/opt/ghidra/support/analyzeHeadless`)
- Project area: `/raid5/file/ghidra_projects/` (one project per case; reuse to avoid re-analysis)
- Custom scripts: `/raid5/file/firmverdict/tools/ghidra_scripts/`

## Prefer the wrapper
Do not hand-write long analyzeHeadless commands; use:
```bash
python tools/ghidra_headless.py analyze  --binary <elf> --project <name>   # full analysis
python tools/ghidra_headless.py decompile --binary <elf> --function <name> --out <file.c>
python tools/ghidra_headless.py search   --binary <elf> --string "..."     # locate functions by string reference
python tools/ghidra_headless.py listfuncs --binary <elf> --out funcs.txt
```

## Typical workflow (binary-locator)
1. `listfuncs` to get the function list → grep for candidate function names (from patch.diff)
2. `search --string "<error message / format string>"` to find functions referencing it
3. `decompile` to export candidate functions' decompilation → human/LLM confirms the sink
4. Repeat 1–3 on the fixed binary; `python tools/diff_funcs.py --old a --new b` compares automatically

## Notes
- First analysis of a large binary can take 10+ minutes: run in background, redirect output under the case's analysis/
- For MIPS/ARM firmware, run `file` first to confirm the architecture; Ghidra auto-detects ELF, no manual specification needed
- Project files are large; ghidra_projects/ is in .gitignore — do not commit
