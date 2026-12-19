#!/bin/sh
# Runs inside the pinned image without network access or GPU devices.
set -eu
. /work/env.sh
export CARGO_HOME=/work/cargo-home
export CARGO_BUILD_JOBS=${CARGO_BUILD_JOBS:-2}
mkdir -p /work/home /work/bin "$CARGO_HOME"
ln -sf "$CC" /work/bin/cc
ln -sf "$CXX" /work/bin/c++
cat > "$CARGO_HOME/config.toml" <<CFG
[source.crates-io]
replace-with = "vendored-sources"
[source.vendored-sources]
directory = "$CARGO_VENDOR"
[net]
offline = true
CFG
"$CXX" -O1 -std=c++23 ext-active/tests/options_test.cpp -o options_test
./options_test
sed -e '/^set(CMAKE_BUILD_TYPE /d' -e '/^set(CMAKE_HIP_ARCHITECTURES /d' -e '/^set(GUFO_SDK_/d' \
    "$GUFO_SDK_DIR/profile.cmake" > profile-local.cmake
"$CMAKE" -S /work/gufo-src -B /work/gufo-build -G Ninja -C /work/profile-local.cmake \
    -DCMAKE_MAKE_PROGRAM="$NINJA" -DCMAKE_BUILD_TYPE=Release -DENGINE_ENABLE_HIP=ON \
    -DCMAKE_HIP_ARCHITECTURES=gfx1151 -DGPU_TARGETS=gfx1151 \
    "-DCMAKE_HIP_STANDARD_LIBRARIES=-lstdc++ -lm" \
    "-DGUFO_EXTENSIONS=qwen;nemochonk" -DGUFO_EXTENSION_DIRS=/work/ext-active
nice -n 19 "$NINJA" -C /work/gufo-build -j "${JOBS:-4}" gufo
/work/gufo-build/gufo serve llm --help > /work/help.txt
grep cache-ram-bytes /work/help.txt
sh /recipe/check-tools.sh
