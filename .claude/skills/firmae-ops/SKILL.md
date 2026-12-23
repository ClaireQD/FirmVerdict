---
name: firmae-ops
description: Operations manual for starting the FirmAE emulation platform, log diagnostics, instance management, and snapshots. Required reading for rehost-engineer before operating FirmAE.
---

# FirmAE Operations Manual

## Environment conventions (inside container)
- FirmAE lives at `/opt/FirmAE` (confirm `sudo ./init.sh` has been run before first use)
- Image library: `/raid5/file/images/<case_id>/`, naming prefix `fv-<case_id>`
- Run all run commands in tmux sessions or background, with logs redirected to the case's `rehost/` directory

## Starting emulation
```bash
cd /opt/FirmAE
sudo ./run.sh -c <brand> -b <image_path>   # brand such as zyxel/dlink/netgear
```
- The tail of the output prints the emulation IP and login info; logs are in `/opt/FirmAE/scratch/<id>/`
- Batch mode (non-interactive): `sudo ./run.sh -r <brand> <image_path>`

## Common diagnostics
```bash
tail -50 /opt/FirmAE/scratch/<image_id>/qemu.final.serial.log   # kernel/boot log
tail -50 /opt/FirmAE/scratch/<image_id>/qemu.init.log          # init-phase log
pgrep -fa qemu                                                  # L0 check
sudo ./run.sh -d                                                # list current instances
```

## Common failures and repair primitives
| Symptom (serial.log keywords) | Primitive |
|---|---|
| `nvram_get` infinite loop / many empty values | NVRAM key completion: extract keys from strings of the extracted root filesystem and write them into `/opt/FirmAE/images/<id>/nvram.ini` (or FirmAE's default NVRAM mechanism) |
| init stuck on hardware probing (e.g., flash driver) | patch init: comment out / replace the stuck step in the boot scripts |
| kernel panic (model mismatch) | try a different `-b` kernel/arch combination (see available kernels under FirmAE `analyses/`) |
| System boots but services don't start | locate the service binary and start it manually via chroot (user-space mode, noted in levitation.md) |

## Cleanup and reuse
- Instance reuse: simply re-run run.sh on the same image id (do not delete the existing scratch; use a new id)
- Stopping an instance: `sudo pkill -f "qemu-system.*<image_id>"` (only kill this case's processes)

## Liveness probing
Always use `python tools/service_probe.py --ip <ip> --port <port> --level l0|l1|l2|l3|l4`
