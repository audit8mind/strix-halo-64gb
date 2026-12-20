#!/bin/sh
set -eu
. /work/env.sh
B=/work/build
mkdir -p /work/home /work/cargo-home /work/bin
ln -sf "$CC" /work/bin/cc
ln -sf "$CXX" /work/bin/c++
export CARGO_HOME=/work/cargo-home CARGO_BUILD_JOBS=3
cat > "$CARGO_HOME/config.toml" <<CFG
[source.crates-io]
replace-with = "vendored-sources"
[source.vendored-sources]
directory = "$CARGO_VENDOR"
[net]
offline = true
CFG
sed -e '/^set(CMAKE_BUILD_TYPE /d' -e '/^set(CMAKE_HIP_ARCHITECTURES /d' -e '/^set(GUFO_SDK_/d' "$GUFO_SDK_DIR/profile.cmake" > /work/profile-local.cmake
"$CMAKE" -S /work/src/gufo -B "$B" -G Ninja -C /work/profile-local.cmake -DCMAKE_MAKE_PROGRAM="$NINJA" \
 -DCMAKE_BUILD_TYPE=Release -DENGINE_ENABLE_HIP=ON -DCMAKE_HIP_ARCHITECTURES=gfx1151 -DGPU_TARGETS=gfx1151 \
 "-DCMAKE_HIP_STANDARD_LIBRARIES=-lstdc++ -lm" -DGUFO_EXTENSIONS=muse_glimmer -DGUFO_EXTENSION_DIRS=/work/src/extension \
 -DGUFO_REVISION=107c2c2f88de1d6c2a7df130b3b9b8edcbd6d816 -DGUFO_EXTENSION_DIR_REVISIONS=d6bc049e7ff9d79e1bdecddce76cac5cfae0d214
nice -n 18 "$NINJA" -C "$B" -j "${1:-4}" gufo
