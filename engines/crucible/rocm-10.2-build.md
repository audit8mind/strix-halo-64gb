# Isolated ROCm 10.2 build · gfx1151

29 December 2026 · Linux x86-64 · Radeon 8060S

For inference with the [0.62.0 release](../../profiles/nano-crucible-062.md)
use its runtime. This page is for building the CLI and Nano plugin.
The Python environment keeps the compiler and libraries separate from
system ROCm. It still uses the host kernel driver.

## Toolchain

The reference build used Python 3.14, a C++20 compiler, CMake 3.22 or
newer, Git, Cargo and Rust 1.91 or newer. Install the host build tools
and Python venv support first. Run the following in Bash as a regular
user from a new directory.

```sh
set -e
python3.14 -m venv sdk
. sdk/bin/activate
index=https://stable.repo.amd.com/rocm/whl-next
python -m pip install \
  -f "$index/rocm/" -f "$index/rocm-sdk-core/" \
  -f "$index/rocm-sdk-libraries/" -f "$index/rocm-sdk-devel/" \
  -f "$index/rocm-sdk-device-gfx1151/" \
  rocm==10.2.0 rocm-sdk-core==10.2.0 rocm-sdk-libraries==10.2.0 \
  rocm-sdk-devel==10.2.0 rocm-sdk-device-gfx1151==10.2.0
rocm-sdk init
sdk_root="$(rocm-sdk path --root)"
test -x "$sdk_root/bin/hipcc"
test -f "$sdk_root/lib/libamdhip64.so.7"
```

The `rocm` package provides `rocm-sdk`. The device wheel supplies
the gfx1151 files. Initialization assembles the development tree.
Check that `sdk_root` points inside the virtual environment.

## Build two targets

```sh
git clone --branch v0.62.0 https://github.com/jaedync/crucible-strix-halo.git src
test "$(git -C src rev-parse HEAD)" = 426f5d820ae3f7e1a8c32e200d4fd411088319a7
cmake -S src -B build -DCMAKE_BUILD_TYPE=Release \
  -DROCM_PATH="$sdk_root" -DHIPCC="$sdk_root/bin/hipcc" \
  -DGPU_ARCH=gfx1151 -DCRUCIBLE_BUILD_JOBS=1
cmake --build build --target crucible crucible_plugin_nemochonk -j 1
test -x build/bin/crucible
readelf -d build/lib/libcrucible_nemochonk.so | grep -E 'RUNPATH|libamdhip64'
deactivate
```

Keep the environment in place. The plugin's runpath includes the SDK
library directory. Moving the environment can break loading.

The existing reference build produced both targets. Its CMake cache
points to the environment's `hipcc` and `gfx1151`. The plugin records
`libamdhip64.so.7` and a runpath into that environment. An unrestricted
`all` build encountered a host compilation failure in `modular_link_smoke`
with the HIP headers. Building the named targets bypasses that check.

The commands above reconstruct the build against the
[upstream revision](https://github.com/jaedync/crucible-strix-halo/tree/426f5d820ae3f7e1a8c32e200d4fd411088319a7).
The reference workspace had local changes. A fresh unmodified checkout
and an inference run with these new binaries remain unverified.
All published 0.62.0 performance figures use the prebuilt release.
