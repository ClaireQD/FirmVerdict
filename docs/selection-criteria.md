# MVP Case Selection Criteria

Record the selection rationale for each case in docs/ADR-0001.md.

## Hard criteria (all must be met to be selected as a positive case)
1. **Target firmware is in the FirmAE tested-images list** — minimizes environment risk (FirmAE repo `tests/`)
2. **A public PoC exists on exploit-db / GitHub** — provides ground truth (the reference answer for iron rule 2)
3. **Triggered via an HTTP/CGI interface** — an order of magnitude simpler than private protocols, suitable for the MVP direct-write strategy
4. **CVE description is clear down to function/parameter level** (a patch diff is even better) — gives CM3 semantic extraction a concrete anchor

## Must include 1 negative case (meets criteria 1–3, plus one of the following)
- The vendor has shipped a patch and the target firmware version postdates it (expected "not affected")
- CPE matches, but the vulnerable function was compiled out of the binary (expected "not affected", requires compile-level evidence)
- Or: known risk that the firmware fails to boot (expected "undetermined(env)")

## Candidate directions (ranked by richness of FirmAE community reproduction records)
| Direction | Representative CVEs | Type | Notes |
|---|---|---|---|
| Zyxel NAS | CVE-2020-9054 | Command injection | Public PoC available, CGI interface |
| D-Link | Historical DCS-series injection family | Command injection | Many FirmAE test cases |
| Netgear CGI | Multiple | Stack overflow / injection | Same as above |
| Ruckus | CVE-2021-35395 | Pre-auth RCE | Somewhat more complex, treat as stretch |
