"""Sample Linux memory, GPU and storage counters without making API requests."""
import argparse
import csv
from pathlib import Path
import sys
import time


def number(path):
    try:
        return int(path.read_text())
    except (OSError, ValueError):
        return None


def sample(gpu, block=None, cgroup=None):
    row = dict(epoch=time.time())
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":")
        if key in ("MemAvailable", "SwapFree", "MemTotal", "Cached"):
            row[key + "_KiB"] = int(value.split()[0])
    for key in ("gtt_total", "gtt_used", "vram_total", "vram_used"):
        row[key + "_bytes"] = number(gpu / ("mem_info_" + key))
    if block:
        fields = list(map(int, (block / "stat").read_text().split()))
        for name, idx in zip(["reads", "read_sectors", "read_ms", "writes", "write_sectors",
                              "write_ms", "weighted_ms"], [0, 2, 3, 4, 6, 7, 10]):
            row[name] = fields[idx]
    if cgroup:
        for line in (cgroup / "io.pressure").read_text().splitlines():
            if line.startswith("full "):
                row["io_full_us"] = int(line.split("total=")[1])
    return row


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--disk", help="Whole device name, e.g. nvme0n1")
    cli.add_argument("--pid", type=int, help="Host PID of Gufo for cgroup v2 I/O pressure")
    cli.add_argument("--seconds", type=int, default=120)
    args = cli.parse_args()
    gpu, = [d for d in Path("/sys/class/drm").glob("card[0-9]*/device") if
            (d / "vendor").is_file() and (d / "vendor").read_text().strip() == "0x1002"
            and (d / "mem_info_gtt_total").exists()]
    group = None
    if args.pid:
        entry = Path(f"/proc/{args.pid}/cgroup").read_text().splitlines()
        rel, = [s[3:] for s in entry if s.startswith("0::")]
        group = Path("/sys/fs/cgroup") / rel.lstrip("/")
    disk = Path("/sys/block") / args.disk if args.disk else None
    start = time.monotonic()
    for i in range(args.seconds + 1):
        time.sleep(max(0, start + i - time.monotonic()))
        row = sample(gpu, disk, group)
        if not i:
            output = csv.DictWriter(sys.stdout, fieldnames=row)
            output.writeheader()
        output.writerow(row)
        sys.stdout.flush()


if __name__ == "__main__":
    main()
