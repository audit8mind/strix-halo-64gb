# NemoChonk Nano · Gufo Elastic

1 January 2027 · Experimental Linux build · 64 GB

Four logical sessions can each address 786,432 tokens. They share **one
768K state budget**. Gufo reported 9,059,696,640 bytes (8.4375 GiB) and
`full_context_sessions=1`. Leave room for other live sessions, output
and page rounding. A 768K main prompt and a 64K reviewer exceed this pool.

The [coding run](../benchmarks/gufo-nano/agent.md) reached 593,663 input
tokens. Short synthetic requests reached four active lanes. Those are
separate observations. For the packaged release use [Standard](nano-gufo.md).

## Build

Use the [same model files](nano-gufo.md#files-for-both-profiles).
This is [PR #2584](https://github.com/gufo-org/gufo/pull/2584) at
`69d7497` with a small [ranking backport](../engines/gufo-nano/nano-rank.patch).
The PR and its parent identify as 0.45.0 development builds. The newer
release uses a different scheduler. Apply the patch to the pinned PR only.

Follow the [source prerequisites](https://github.com/gufo-org/gufo/blob/69d7497d65e043cf9f23175f1f5937af9e0a39a6/docs/install/source.md)
for CMake, Ninja, C++20, Rust, ROCm HIP and the host libraries.
The checkout pins Rust 1.100.1. CMake requires XRT headers and coreutil
even for this GPU build. Set `XILINX_XRT` for a nonstandard prefix.
The [clean build](../verification.md#gufo-clean-build) used GCC 16.2,
ROCm 10.1, XRT 2.26 and vendored Cargo dependencies in a Nix SDK
container. Its executable matched the one that served the agent run
byte for byte. For the portable CMake commands below, configure the HIP
environment and provide access to Cargo dependencies. A build using
distribution packages alone remains unverified.

In Bash from the repository root, after downloading the files above:

```bash
set -euo pipefail
repo=$PWD
cd .local/nano-lab
test ! -e gufo
git init gufo
cd gufo
git remote add origin https://github.com/gufo-org/gufo.git
base=69d7497d65e043cf9f23175f1f5937af9e0a39a6
release=bfb658d4fc406042e2bac270613df935a41678f9
git fetch --depth=1 origin "$base" "$release"
git -c core.autocrlf=false checkout --detach "$base"
test "$(git rev-parse HEAD)" = "$base"
nano=src/models/nemochonk_nano
patch="$repo/engines/gufo-nano/nano-rank.patch"
git apply --check "$patch"
git -c core.autocrlf=false apply "$patch"
git show "$release:$nano/expert_rank.inc" > "$nano/expert_rank.inc"
echo "f015fbecc98ca5b8249f5e30035a44cfef162cba69d257823570df5c4cb8e6fc  $nano/expert_rank.inc" | sha256sum -c -
echo "b1ad9b86368c1967d45b30d923a6ad720ea58ab291238bd23f6a54b8117f7fbc  $nano/nemochonk_engine.cpp" | sha256sum -c -
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DENGINE_ENABLE_HIP=ON -DCMAKE_HIP_ARCHITECTURES=gfx1151 -DGPU_TARGETS=gfx1151 \
  "-DCMAKE_HIP_STANDARD_LIBRARIES=-lstdc++ -lm" \
  -DGUFO_EXTENSIONS=nemochonk_nano -DGUFO_REVISION="$base+nano-rank046"
cmake --build build --target gufo --parallel 4
cd ..
gufo=$PWD/gufo/build/gufo
"$gufo" --version
bash "$repo/engines/gufo-nano/serve.sh" elastic "$gufo"
```

For an unranked control, use a separate checkout of the same PR. Skip
the patch, table and two file checks, and use `-DGUFO_REVISION="$base"`.
Keep both trees separate. A changed checkout or missing table invalidates
the comparison. [Source pins](../sources.json) · [Attribution](../NOTICE.md)

## Verify the running profile

Use the [Standard health checks](nano-gufo.md#start-and-check). Expect
four slots, MTP, vision, `event=sessions_share_state` and
`expert seed (built-in ranking)`. The ranked agent run loaded 10,968
entries in 34.14 GiB. An unranked build reports interleaved seeding.
The 14,336-entry table orders the 512 experts in each of 28 routed
layers for the cache. Every expert remains selectable by the model.

For Pi, set the logical context to 786,432 and keep the served model ID
unchanged. A client advertising 512K can compact earlier. A
`ram_budget_below_context` warning is expected with 1 GiB of checkpoints.
Gufo estimated coverage of 90,366 tokens on this start. A continuing
session can use much more live state. A changed history may require a
long prefill. Restart recovery and resumption after a forced eviction
remain unverified.

[Cache sizing, branching and concurrent measurements](../benchmarks/gufo-nano/README.md)
