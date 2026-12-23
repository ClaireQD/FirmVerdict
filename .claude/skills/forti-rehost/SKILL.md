---
name: forti-rehost
description: Complete recipe for FortiGate full-system rehosting (firmware decryption, image injection, boot harness, TLS certificate repair, serial bootstrap, known environment boundaries). Required reading before any FortiGate case; do not trial-and-error from scratch.
---

# FortiGate Full-System Rehost Recipe

**Master recipe document (authoritative)**: `/raid5/file/forti_research/fortios_rehost_cert_fix.md` (root-owned, needs sudo to read). This skill is an index + quick reference. Image assets: `/raid5/file/forti_research/images/`; injected images `fgt602cert1__virtioa.qcow2`, `fgt623certn__virtioa.qcow2`, and the 7.0.3 cert6 lineage.

## 1. Firmware acquisition and decryption

- **Source**: the public EVE-NG image library at labhub.eu.org (`https://labhub.eu.org/0:/addons/qemu/...`, qemu.json index of ishare2-org/mirrors). archive.org / repo.fortinet.com / gitee / dockerhub are all unavailable.
- **Decryption iron rule**: decrypt encrypted `bin.tar.xz` with the **firmware's own** `/sbin/xz` (customized 4.999.9beta): `chroot rootfs /sbin/xz -dc` transparently decrypts; the kernel-side fgt_verify_decrypt is not needed. Works across all versions (6.0/6.2.3/6.4.2/6.4.6/7.0.3).

## 2. Image creation (iron rule: in-place injection preserves the MBR)

1. `qemu-img convert` raw → `docker exec firmverdict qemu-img ...` (no qemu-img on the host)
2. p1 location: 7.0.3 offset 512 / 6.2.3 offset 1048576 (confirm with fdisk per version first; don't copy)
3. **In-place loop injection** (losing the MBR = the false "fresh image always hangs" impression; already disproven as an image problem):
   ```bash
   losetup -o <offset> --sizelimit <size> /dev/loopN img.raw
   mount → modify datafs (cert/config) → umount → losetup -d
   ```
4. Overlay boot (`qemu-img create -f qcow2 -b <base> -F qcow2 overlay.qcow2`); base stays read-only.

## 3. Boot harness and ports

- Port mapping conventions: HTTPS 2409x / HTTP 2403x-2404x / SSH 2446x, serial unix socket 250xx; **check port occupancy before starting** (multiple cases in parallel on the same server).
- Serial bootstrap (forced password change on first boot): send pure `\r`, slow pacing (see fv_stage/fv602_bootstrap.py, fv623n_pwfix2.py); the 6.0 series accepts empty password directly, 6.2.3 requires the forced password-change flow.
- **Two serial pitfalls** (empirically verified in E3 23113 replay): ① the login prompt does not reprint on its own; passive waiting always times out — you must send CR periodically; ② `set allowaccess` requires entering the `edit port1` context first (bare `config system interface` + `set` = "Unknown action 0", fgfmd won't bind 541).
- **Third serial pitfall (B0-3 feedback, 2026-10-25)**: during the first-boot forced password change, the "Confirm Password:" prompt **times out in ~1s**; conventional slow-paced scripts always fail — reflex-style driving is needed (answer immediately when the prompt appears); and under TCG (qemu without KVM passthrough) boot exceeds the 60s maintainer window, so the maintainer/bcpb backdoor is unavailable in this scenario — go through the admin/empty-password forced password-change route.
- Root/CLI channel for persistent instances: qemu `-serial unix:<path>,server,nowait`.

## 4. TLS certificate repair (6.x/7.0.3 fork)

- Symptom: `tls_post_process_client_hello: no shared cipher` (all ciphers fail) = SSL_CTX has no certificate.
- 7.0.3: inject factory cert+key into p1 datafs (/raid5/file/tmp_push/dfs7/etc/cert/local/) + SSH import + admin-server-cert → HTTP+HTTPS+SSH all work, persistent across reboot.
- 6.x: after completing the same flow, `/tmp/admin_server.crt` **materialization remains broken** (SSLCertificateFile points to a /tmp path; materialization fails during init) — **known environment boundary**, not an operator error; do not retry repeatedly.
- CLI import package syntax: see fv_stage/fv_cert_newimport.py (set private-key → set certificate sent in two separate sends + long drain).

## 5. Known environment boundaries (basis for undetermined(env) verdicts; do not treat as bugs to fix)

| Boundary | Evidence |
|---|---|
| 7.0.3 sslvpnd does not spawn | after servercert repair the process table still has no sslvpnd; httpsd fallback serves all /remote/*; the 21762 trigger sequence returns 400 with no crash (retest-20261024.md) |
| 6.x /tmp/admin_server.crt materialization broken | 13379@6.0 httpsd debug confirms no shared cipher (fresh lineage + fvtest/self-sign both fail) |
| 6.2.3 sslvpn vhost does not activate | 12812:443 plaintext 404 (after the injection flow fully succeeds) |
| 6.0 build163 sslvpn vhost does not activate (robustly reproduced across four instances and five configs; not caused by certs/license/allowaccess) | fresh labhub lineage build163: port1 allowaccess+ssl, `config vpn ssl settings set status enable`, CLI import of fvtest cert (PKCS#1) + set servercert + reboot, 1CPU license in valid state — **sslvpnd does not spawn under any config** (absent from the process table); httpsd only serves the admin plane — unauthenticated /remote/* returns 401 (1613B admin error page), and after logincheck (APSCOOKIE) 404 → dynamic verification of SSL VPN-class CVEs (the /remote/* attack surface) is unreachable, falls to undetermined(env). **The root cause lies deep in the sslvpn vhost activation conditions of httpsd/init**; the above pre-sink walls have been peeled layer by layer, do not retry. admin TLS behavior forks on license state: 2CPU (license invalid) 443 factory FGVM00UNLICENSED handshakes normally; 1CPU (license valid) 443 TLS local-in is not even registered (only HTTP 80 returns 200 directly) — one boundary per state; when hitting a 443 anomaly, check the -smp parameter first | B3-3 rerun CVE-2018-13379@6.0 (2026-10-27) |
| FortiGate VM license gate (-smp 2 > evaluation license 1CPU/1024MB) | login banner "License invalid due to exceeding allowed 1 CPUs and 1024 MB RAM"; **invalid state: the CLI command tree is pruned** (config vdom / config vpn certificate local etc. give "command parse error", but config system interface / vpn ssl settings work, and fnsysctl works); **valid state (-smp 1): the above certificate/vdom configs parse, but fnsysctl is disabled (Unknown action 0)** → certificate injection / deep-configuration experiments must run -smp 1; use fnsysctl ps to check the process table in the invalid state, diagnose sys top in the valid state (note that top is a continuous monitor that swallows input; exit with q/Ctrl-C) | B3-3 rerun CVE-2018-13379@6.0 (2026-10-27) |
| 6.0 build163 factory certificate state | EVE-NG datafs has no etc/cert/local certificates; `show vpn certificate local self-sign` = "entry is not found in table" (self-sign generation fails); admin GUI uses factory FGVM00UNLICENSED; CLI PEM import works (PKCS#1 private key + cert, pasted as two long multi-line set commands; confirmation of import success = the prompt stays in the (fvtest) context) | B3-3 rerun CVE-2018-13379@6.0 (2026-10-27) |
| 55591 CLI bridge | ws 101 is reproducible but the CLI bridge drops immediately 5/5 |
| "Fresh 6.2.3 images always hang" | **Disproven** = dd-MBR bug; a freshly made, in-place-injected 6.2.3 boots normally |
| Carving rootfs/bin directly from qcow2 truncates | the image is a 2GiB virtual size with only ~78.5MB allocated (25 segments); carved gzip/cpio breaks exactly at hole boundaries (all zeros); no ext2/FAT superblock. The right way = extract inside the booted system (decrypt bin.tar with /sbin/xz) or do a full NBD dump of the complete allocated segments and reassemble (B0-3 verified 2026-10-25; compare with the master recipe §1/§2) |
| Do not brute-force unknown FGFM protocol syntax | fgfmd plays the TLS **client** for inbound connections (SNI support.fortinet.com); the frame format = magic 36 e0 11 00 + 4B big-endian total length + ASCII body, empirically reversible; but the response body syntax (parse error rejections) needs a FortiManager capture or /bin/init string corroboration — pure blind trials of 17 variants all gave parse error; blind trials don't converge, gather evidence first (B0-3 2026-10-25) |

## 6. Verdict conventions

- PoC layer for FortiGate cases: fgfmd (TLS client, 23113 precedent) / HTTP header side-channels (40684, 22 variants) / CLI bridge (55591); before each re-verdict, read the corresponding case's retest-*.md to avoid re-stepping on the same pitfalls.
- 6.4.2/6.4.6 images are in the library but unused: prefer CLI/fgfmd-class attack surfaces for new CVEs (sslvpn-class is high-risk undetermined on this rehost).
