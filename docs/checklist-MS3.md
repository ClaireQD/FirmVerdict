# MS3 Acceptance Checklist: CM3 Semantics and Location (Weeks 2–3, in parallel with MS2)

- [ ] advisory-analyst: `advisory/spec.yaml` completed for 3 CVEs, fields complete and sources traceable
- [ ] CVEs without a diff correctly output `fallback: true`
- [ ] nvd_client.py fetch/show/refs works (including cache hits)
- [ ] binary-locator: `targets.yaml` completed for 3 CVEs
- [ ] Function offsets in targets.yaml cross-checked against Ghidra and confirmed to actually exist
- [ ] spec.input_schema manually verified against public PoCs for 3 cases, all consistent
- [ ] Negative case: binary-locator correctly outputs `already_patched: true` or targets=[] with a rationale
- [ ] All four Ghidra headless wrapper commands (analyze/decompile/search/listfuncs) each run successfully once

Pass criteria: targets.yaml can directly guide request construction (MS4 needs no further interface-format guessing).
