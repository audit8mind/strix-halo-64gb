#!/usr/bin/env bash
# Run from a fresh, patched Crucible v0.62.0 checkout on Linux.
set -euo pipefail
umask 077
mode=${1:-compact384}
case "$mode" in
    compact384) def=-DCRUCIBLE_NEMO_MAIN_EXPERTS=384 ;;
    masked512) def=-DCRUCIBLE_NEMO_MASKED_REFERENCE=1 ;;
    stock512) def=-DCRUCIBLE_NEMO_MAIN_EXPERTS=512 ;;
    *) echo "Expected compact384, masked512 or stock512" >&2; exit 2 ;;
esac
base=426f5d820ae3f7e1a8c32e200d4fd411088319a7
test "$(git rev-parse HEAD)" = "$base"
test -f tools/diet/checkpoint.sha256
here=$(cd "$(dirname "$0")" && pwd)
git apply --reverse --check "$here/native-k384.patch"
sdk=$(rocm-sdk path --root)
test -x "$sdk/bin/hipcc"
out="$PWD/local-$mode"
mkdir "$out"
cmake -S . -B "$out" -DCMAKE_BUILD_TYPE=Release \
    -DROCM_PATH="$sdk" -DHIPCC="$sdk/bin/hipcc" -DGPU_ARCH=gfx1151 \
    -DNEMOCHONK_PREFILL_16K=ON -DCMAKE_CXX_FLAGS="$def" \
    -DCRUCIBLE_HIP_FLAGS="-O3 $def"
cmake --build "$out" --target crucible_plugin_nemochonk -j 1
plugin="$out/lib/libcrucible_nemochonk.so"
test -s "$plugin"
readelf -d "$plugin" | grep libamdhip64
export CARGO_TARGET_DIR="$out/rust" CARGO_BUILD_JOBS=1
export NEMO_PACKAGE="$mode" CRUCIBLE_GIT_SHA="$base"
NEMO_PLUGIN_SHA=$(sha256sum "$plugin" | cut -d' ' -f1)
export NEMO_PLUGIN_SHA
cargo build --locked --release --manifest-path rust/Cargo.toml -p crucible-server --bin crucible
mkdir -p "$out/bin"
cp "$out/rust/release/crucible" "$out/bin/"
(cd "$out" && sha256sum bin/crucible lib/libcrucible_nemochonk.so > SHA256SUMS)
echo "Built $mode in $out"
