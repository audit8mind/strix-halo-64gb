# NemoChonk Diet K384 · llama.cpp Vulkan

29 December 2026 · Ryzen AI Max+ 395 · Radeon 8060S · 64 GB

Start with text on one slot. The four-slot profile below also loaded
the BF16 image projector. [Measurements](../benchmarks/nano-diet-vulkan.md)
cover six text layouts and one image request.

K384 means **384 routed experts per MoE layer**, ten selected per token.
It does not specify a context size. The [Diet GGUF](https://huggingface.co/JackAgentLead/NemoChonk-Diet-95B-A7B-K384-GGUF/tree/bf7de48fd81b675c9a27ad6face767cd93fc871f)
mixes tensor types, including IQ2 and IQ3 for experts. Use this file
with llama.cpp. [Crucible](nano-crucible-062.md) uses the original
Nano safetensors. No external drafter was configured for these Vulkan runs.

## Headless setup

Use a Linux shell on the inference machine. Check [host memory and GPU
permissions](../system.md#memory) first. Start with other model servers
stopped and an unused loopback port. Allow at least 30 GiB for both model
files plus extra space for the build. Keep the same Bash shell for each step.

```sh
sudo apt install git cmake build-essential curl libvulkan-dev mesa-vulkan-drivers glslc vulkan-tools
vulkaninfo --summary
```

Look for the Radeon 8060S. A software device alone is insufficient.
No desktop session or ROCm installation is required. The reference
build used GCC 15.2, the installed Vulkan loader and
[Vulkan-Headers](https://github.com/KhronosGroup/Vulkan-Headers/tree/b32b336a4e540ca06c830c48deee337b6f5bca20).
The commands use the distribution's development package for the loader.

## Build

```sh
set -e
root="$HOME/nano-vulkan"
mkdir -p "$root"
cd "$root"
git clone https://github.com/KhronosGroup/Vulkan-Headers.git headers
git -C headers checkout --detach b32b336a4e540ca06c830c48deee337b6f5bca20
git clone https://github.com/ggml-org/llama.cpp.git
git -C llama.cpp checkout --detach 52df7c2ec049388326a0c898f5505a6d41b52dd3
cmake -S llama.cpp -B build -DCMAKE_BUILD_TYPE=Release \
  -DGGML_VULKAN=ON -DGGML_NATIVE=ON -DBUILD_SHARED_LIBS=ON \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
  -DLLAMA_BUILD_TOOLS=ON -DLLAMA_CURL=OFF -DVulkan_INCLUDE_DIR="$root/headers/include"
cmake --build build --target llama-server llama-cli -j 8
build/bin/llama-server --version
```

Check the [commit](https://github.com/ggml-org/llama.cpp/tree/52df7c2ec049388326a0c898f5505a6d41b52dd3)
rather than the build number. Our shallow clone reported build 1.

## Weights

```sh
base=https://huggingface.co/JackAgentLead/NemoChonk-Diet-95B-A7B-K384-GGUF/resolve/bf7de48fd81b675c9a27ad6face767cd93fc871f
model=NemoChonk-Diet-95B-A7B-K384.gguf
projector=mmproj-NemoChonk-Nano-95B-A7B-Preview-BF16.gguf
curl -fL --retry 3 -C - -o "$model" "$base/$model"
echo "c30232d18bf07e250c317068ba78d06c165a50046bd8910aa406f8aebb79c037  $model" | sha256sum -c -
```

For vision, also download the projector.

```sh
curl -fL --retry 3 -C - -o "$projector" "$base/$projector"
echo "73afb1538d1e1d8a46d317aab9096f86b02ca5f00cb0146cf77f840000cd74cf  $projector" | sha256sum -c -
```

## Serve

```sh
slots=1
per_slot=524288
extra=()
build/bin/llama-server -m "$model" --host 127.0.0.1 --port 8080 \
  -c "$((slots * per_slot))" -np "$slots" -fa on -ctk q8_0 -ctv q4_0 \
  -ngl 99 --n-cpu-moe 0 --jinja --reasoning-effort high \
  --alias nemochonk-nano-95b-a7b-preview "${extra[@]}"
```

For four text slots change `slots=1` to `slots=4`. For the running
vision configuration also replace `extra=()` with `extra=(--mmproj "$projector")`.
For the historical image test change the server reasoning setting to `off`.
Stop your foreground server with Ctrl+C before changing layouts.

Here `-c` is the total capacity. Confirm Vulkan offload to the Radeon,
`n_slots`, `n_ctx_slot` and `kv_unified = 'false'` in the log. Four
512K slots take `-c 2097152 -np 4`. With vision, also check for
`loaded multimodal model`. The alias alone cannot identify the engine.

In a second shell on the server check readiness with
`curl -fsS http://127.0.0.1:8080/health` and list models with
`curl -fsS http://127.0.0.1:8080/v1/models`. To connect from a workstation
run `ssh -N -L 8080:127.0.0.1:8080 user@server` there, replacing the SSH
destination. Leave that tunnel open and use `http://127.0.0.1:8080/v1`
as the client base URL. Keep the unauthenticated server on loopback.
