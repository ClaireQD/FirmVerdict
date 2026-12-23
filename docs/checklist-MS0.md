# MS0 Acceptance Checklist: Server Environment + Single-Case Manual Baseline (Days 1–4)

Retire the three biggest risks up front: FirmAE's ability to boot the target firmware, LLM API
reachability, and whether the target service is interactive under emulation.

## Environment
- [ ] Repo is at `/raid5/file/firmverdict` on the server (git optional: uploading a local zip also works)
- [ ] `./bootstrap.sh` builds the image and starts the container successfully
- [ ] `docker exec -it firmverdict bash` works, and `python3 tools/case.py list` runs inside the container
- [ ] `/opt/first-run.sh` completes the FirmAE installation (`.init_done` exists)
- [ ] LLM API is reachable from the container (`claude` responds normally; if not, configure HTTPS_PROXY first)
- [ ] Ghidra works: `/opt/ghidra/support/analyzeHeadless -version`

## Manual baseline (1 CVE, done entirely by hand, as the "reference answer" for later automation)
- [ ] MS0 target CVE selected (per docs/selection-criteria.md, see ADR-0001)
- [ ] Firmware downloaded, SHA256 recorded, binwalk extraction successful
- [ ] FirmAE `sudo ./run.sh -c <brand> -b <img>` boots successfully; record the emulation IP
- [ ] Target service port is reachable (browser/curl)
- [ ] Public PoC triggers successfully **by hand** (curl or browser); store screenshots/logs in `cases/<id>/poc/verify.md`
- [ ] PoC replays successfully on a **fresh QEMU instance** (dry run of iron rule 2)
- [ ] `python tools/case.py init` creates the case skeleton, and the above results are recorded via `case.py log`

## If router port mapping is needed (tell the user how to configure it)
- The Web port of the FirmAE-emulated instance (by default the emulation IP is in the server's LAN
  subnet; under host networking the emulated device IP sits directly on the server NIC's subnet,
  so a local browser can usually reach `http://<emulated IP>:<port>` directly without mapping;
  mapping is only needed if the emulated subnet is isolated from the local network by the router)
