# Native K384 for Crucible · experimental patch

29 December 2026 · Ubuntu x86-64 · Ryzen AI Max+ 395 · gfx1151

The [patch](native-k384.patch) targets [Crucible v0.62.0](https://github.com/jaedync/crucible-strix-halo/tree/426f5d820ae3f7e1a8c32e200d4fd411088319a7).
Upstream 0.62.0 alone cannot run this profile. The server version
string alone cannot identify the build. Record the plugin hash and mode.

**Start here** if you need [four streams](../../../profiles/nano-native-k384.md).
For the unmodified engine use the [original Nano profile](../../../profiles/nano-crucible-062.md).
For GGUF inference use [llama.cpp Vulkan](../../../profiles/nano-diet-vulkan.md).

## Inputs

Run the [host checks](../../../system.md#memory) first. Budget roughly
86 GiB for model inputs alone, plus space for the SDK and build tree.
The server runs the original MXFP4 checkpoint. The GGUF supplies the
selection of experts during extraction only.

The reference system used Ubuntu 26.04 x86-64, GCC 15.2, CMake 4.2.3,
Python 3.14 and Rust/Cargo 1.93.1. On a minimal Ubuntu 26.04 host,
install the following packages before creating the virtual environment.

```sh
sudo apt install build-essential binutils cmake git curl python3.14-venv \
  rustc cargo libjpeg-dev libwebp-dev zlib1g-dev pkg-config
rustc --version
cargo --version
cmake --version
```

Crucible requires Rust 1.91+ and CMake 3.22+. Check the versions if
using another distribution. Follow just the
[ROCm 10.2 toolchain section](../rocm-10.2-build.md#toolchain).
Let `rocm-sdk init` finish
before querying the SDK path. Keep the environment active.

Return to this repository's root in the same Bash shell. Use a fresh work
directory. Install the Hugging Face CLI in a separate environment if
necessary. Review the [model terms](../../../NOTICE.md) before fetching.

```sh
set -euo pipefail
umask 077
kit="$PWD/engines/crucible/native-k384"
work="$HOME/nano-native"
mkdir "$work"
cd "$work"
git clone --branch v0.62.0 https://github.com/jaedync/crucible-strix-halo.git src
cd src
test "$(git rev-parse HEAD)" = 426f5d820ae3f7e1a8c32e200d4fd411088319a7
git apply --check "$kit/native-k384.patch"
git apply "$kit/native-k384.patch"
python3 -B tools/diet/wiring.py
```

If the [pinned files](../../../sources.json) already exist, set `model`
and `diet` to those absolute paths and skip both downloads.

```sh
model="$work/NemoChonk-Nano-95B-A7B-Preview"
diet="$work/NemoChonk-Diet-95B-A7B-K384.gguf"
hf download mistralai/NemoChonk-Nano-95B-A7B-Preview \
  --revision 9cd610c3f4de49ebdaed5ca745acee74757713d6 --local-dir "$model"
hf download JackAgentLead/NemoChonk-Diet-95B-A7B-K384-GGUF \
  NemoChonk-Diet-95B-A7B-K384.gguf \
  --revision bf7de48fd81b675c9a27ad6face767cd93fc871f --local-dir "$work"
```

## Recover the map

```sh
map="$work/experts.json"
python3 -B "$kit/extract.py" "$model" "$diet" "$map"
bash tools/diet/host-tests.sh "$model" "$map"
```

The extractor reads all eight input files. A hash mismatch stops it
before it writes a map. The host tests end with `Host checks passed`.
Check for 60,861 tensor headers and 672 routing checks in each mode.
Only `compact384` should report `dropped=14336`.

The [extractor](extract.py) hashes the GGUF and seven native files.
It reads 28 pairs of gate matrices, expands BF16 into F32 and matches
each GGUF row to exactly one original row. It checks the corresponding
bias bits and keeps the GGUF order. The native offsets start **after**
the eight-byte length and JSON header. An earlier reader used the wrong
origin and falsely reported a mismatch.

The expected result is 384 unique matches in each of 28 layers.

| SHA-256 | Value |
| --- | --- |
| Ordered ID payload | `b175fd85f7451f5e9add4ee3241612ad7aa4ac24acf7f5b6464fc757ca88ba15` |
| Generated JSON, 40,972 bytes | `0e8507ba24c2ad8f272222176360d36367558c23f9b1cfbc536b473c65d270df` |

The public file contains just the payload hash and mapping. Its envelope
differs from the one used in the trial. Both C++ and Rust pin the new
file. Formatting changes invalidate it. If a check fails, verify the
revisions and use a new output path. Do not relax the pins.

## Build and verify

```sh
bash "$kit/build.sh" compact384
pkg="$PWD/local-compact384"
(cd "$pkg" && sha256sum -c SHA256SUMS)
export CRUCIBLE_PLUGIN_DIR="$pkg/lib"
export CRUCIBLE_NEMO_EXPERT_MAP="$map"
export CRUCIBLE_NEMO_TRUNK=native_prefill=all
unset CRUCIBLE_ROUTER_BIAS CRUCIBLE_EXACT
ldd "$pkg/bin/crucible"
ldd "$pkg/lib/libcrucible_nemochonk.so"
"$pkg/bin/crucible" diet-check "$model" --full
```

Resolve any `not found` entries before launch. The CLI needs the
distribution's codec libraries. The plugin should resolve `libamdhip64.so.7`
inside the new SDK. Cargo may need network access on its first build.
If a build fails, keep its logs and move the incomplete `local-compact384`
directory aside before retrying. The script refuses to overwrite it.

The [build script](build.sh) sets the same mode for C++ and HIP,
then compiles the plugin digest into the Rust CLI. Each mode gets a
fresh build directory. Keep the SDK in place. `diet-check` verifies
files and simulates admission, including a fictitious larger host. It
does not establish that your GPU can allocate the requested pool.
Startup reads about 63 GB of checkpoint data for verification before
loading the plugin. Use the [launch instructions](../../../profiles/nano-native-k384.md)
in the same shell.

## Controls and validation

| Build argument | Main path | Use |
| --- | --- | --- |
| `stock512` | All original experts | Unpruned control built from the patched tree |
| `masked512` | All weights, excluded original biases masked | Same selection as compact, original coordinates |
| `compact384` | 384 retained per layer, padded gate stride 512 | Profile under test |

For optional controls build each in isolation and point the plugin
directory to that mode. Unset `CRUCIBLE_NEMO_EXPERT_MAP` for stock.
Keep separate state directories. Masked and stock may exceed the
available memory. All modes retain the original 512-expert MTP draft.

Compact skips 14,336 tensors after validating the complete schema.
The loader zeros unused gate rows and masks their biases. W2 packers
skip padding instead of writing to a shared dummy buffer. The host
test exercises all three plans, including 672 routing checks per mode,
original-coordinate IDs and mixtures for top 1, 10 and 32.

On the original build, five short GPU comparisons covered packed text,
exact text, packed full native prefill, MTP and vision separately.
Across those pairs 11,200 ranked original IDs and the final-logit
hashes matched the masked control. Each used six input IDs
`[1, 3, 1050, 1043, 1050, 4]` and two forced steps, `1052` and `1046`.
The diagnostic reference staged selected experts per
step to fit memory. It was a separate instrumented build. Its harness
is not included. The unmasked control changed routes. **No quality
equivalence to stock512 was established.**

## Reproduction boundary

The original measurements used an earlier package with vendored Rust
dependencies and static codecs. The [clean checkout check](../../../verification.md#native-k384--29-december-2026)
used the patch here, the reduced map envelope, locked Cargo dependencies
and dynamically linked Ubuntu codecs. It built and loaded the compact
plugin on gfx1151. The named targets avoid the
[full-build issue](../rocm-10.2-build.md).

Only the host tests ran all three modes in the new checkout. The earlier
GPU route and logit comparisons were not repeated. No model files,
compiled plugins or extracted ID list are included.

Crucible © 2026 jaedync · [Apache 2.0](LICENSE.crucible) ·
[Upstream notices](NOTICE.crucible). Audit8Mind changes are marked in
the patch. See [sources and terms](../../../NOTICE.md).
