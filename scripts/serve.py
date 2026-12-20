"""Print a complete rootless Podman command or start one profile in the foreground."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

LOCK = json.loads((Path(__file__).resolve().parents[1] / "sources.json").read_text())
PROFILES = {"nano192": "nano", "nano128": "nano", "nano256": "nano", "nano128off": "nano",
            "swift": "swift", "swift384": "swift", "bf16": "bf16",
            "old": "replay", "new": "replay", "glimmer": "glimmer"}


def build(profile):
    return "build-off" if profile in ("nano256", "nano128off") else "build"


def command(profile, root, image=None):
    group = PROFILES[profile]
    nano = group == "nano"
    replay = group == "replay"
    if nano or group == "glimmer":
        spec = LOCK["nano_image"]
    else:
        spec = LOCK["gufo_replay" if replay else "gufo_storage_reference"]
    cache = root / "cache" / profile
    args = ["podman", "run", "--rm", "--pull=never", "--name", f"halo64-{profile}",
            "--network=host", "--userns=keep-id:uid=1000,gid=1000", "--device", "/dev/kfd",
            "--device", "/dev/dri", "--group-add", "keep-groups", "--ulimit", "memlock=-1"]
    if group == "glimmer":
        args += ["--security-opt", "no-new-privileges", "--cap-drop=all", "-e", "HIP_VISIBLE_DEVICES=0",
                 "-v", f"{root / 'glimmer-build/build/gufo'}:/eval/gufo:ro",
                 "-v", f"{root / group / 'model'}:/eval/model:ro",
                 "-v", f"{root / group / 'assistant'}:/eval/assistant:ro",
                 image or spec["ref"], "/eval/gufo", "serve", "llm", "--host", "127.0.0.1", "--port", "8080",
                 "--model", "/eval/model", "--served-model-name", "glimmer-15",
                 "--speculative", "dflash2", "--dflash-model", "/eval/assistant",
                 "--sessions", "4", "--context", "524288", "--reasoning-effort", "high",
                 "--cache-ram-bytes", "3221225472", "--log-progress", "--max-pending", "16"]
        return args, spec, None
    args += ["-v", f"{cache}:/cache"]
    if profile != "old":
        model_dir = "/models/nemochonk-nano-95b-a7b-preview" if nano else "/models"
        args.extend(["-v", f"{root / group}:{model_dir}:ro"])
    if nano:
        off = build(profile) == "build-off"
        ctx = {"nano192": 196608, "nano256": 262144}.get(profile, 131072)
        args += ["--cap-drop=all", "--security-opt", "no-new-privileges", "-e", "HOME=/work/home",
                 "-v", f"{root / build(profile)}:/work", "-w", "/work", "-e", "NEMOCHONK_EMBED=file"]
        if profile == "nano192":
            args += ["-e", "NEMOCHONK_CHUNK=512"]
        if off:
            args += ["-e", "NEMOCHONK_MTP=0"]
        args += [image or spec["ref"], "/work/gufo-build/gufo", "serve", "llm",
                 "-i", "127.0.0.1", "-p", "18196", "-m", model_dir,
                 "--served-model-name", "nemochonk-nano", "--served-model-name",
                 f"nemochonk-nano-{ctx // 1024}k", "-c", str(ctx), "-j", "1",
                 "--speculative", "off" if off else "mtp",
                 "--cache-ram-bytes", "536870912", "--cache-ram-reserve-bytes", "1073741824",
                 "--cache-disk", "/cache", "--max-pending", "4", "--log-progress"]
    else:
        if profile == "old":
            # Expose only the original shards and vision file. No external drafter.
            for key in ("replay", "vision"):
                for item in LOCK["models"][key]["files"]:
                    name = item["file"]
                    args.extend(["-v", f"{root / group / name}:/models/{name}:ro"])
        large = profile == "swift384"
        model = LOCK["models"]["replay" if replay else "swift"]["files"][0]["file"]
        args += ["--device", "/dev/accel/accel0", image or spec["ref"], "gufo", "serve", "llm",
                 "-i", "127.0.0.1", "-p", "18194", "-m", f"/models/{model}",
                 "--served-model-name", "qwen4-35b-a3b-q4km", "--served-model-name",
                 "qwen4-q4kxl" if replay else "swift-q4kxl", "--mmproj", "/models/mmproj-BF16.gguf",
                 "-c", "393216" if large else "262144", "-j", "2" if large else "4",
                 "--speculative", "mtp"]
        if profile != "old":
            args += ["--mtp-model", "/models/mtp-Qwen4-35B-A3B-Q5_K.gguf"]
        args += ["--max-pending", "8", "--cache-ram-bytes", "8589934592",
                 "--cache-disk", "/cache", "--cache-disk-bytes", "68719476736"]
    return args, spec, cache


def available():
    row = next(s for s in Path("/proc/meminfo").read_text().splitlines() if s.startswith("MemAvailable:"))
    return int(row.split()[1]) // 1024


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("profile", choices=PROFILES)
    cli.add_argument("root", type=Path)
    cli.add_argument("--image", help="Local alias, checked against the image ID")
    start = cli.add_mutually_exclusive_group()
    start.add_argument("--run", action="store_true")
    start.add_argument("--pull", action="store_true")
    args = cli.parse_args()
    root = args.root.resolve()
    cmd, spec, cache = command(args.profile, root, args.image)
    if args.pull:
        subprocess.run(["podman", "pull", spec["ref"]], check=True)
        return
    print(shlex.join(cmd), flush=True)
    if not args.run:
        return
    actual = subprocess.check_output(["podman", "image", "inspect", "--format", "{{.Id}}",
                                      args.image or spec["ref"]], text=True).strip()
    if actual != spec["id"]:
        sys.exit("Wrong image ID")
    if not (root / PROFILES[args.profile]).is_dir():
        sys.exit("Missing model directory")
    if args.profile == "glimmer":
        if not (root / "glimmer-build/build/gufo").is_file():
            sys.exit("Build Glimmer first")
        for folder in ("model", "assistant"):
            if not (root / "glimmer" / folder / "model.safetensors.index.json").is_file():
                sys.exit(f"Missing Glimmer {folder} index")
    if cache is not None:
        cache.mkdir(parents=True, exist_ok=True)
    if PROFILES[args.profile] != "nano":
        os.execvp(cmd[0], cmd)
    if not (root / build(args.profile) / "gufo-build/gufo").is_file():
        sys.exit("Build Nano first")
    # A unique ID lets the guard target only this invocation.
    cid = root / f"cid-{os.getpid()}-{time.time_ns()}"
    cmd[2:2] = ["--cidfile", str(cid)]
    with subprocess.Popen(cmd) as proc:
        try:
            while proc.poll() is None:
                if cid.is_file() and available() < 400:
                    ident = cid.read_text().strip()
                    if len(ident) == 64:
                        print("Nano guard: MemAvailable below 400 MiB", file=sys.stderr)
                        subprocess.run(["podman", "kill", ident], check=True)
                        break
                time.sleep(1)
        except KeyboardInterrupt:
            pass  # Podman receives SIGINT in the same foreground process group.
        sys.exit(proc.wait())


if __name__ == "__main__":
    main()
