# NemoChonk Nano · Crucible 0.62.0

28–29 December 2026 · 64 GB · Radeon 8060S · original MXFP4 safetensors

For two alternating long conversations, start with two streams and
session replay. Four streams let more clients submit work together.
They share the same pool and can evict one another's prefixes.

[Replay measurements](../benchmarks/nano-crucible-replay.md) ·
[Four streams](../benchmarks/nano-crucible-concurrency.md) ·
[Earlier 0.56.0 run](../benchmarks/crucible-nano.md)

## Install on Linux

Use a clean directory and a shell on the [inference host](../system.md).
Check that your user can access `/dev/kfd` and the render device.
The prebuilt [gfx1151 release](https://github.com/jaedync/crucible-strix-halo/releases/tag/v0.62.0)
identifies commit `426f5d820ae3f7e1a8c32e200d4fd411088319a7`.
No compiler is needed for this path.

```sh
set -e
mkdir -p "$HOME/nano-062"
cd "$HOME/nano-062"
archive=crucible-v0.62.0-linux-x86_64-gfx1151.tar.gz
curl -fL --retry 3 -o "$archive" \
  "https://github.com/jaedync/crucible-strix-halo/releases/download/v0.62.0/$archive"
echo "fefbb9e6c0295478d4b16df37fcf93ea94e19aab5636b7ebbeabb932cd8740d2  $archive" | sha256sum -c -
tar -xzf "$archive"
./crucible doctor
```

The runs used an existing private ROCm runtime. If ROCm 10.2 is
missing, the [release setup](https://github.com/jaedync/crucible-strix-halo/blob/426f5d820ae3f7e1a8c32e200d4fd411088319a7/docs/QUICKSTART.md)
offers `./crucible setup --yes --model none --private-runtime yes`.
This saves user settings. Use a separate account if you already have
a configured installation. The [isolated build](../engines/crucible/rocm-10.2-build.md)
is optional.

Use the Hugging Face CLI (`hf`) to fetch the [original preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/9cd610c3f4de49ebdaed5ca745acee74757713d6).
Check model terms and disk space first. The checkpoint contains four
shards, an index, `params.json` and `tekken.json`. Use a clean model
directory without additional sidecars. If `hf` is missing, install it
in a virtual environment with `python3 -m venv hf-env`, then
`hf-env/bin/python -m pip install huggingface_hub` and use
`hf-env/bin/hf` below.

```sh
model="$PWD/nano"
hf download mistralai/NemoChonk-Nano-95B-A7B-Preview \
  --revision 9cd610c3f4de49ebdaed5ca745acee74757713d6 --local-dir "$model"
```

## Serve

Keep the same shell. Check [available memory](../system.md#crucible-admission)
before starting. Run one profile at a time. These are text runs with
MTP and automatic draft scheduling.

```sh
streams=2
CRUCIBLE_NEMO_TRUNK=native_prefill=off ./crucible serve "$model" \
  --no-update-check --host 127.0.0.1 --port 8080 \
  --streams "$streams" --ctx 393216 --kv-min-segments 8 --fit off --no-vision \
  --host-reserve-mib 2048 --admission-reserve-mib 2048 \
  --conversation-cache-mib 512 --session-replay 1 --slot-resume 1 \
  --max-thinking-tokens 32768 --log-prefix-cache --lookup 7
```

Use `streams=4` for the four-stream test. Here `--ctx` is **per stream**.
The 512 MiB host conversation cache and the GPU KV pool have separate
budgets. The reserve flags set the two checks to the same 2 GiB allowance.
Count it once in the admission total.

| Streams | Estimated device bytes at eight segments | Total with cache and reserve |
| ---: | ---: | ---: |
| 2 | 58,710,197,952 | 57.21 GiB |
| 4 | 59,400,985,280 | 57.85 GiB |

These are admission estimates. They include about 542 MiB of host
checkpoint budget with overhead. Leave room for the OS and other work.
A successful start cannot protect against later host allocations.

## Check from a second shell

```sh
curl -fsS http://127.0.0.1:8080/v1/models
curl -fsS http://127.0.0.1:8080/v1/crucible/kv-pool
```

Confirm the startup version, stream count, 393,216 positions per
stream and the pool's allocated and maximum segments. For a remote
client forward the loopback port with `ssh -N -L 8080:127.0.0.1:8080 user@server`
on the workstation. Use your own SSH destination. Stop the foreground
server with Ctrl+C.

For repeated turns preserve the original message order, assistant
content, `reasoning_content` and tool calls. Compare
`usage.prompt_tokens_details.cached_tokens` with `usage.prompt_tokens`
on the next request. Keep the engine log for TTFT and prefill counts.
A matching model ID alone does not establish which backend handled a turn.
