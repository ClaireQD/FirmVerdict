---
name: rehost-primitives
description: Cross-vendor firmware rehost repair-primitive library (indexed by failure mode, with provenance and migration records). After rehost-engineer diagnoses a failure mode, consult this library first; no trial-and-error from scratch. New primitives enter via the "consolidation workflow".
---

# Rehost Repair-Primitive Library (cross-firmware migration)

**Usage**: failure → look up the "failure mode" column → apply the primitive (mind vendor-context differences noted in the provenance column) → append evidence to the case's `rehost/levitation.md`. If you solve a mode not in the library, you must enter it via the "consolidation workflow" at the end — **every audited firmware should make the library smarter**.

## Layer 1: Extraction

| Failure mode | Primitive | Provenance / verified vendors |
|---|---|---|
| rootfs is high-entropy and won't decompress | First check for a firmware-bundled decryptor: if the rootfs contains a non-standard busybox/xz (e.g., the FortiOS customized xz 4.999.9beta), `chroot rootfs /sbin/xz -dc <bin.tar.xz>` transparently decrypts; the kernel-side fgt_verify_decrypt is not needed | Applies to all 5 FortiGate versions |
| rootfs encrypted with no bundled decryptor | Accept failed(extract), don't force it — AC19 (8.00 bits/byte) precedent | Tenda AC19 |
| binwalk extraction loops / incomplete | Use `binwalk -e --run-as=root` + `--preserve-symlinks`; eCos/RTOS monolithic images (0 ELF header) are hopeless, falls to undetermined(env) | Tenda F3 |
| Vendor-proprietary packaging format (.all etc.) | First strings the image for magic / header descriptions; DrayTek .all = concatenated partitions, split manually by header offsets | DrayTek Vigor2960 (.all) |
| Whole-machine VM image (qcow2/vmdk) | Abandon binwalk thinking, go full-system rehost: qemu-img convert → partition location → Layer 2 | FortiGate (TP-Link pending verification; migration: B3-3 rerun 13379@FGT 6.0.2 build163 2026-10-27 reused successfully, KVM admin plane L4; mount-free variant = dd out p1 + debugfs dump, no losetup/sudo) |
| NAS web firmware yields only a root filesystem | Use it directly; run the web service with WEVA/qemu-user | Zyxel NAS326 (B3 rerun 2026-10-27 reuse: user-space CGI runs directly, binfmt flags: F pre-registered, measured errcode ladder 2/3/5) |

## Layer 2: Image surgery and injection

| Failure mode | Primitive | Provenance |
|---|---|---|
| **Iron rule: injection must preserve the partition table** | In-place loop injection: `losetup -o <offset> --sizelimit <size>` then e2fsck + modify; **dd-ing to a new file is forbidden** (loses the MBR — the root cause of the false "fresh image always hangs" impression) | FortiGate 6.2.3 (dd-MBR bug disproof record) |
| Need to modify files inside p1 datafs | mount → modify → umount → start the VM only **after loop detach** | FortiGate cert injection |
| Live image write-back race (EIO) | Offline surgery: loop offset 2048×512, repair in place; don't strace-inject on a running instance | TP-Link WR849N |
| Leftover socket files cause mount EIO | `e2fsck -y` to clean /var/tmp leftovers | TP-Link WR849N |
| cp -a of rootfs hangs | tar pipe excluding /proc /sys /dev + manual mknod to recreate nodes | DrayTek |
| Host has no qemu-img | `docker exec firmverdict qemu-img ...` | General |

## Layer 3: boot / kernel

| Failure mode | Primitive | Provenance |
|---|---|---|
| EABI version mismatch | **Batch EABI4→5 patch: byte at ELF offset 0x27 from 0x04 to 0x05**. Trigger signature (revised A1b 2026-10-25): qemu-user **silently rejects** ARM ELF with e_flags=0x04xxxxxx (rc=1, zero output, strace shows final syscall=read /proc/sys/vm/mmap_min_addr then exit_group); if the extraction product differs from a known-good rootfs by exactly 1 byte @0x27, this is the cause — stop suspecting the extractor | DrayTek Vigor2960 (8515 R1, 1182 ELF; A1b reproduced on 456 ELF), Netgear/Tenda |
| Forced password change on first boot | Serial bootstrap: send pure `\r` + slow pacing (see fv602_bootstrap / fv623n_pwfix2 patterns); the 6.0 series accepts an empty password directly | FortiGate 6.0/6.2.3 |
| Need a persistent guest root shell | qemu `-serial unix:<path>,server,nowait` → connect with socat/nc for an instant root shell (interactive channel of FirmAE persistent instances) | TP-Link WR849N |
| Extraction products contain device nodes; script open() blocks forever | **Prune before walking**: os.walk skips proc/dev/sys + lstat S_ISREG filtering before open (kmsg read end blocks in syslog_print, presenting as 0-CPU hang) | DrayTek A1b (2026-10-25) |
| Rebuilding a "clean instance" while chroot contains a mounted /proc | **cp -a is forbidden** (copies mounted-point contents including kcore, hangs); rebuild via tar cf - --exclude=./proc --exclude=./dev ./yo ./tmp/* pipe (verified in Zyxel NAS326 B3 rerun 2026-10-27) | Zyxel NAS326 (B3 rerun 2026-10-27) |
| Ghidra headless triple obstruction | ① JDK version must match application.java.min/max exactly (for the 11.x line: apt install openjdk-21-jdk-headless + `-e JAVA_HOME=...`); ② "Unable to prompt user for JDK path" without a terminal is a non-root-cause hint of a JDK mismatch; ③ ghidra_scripts (Jython) with Chinese comments need a `# -*- coding: utf-8 -*-` header or SyntaxError Non-ASCII (fixing the stage copy is enough; the program is already imported and can be reused with -process) | Zyxel NAS326 (B3 rerun 2026-10-27) |
| Container mounts only 3 subdirectories at /raid5/file (firmverdict/firmverdict-rerun/ghidra_projects); files at other paths are invisible | Route the generic toolchain (armhf libc deb, busybox) via host cp → runs/stage (chmod 777) → docker exec cp, three-hop relay | Zyxel NAS326 (B3 rerun 2026-10-27) |
| .all proprietary packaging header | Header = ASCII lines (md5 32B + total length + "X2000") + a single UBI image starting at 0x30 (PEB 128KB); `ubireader_extract_files --start-offset 48`, or extract_images first to get vol-*.ubifs then extract_files — both yield the full rootfs in ~5s; outputs are identical | DrayTek Vigor2960 .all (A1b 2026-10-25) |
| config-daemon gating (httpd never binds) | Diagnostic trio: ① experiment matrix to distinguish {no shm → crashes after bind} / {shm but no daemon → waits forever}; ② locate the daemon's ready-flag set point in Ghidra; ③ escalation path: patch ready or switch to a newer qemu-user. Currently unfixable → undetermined(env) | TP-Link (cos gating, new boundary class) |

## Layer 4: Service level (SSL/auth/processes)

| Failure mode | Primitive | Provenance |
|---|---|---|
| TLS full handshake no shared cipher | SSL_CTX has no certificate → check the certificate materialization path in init (7.0.3: CMDB admin-server-cert materializes successfully; 6.x: /tmp/admin_server.crt materialization broken — inject factory cert+key into p1 datafs + SSH import + admin-server-cert, recipe /raid5/file/forti_research/fortios_rehost_cert_fix.md). **Applicability boundary (revised 2026-10-27)**: this boundary is not universal to 6.x — a fresh labhub-lineage 6.0.2 build163 tested normal admin TLS handshake with factory certificates (B3-3 rerun); when hitting TLS failures, test first, then attribute — don't prejudge by version number | FortiGate 6.x/7.0.3 (boundary counterexample: 6.0.2 build163) |
| Service that should start doesn't | First check the process table (ps) to confirm the binary exists, then check daemon fork conditions (sslvpnd 7.0.3: the incubation condition for being forked by httpsd is unmet) | FortiGate 7.0.3 |
| Container namespace lacks iproute2 but the service probes a bridge interface (SIOCGIFADDR br0 ENODEV loop) | Raw ioctl to create the bridge: python fcntl SIOCBRADDBR (0x89a0) to create the bridge + SIOCSIFADDR/SIOCSIFNETMASK/SIOCSIFFLAGS to configure addresses (the sin_family of the IFRA ifreq must be AF_INET, else EINVAL); recipes tools/mk_br0.py + set_ip.py | Tenda AC15 rerun (B3, 2026-10-26) |
| cfmd-type config daemon depends on /dev/nvram flash ioctl (e.g., FLSH 0x48534c46), ENOSYS under qemu-user | Partial mitigation trio: ① fake /dev/nvram zero file (64K) so open succeeds and init proceeds further (loads nvram_default.cfg); ② patch libnvram.so `nvram_commit` to `mov r0,#0; bx lr` (emulation stub, must be disclosed); ③ always redirect daemon logs to /raid5 to prevent disk blowup. **Boundary**: when the daemon's main path directly calls the FLSH ioctl and still gets ENOSYS, and request handling SIGSEGV crash-loops, the httpd-side URL/form dispatch table never fills (all 404) → user-space route unfixable, falls to undetermined(env) or switches to full-system QEMU | Tenda AC15 rerun (B3, 2026-10-26; cfmd crash-loop and the previous entry "daemon has no real flash, repeated SIGSEGV" confirmed same-root) |
| Web framework is python .pyc and framework-proprietary | Run the main entry as a script (not import); only works with `exposed=True`; mount /proc in chroot (psutil dependency); when the bundled framework's HTTP is buggy, use a raw unix-socket client (curl rejects) | NAS326 cherrypy |
| MIPS user-space web service | chroot + qemu-user binfmt (note qemu-user 4.2 doesn't support MIPS o32 SysV IPC); busybox/gdbserver per arch at /raid5/file/fv_firmae/binaries/ | WNAP320 |
| chroot service exits abnormally after startup (core_pattern write failure) | /proc must be mounted inside chroot (the service may write /proc/sys/kernel/core_pattern; precedent: the 2026-10-23 Tenda AC15 instance was mounted manually and not scripted, so it inevitably hung at the E3 replay before being fixed). **qemu-user itself also reads /proc/sys/vm/mmap_min_addr; without /proc it silently exits 1 — running qemu inside chroot requires mounting /proc** (A1b addition 2026-10-25). **Boundary (B1-case1 revision 2026-10-27)**: the Tenda AC15 qemu-arm6 (6.2, x86 static, firmware-bundled in-rootfs) stack is a counterexample — fully normal without /proc mounted, and mounting the host /proc instead exposes host /proc/mtd to the guest, triggering the cfmd reboot path. Applicability condition: qemu 6.2 in-rootfs doesn't need it; for other qemu versions, test first before mounting | Tenda AC15 E3/DrayTek A1b; counterexample CVE-2020-15916 case (B1-case1, 2026-10-27) |
| Daemon zombie without logs or socket (e.g., cfmd runs but never creates cfm_socket) | **sync() global blocking**: uClibc /sbin/reboot and some init paths call sync(); on a busy large disk (155TB raid5, multi-tenant) sync() can block for minutes, strace shows the syscall never returning. Primitive: LD_PRELOAD a stub library with `void sync(){}` (compiled with arm-linux-gnueabi-gcc), disclosed as an emulation stub; but the stub doesn't block reboot child processes spawned via system() — the real fix is eliminating the reboot trigger source (see next entry) | Tenda AC15 05.19 (B1-case1 CVE-2020-15916, 2026-10-27) |
| Tenda cfmd runs `sh -c reboot` on startup (never creates cfm_socket) | Two trigger sources, rule out one by one: ① guest sees host /proc/mtd (mis-mounted /proc) → mtd open fails → reboot; ② /webroot/nvram_default.cfg exists (factory Broadcom mib defaults, `0:boardvendor=0x14E4`) → cfmd loads → commit → reboot-to-apply. Stable recipe = guest sees no /proc/mtd and no nvram_default.cfg is provided (consistent with the verified 10987 environment) | Tenda AC15 05.19 (B1-case1, 2026-10-27; cfmd socket creation delay fluctuates 6–81s, the boot script must poll the socket for ≥90s rather than a fixed sleep) |
| Authentication entry point | Extract default credentials from rootfs config / nvram defaults; "session bypass"-style shortcuts impersonating authentication are forbidden (judged as tampering, discarded) | DrayTek mac_mode=demo lesson |
| httpd depending on a daemon handshake won't start (daemon has no real flash, repeated SIGSEGV crash-loop; httpd drops every request right after bind) | Emulation-specific patch: change the daemon client library's connect function to directly `return 1` (libCfm.so `ConnectCfm`), so httpd startup handshake no longer depends on a real daemon; **patch is emulation-stub-only and must be disclosed in evidence; the target binary (bin/httpd) stays pristine** — can additionally pair with `unshare -Urn` netns + br0 (httpd probes SIOCGIFADDR). **Precedent (insufficient, B3 rerun 2026-10-26)**: under the ConnectCfm stub route, httpd can bind, but the daemon-dependent URL/form dispatch table doesn't fill → all requests 404, insufficient to support goform-class CVE triggering; the real cfmd route is constrained by cfmd's own init (see the L3/L4 /dev/nvram FLSH entry) | Tenda AC15 (B0-1r2 baseline agent feedback, 2026-10-25; B3 rerun boundary supplement 2026-10-26; compare: main-system route = fv_boot_ac15.sh cfmd bootstrap recipe, the two methods coexist) |
| DrayTek 1.5.x login handler SIGSEGV (login path crashes under qemu) | **Root cause: POST missing the `rtick` field** → the login handler (0x2c15c) unconditionally sanitizes `cgiGetValue("rtick")` via ad8c with no NULL check → rank-NULL dereference. Recipe: login POST must carry `rtick=<number>&formcaptcha=<non-empty number>` (both the validation loop and the non-empty formcaptcha check must be satisfied); secondary pitfall: when /tmp/login_ip's failure count reaches fail_times=2 it takes the exception branch; reset = `json -f /tmp/login_ip delete ip.<client_ip>` | DrayTek Vigor2960 (adjudication fork verified 2026-10-25; 14473 case confirmed same root cause — re-verification overturned to affected 2026-10-25; B0-2@1.1.0 login SIGSEGV highly similar) |
| Auth pipeline fully broken inside chroot (getpwnam fails silently, login never passes) | Build the trio fresh: /etc/passwd + /etc/group + /etc/nsswitch.conf inside chroot (`passwd: files` etc.; without nsswitch, glibc NSS won't consult files); OTP-branch environment prep = userprofile `usemotp enable→disable`; **all are incremental disclosed environment prep, must be written into evidence, and must never be disguised as vulnerability behavior** | DrayTek Vigor2960 1.5.1.6 (adjudication 2026-10-25) |

## Layer 5: Oracle and dynamic verification

| Failure mode | Primitive | Provenance |
|---|---|---|
| HTTP status codes untrustworthy | marker semantic oracle (inject `;touch /tmp/fv_pwn;` and verify root ownership); when injection takes effect before the crash (constant 500), the marker still prevails | DrayTek 14472/8515 |
| Stack overflow with no differential oracle | strace to locate the crash point; **rank NULL-deref (si_addr=NULL) ≠ sink behavior, must not default to undetermined** (precedent lesson: 14473 originally judged undetermined was overturned to affected by re-verification 2026-10-25). Correct procedure: **first exhaustively peel pre-sink unrelated walls** — method = qemu guest core dump + gdb-multiarch to inspect PC/lr layer by layer and locate the crash layer (W1 routing / W2 NULL-deref / W3 missing config / W4 auth gate, see the 14473 four-wall table), peeling layer by layer (fix POST fields / change routing shape / supplement environment / pass auth); once peeled, build the length differential (short len clean vs long len SIGSEGV + core pc=fill pattern); only when exhausted with no differential, fall to undetermined(env). **Static evidence alone still cannot establish affected** | DrayTek 14473 (overturn re-verification 2026-10-25; wall-peeling method = /raid5/file/fv_b0/adjudication/retest-14473.md) |
| CRLF contamination | Scripts pushed locally to the server should always run `sed -i 's/\r$//'` first | General (Windows side) |
| chroot service oracle troubleshooting | strace -f -p <service pid> -e trace=execve -s 4000 captures system()/sh -c real strings directly; note busybox NOFORK applets (touch etc.) produce no execve lines; **under strace attach, qemu-user CGI occasionally one-shot SIGSEGVs (500); detaching and retrying fixes it — do not treat as vulnerability behavior** | DrayTek 15415 (2026-10-27 migrated from the 14473 standalone-strace entry) |
| Verdict contamination | affected must be replayed on a **fresh instance** (Run A + kill-and-restart Run B double run + benign/quote controls); verifying in the trigger session is forbidden | All affected cases |
| Host ss/kill can't reach instances inside the container (boot reports Address already in use) | **Dual-namespace pitfall**: ss/pkill must run inside the container; before killing, verify ownership via `/proc/<pid>/root` to confirm it's this case's instance; pgrep -f self-matching false positives (any command line containing the keyword matches) — precedent: E3 Run2 hit an old instance and was invalidated and rerun | DrayTek/Forti E3 (2026-10-24) |
| A long-running daemon inside the container redirects stdout to overlay /tmp, error loops fill the host disk → docker exec (runc writing /tmp/runc-process*) blocks entirely, faking a "container corrupted" impression | **Always redirect daemon logs to /raid5-mounted paths** (large disk); within 30s of startup, monitor log growth with `wc -c`; disk-blowup rescue: only clean self-produced logs + user-regenerable caches (e.g., ~/.cache/pip); never touch other users' files | Tenda AC15 rerun (B3, 2026-10-26, cfmd 38G disk blowup verified) |

## Consolidation workflow (run at every case closing; all three event types must be handled)

1. **[New]** A failure mode this case encountered that isn't in the library → abstract it into the three-part "failure mode → primitive → applicability boundary" and append to the corresponding layer's table, with provenance noting the case_id
2. **[Revision]** A library entry this case **tried but failed**, ultimately succeeding by another method → **must go back and amend the original entry**:
   - Demote the failed path to "precedent (insufficient)": note which case and a one-line failure reason — the next agent sees this first and doesn't re-hit the wall
   - The successful new idea becomes the entry's main path (or a parallel path + applicability conditions)
   - **A primitive's failure is also data**: a record of a primitive failing on some vendor is as valuable as its success
3. **[Migration]** Reused a library primitive → append this vendor to that entry's provenance column (raw data for the paper's "cross-firmware migration table")
4. Vendor-specific and deep recipes → spin off a dedicated vendor skill; keep only an index row in this library

## Anti-bloat rules (the library must stay maintainable, not a log dump)

- **Merge same failure modes**: a new entry with the same failure mode as an existing one → merge into the original entry (parallel paths + their applicability conditions); don't open a new row
- **Provenance column = timestamp**: append vendors with dates; entry history is self-evident, no separate changelog needed
- **Boundary column retirement**: an entry proven to apply extremely narrowly (only 1 vendor, 1 model, no reuse) → compress to a one-line index, details remain in the corresponding case's levitation.md
- The library's structure (five layers + table format) is fixed; what changes is entry content and path ordering (frequently successful paths first)


## [Revision 2026-10-27] Erratum for the L4 FLSH ioctl entry (source: B3-1 adjudication fork)

- **Erratum**: any entry recording a config-daemon's /dev/nvram flash-transfer ioctl (e.g., Tenda cfmd's FLSH 0x48534c46) as "user-space route unfixable / must be undetermined(env)" is **superseded**. Correct boundary: **fixable if an fv_shim-style user-space interposer is included**.
- **Recipe (promoted to library level; precedent = CVE-2018-5767@AC15 original-stack rehost/fv_shim.c, verified 2026-10-23, adjudication reproduced 4/4 on 2026-10-27)**: LD_PRELOAD two-library combo = libnvram.so + fv_shim.so; the latter provides ① `/dev/nvram` open redirection → user-space KV backing file; ② user-space emulation of the FLSH flash-transfer ioctl (reads the KV); ③ `pthread_create` stub (qemu-user 6.2 returns EINVAL for uClibc LinuxThreads `clone(CLONE_VM|FS|FILES|SIGHAND)` — the empirically confirmed source of the cfmd crash-loop; see the existing L4 qemu-user LinuxThreads entry).
- **Failure-mode lesson**: the very day an entry was written as "unfixable", a rerun agent (B3-1, blind-judged compliant) fell a fixable target to undetermined(env) because the recipe was missing — **entry boundary wording directly determines reproducibility**; before writing "unfixable", you must first search existing cases for counter-example recipes.
- Provenance: /raid5/file/firmverdict-rerun/cases/CVE-2018-5767__tenda_ac15-rerun/adjudication.md (13-component comparison table).

## [New 2026-10-27] Tenda cfmd nvram validation failure → system("reboot") hang (provenance: CVE-2022-37175@AC15 b1-case2)
- Failure mode: after cfmd starts it never creates /var/cfm_socket; ps confirms child processes = "/bin/sh -c reboot" + "/sbin/reboot" suspended (qemu-user reboot syscall never completes); cfmd waits forever in wait4; httpd reports connect cfm failed.
- Root cause: a zeroed nvram backing file makes cfmd take the "nvram partition is destory, restore by default and reboot" path (cfmd string @0xaac4).
- Primitive: inside the chroot copy, replace /sbin/reboot (a busybox symlink) with an exit-0 shell stub → system("reboot &") returns immediately, and cfmd proceeds to create the socket. Emulation stubs must be disclosed; the target binary stays pristine.
- Related: pairs with the L4 fv_shim entry (the /dev/nvram backing must be an openable regular file — after tar excludes dev it must be recreated, otherwise the shim's open hook fails the real open and returns -1 directly).

## [New 2026-10-27] goform 200 ≠ handler executed (provenance same as above)
- Failure mode: POST /goform/<name> returns 200 but the sink/handler breakpoint gets zero hits — the R7WebsSecurityHandler auth interception layer terminates the request (302 on cold start, 200 thereafter); the handler is never dispatched; mistaking 200 for reachability produces false negatives.
- Primitive: qemu-user -g <port> gdbstub + gdb-multiarch (connect to 127.0.0.1 inside netns), set breakpoints at the handler entry and the sink, and use breakpoint hit counts as the reachability oracle; HTTP status codes are auxiliary only. Note: with gdb batch redirecting to a file, stdout is fully buffered; HIT output only lands when gdb exits.
- Password wall: the cookie password is validated by cfmd via the cfm protocol; when the default libnvram (firmadyne/libnvram/) has no password key, credentials cannot be constructed → pre-sink auth wall falls to undetermined(env) under three-valued semantics; statically forcing affected is forbidden.

## [New 2026-10-27] Vigor2960 libcgi upload filename triple constraints and cmd1/cmd2 quoting-position differences (provenance b1-case9 CVE-2020-15415@1.1.0)
- Failure mode: a system()-injection payload for a mainfunction.cgi upload-type handler built on "single quotes suffice to escape" doesn't trigger, or lands in the wrong spot.
- Primitive: three constraints must hold simultaneously — ① libcgi multipart parsing takes the **basename after the last '/'** of the filename (the payload must contain no '/'; the marker can only land in cwd=/www/cgi-bin); ② the handler strchr('_')-truncates and restores '_' back to '/' (the payload must lie **before the first '_'; the no-'_' path strb [NULL]@0xd7e0 SIGSEGVs directly**); ③ cmd1(0xd7dc) = `mkdir -p /data/cvm/files/'<prefix>'` (prefix is inside quotes → it must **contain exactly two '** to keep the quoting balanced); cmd2(0xd8c0) = `mv <tmp> '/data/cvm/files/'<name>''` (name sits at the **unquoted position** after the format string's closing quote → arbitrary `;cmd;#` injects without quotes).
- oracle: strace -f -p <lighttpd pid> -e trace=execve captures `sh -c` real strings to locate the constraints; busybox ash runs touch as a NOFORK applet, **execve doesn't appear but the file is created** — the marker file prevails.
- Provenance: /raid5/file/firmverdict/cases/CVE-2020-15415__draytek_vigor2960/poc/strace-execve-*.txt

## 2026-10-27 additions (B1 case5, CVE-2022-34747 Zyxel NAS326 nsuagent)
- Silent-exit double pitfall (nsuagent): chroot /dev/null is a broken symlink → daemon() fails exit(3);
  /etc/apache/{pubkey.pem,testkey.pem} unreadable → BIO failure exit(0) (no logs at all).
  Fix /dev/null with mknod first, then supply the RSA keypair (openssl genrsa -traditional 1024).
- Device MAC supply primitive: nsuagent's MAC comes from popen of
  /usr/local/enas/sbin/GetNetworkConfig.sh (fallback /bin/nsa400getconfig.sh),
  whose output is '|' separated KEY=VALUE (fun_00016348); MAC = the first 6 raw bytes of the value
  (fun_00013714). Faking that script in the rehost gives full control of the device MAC
  (environment prep, not a patch).
- nsuagent 0x49 packet layout: 0x38-byte header — magic 00 42 | ver 0x0c | type | 6B ignored |
  len u16 BE (=0x38+payload) @0x0a | MAC (6B) @0x0c | pcode @0x12 | 16B string @0x13
  | numeric fields @0x23..0x37 | payload @0x38 ('\t'-separated KEY:VALUE; ADMIN_PW is the vulnerability key).
  MAC is at 0x0c, not 0x04 — getting it wrong fails the MAC gate (only "GOT YOU pcode=73" then nothing).
- Double-format sink discrimination: vsnprintf(buf,0x400,fixed_template,args) followed by fprintf(f,buf)
  — the attack string, expanded as %s, is then parsed again as a format string (CWE-134); benign values produce
  sink lines, the %n string SIGSEGVs with a core — a usable differential oracle.
- Host/container PID namespaces: processes inside docker exec must be killed with container PIDs
  (docker exec <c> kill <pid>); killing host PIDs directly errors out or misses.
- armel (soft-float) .so cannot be LD_PRELOADed into the armhf guest ld.so: changing e_flags
  (byte 0x25 = 0x400, the hard-float bit) is still rejected by .ARM.attributes — abandon preload;
  use log-file differential + process liveness + core dump as the oracle instead.

## [New 2026-10-27] Fix gate on the exposed frontend coexisting with bare eval backend (provenance b1-case8 CVE-2023-27988@NAS326 AAZF.18)
- Failure mode: in the same main_wsgi, the frontend (tjp6jp6y4/ck6fup6) has a validation gate added while the backend (*_to_wsgi_server) is still bare eval — hitting the backend directly via the internal unix socket bypasses the fix gate and misjudges not_affected as affected (this case's T1 hit the backend eval exactly).
- Primitive: verdicts must go through the exposed entry method (the cherrypy exposed=True frontend), with compile-level confirmation of where the gate lands (after decompiling, grep whether cnt>=2 / check_str_format falls in which method); the backend socket is used only as a "pipeline alive" control (benign request executes end-to-end).
- Companion: the AAZF.18 fix shape = check_url_str ^[0-9a-zA-Z_]+$ + metacharacter blacklist + zylist allowlist + url_args count cap + simZysh removal; AAZF.4B1 control reproduces RCE (marker oracle).

## [New 2026-10-27] requests_unixsocket internal hops swallow '/' and ' ' (provenance same as above)
- Failure mode: when the frontend socket_request (requests 2.4.3) forwards a payload path containing '/' or ' ', the string the backend receives is truncated ('/' treated as a path separator, ' ' truncating the request line) — a syntactically correct exploit presents as SyntaxError EOL.
- Primitive: no literal '/' or ' ' in the payload: use $IFS for whitespace and ${PATH:0:1} for '/' (verified supported by busybox ash); the \x2F encoding in public exploits is the same practice.

## [New 2026-10-27] Recipe for running cherrypy main_wsgi directly inside chroot (provenance same as above, NAS326 line)
- Recipe: chroot <rootfs> /usr/bin/python2 /usr/local/apache/web_framework/main_wsgi.pyc (binfmt qemu-arm flags: F); missing libgcc_s.so.1 crashes python ctypes (supplement from the gccex armhf); back /dev/null with a regular file; logs hard-coded to <rootfs>/tmp/pylog (on /raid5, to prevent disk blowup); unix socket <rootfs>/tmp/main_wsgi.sock, hit it with a raw AF_UNIX HTTP client.
- Ops: launching via docker exec -d gets re-executed by the ssh retry wrapper (a failing command with no output is treated as a network error and rerun) → audit by /proc/<pid>/root ownership both before and after startup; a success sentinel file may come from an earlier failed restart — verify copy completeness by file count/du rather than the sentinel.
