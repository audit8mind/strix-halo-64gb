# Host setup

Measured on a GMKtec EVO-X2, BIOS EVO-X2S 1.13, Ryzen AI Max+ 395, Radeon 8060S
(`gfx1151`), 64 GB RAM and a single EXT X200E NVMe. Ubuntu 26.04.1 LTS,
kernel 7.0.0-44-generic, in-kernel amdgpu, rootless Podman 5.7.0 with crun.
The pinned images supply GPU userspace. Nano and Glimmer share the same build image.

## Memory

The current setup (23 December 2026) reserves 512 MiB for graphics and
boots with `ttm.pages_limit=15204352`. At 4,096 bytes per page that is
58 GiB of GTT. Linux reported 64,945,784 KiB of RAM and an 8 GiB swap
file. The unused `crashkernel` argument was removed (`USE_KDUMP=0`).
Nominal margin at full GTT use is 4,031 MiB, 65 MiB below the 4,096 MiB
planning target. The Swift memory guard was unchanged at 55,300 MiB.
No full-capacity or generation test was run under this configuration
alone. GTT and the CPU use the same physical memory. Do not add GTT
to host RAM.

The earlier setup used `ttm.pages_limit=14680064` (56 GiB) with a
2 GiB graphics reservation and 62,086,760 KiB of reported RAM. On this
box a 32 GiB BIOS reservation left too little usable host memory. Set
UMA first. Check the effective values after reboot. On Ubuntu with
GRUB the reference drop-in under `/etc/default/grub.d/` contains this
line, followed by `sudo update-grub` and a reboot.

```sh
GRUB_CMDLINE_LINUX_DEFAULT="$GRUB_CMDLINE_LINUX_DEFAULT ttm.pages_limit=15204352"
```

Check existing boot options for conflicts first. To undo, remove that line, regenerate GRUB
and reboot. Other firmware and kernels may account for memory differently.

```sh
sudo apt install podman crun git python3 curl
getconf PAGESIZE
cat /sys/module/ttm/parameters/pages_limit
ls -l /dev/kfd /dev/dri/renderD* /dev/accel/accel0
id
ulimit -Hl
python3 scripts/sample.py --seconds 0
```

Expect `gtt_total_bytes=62277025792` and `vram_total_bytes=536870912` in the CSV columns.
The sampler expects one AMD GPU. The user needs read/write access to the devices
(group `render` here) and a hard memlock limit allowing `--ulimit memlock=-1`.
The original Qwen command also passes the NPU device. Nano and Glimmer use only KFD and DRI.
A missing device, group or memlock permission can prevent Podman from starting.

## Crucible admission

28 December 2026 · [Nano 0.62.0](profiles/nano-crucible-062.md)
needed an estimated 57.85 GiB for four streams. A retry failed despite
58.35 GiB in `MemAvailable`. On this host the admission check subtracted
3.66 GiB of free contiguous memory (CMA), leaving 54.69 GiB.

```sh
grep -E '^(MemAvailable|CmaFree|Shmem|SwapFree):' /proc/meminfo
grep nr_free_cma /proc/vmstat
df -h /tmp
```

On this kernel a reboot with `kho=off` disabled the kexec handover
scratch reservation. `CmaFree` read zero and the same profile started.
The reboot also changed host state. Check the counters before considering
a boot change. The observation is specific to this kernel and workload.
Keep a known working boot entry and use it to revert any experiment.

The two new Nano profiles run directly on Linux. The Podman instructions
below apply to Gufo.

## Running the commands

Use Bash from the repository root. Pick an empty directory **outside** the checkout.
Keep the same `LAB` in each terminal. Files under it include weights, build outputs and
cache entries that may contain prompt data. Keep the directory private.

```sh
umask 077
export LAB="$HOME/halo64-lab"
mkdir -p "$LAB"
```

Allow about 59 GiB for Nano weights, 8 GiB for its disk cache and room for the image and build.
Swift needs about 46 GiB of model files and up to 64 GiB for each cache. The optional BF16
experiment keeps a separate 38 GiB source and a patched copy. Glimmer needs about 16.6 GiB
for the target and assistant plus space for the image and build. Its checkpoints stay in RAM.
Nano and Swift use separate disk cache directories. A fresh process can still restore from disk.
Use an empty cache when measuring a cold start.

`assets.py list` prints source URLs and target names. `fetch` downloads public files and
checks SHA-256. Rerun after a network interruption. A bad hash stops the download.
`check` only reads local files. Image pulls use pinned GHCR manifests. If an identical image
already has a local name, use `--image NAME` with the launcher and `LOCAL_IMAGE=NAME` for the build.
Both check the local image ID. No command installs a system service.

`serve.py` prints the command unless given `--pull` or `--run`. Keep it in the foreground.
Use Ctrl+C to stop it. Clients run on the same machine or through a loopback SSH tunnel.

## Measuring a run

```sh
podman top halo64-nano192 hpid comm
# Substitute the host PID of gufo and the disk that holds the model and cache.
python3 scripts/sample.py --pid "$GUFO_PID" --disk nvme0n1 --seconds 300 > "$LAB/run.csv"
```

Sample once a second. For Gufo I/O stall, divide the change in cgroup `io_full_us` by
elapsed microseconds. For disk read await, divide the change in `read_ms` by the change
in completed reads. Use the same calculation for writes. These disk counters include other processes.
Use Gufo's completed POST entries for request rates, cache hits and batch width.
No fixed power limit was established. The reported PPT is chip telemetry, not wall power.
