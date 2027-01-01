# NemoChonk Nano · Gufo Standard

31 December 2026 – 1 January 2027 · Linux x86-64 · Radeon 8060S

Start here for a main agent and an occasional reviewer. Gufo 0.46.0 runs
the full UD-Q4_K_XL model with 512 experts per routed layer. It streams
experts from NVMe and uses spare memory to keep frequently needed weights
resident. Two 524,288-token slots leave more room for that cache than three.

One completed request reached **507,590 prompt tokens** with the 256 MiB
HTTP limit below. An earlier run with the original 128 MiB limit reached
507,915. We did not fill two slots together. See the [slot comparison](../benchmarks/gufo-nano/README.md)
and [experimental shared pool](nano-elastic.md).

## Files for both profiles

Follow the [host setup](../system.md). Check GPU access with `ls -l /dev/kfd /dev/dri/renderD*` and `id`. Use a local NVMe and leave space for about
60.3 GB of model files plus the runtime. Keep other inference servers off
the GPU during reproduction. The commands use Bash, curl, Git, sha256sum
and a current Hugging Face CLI (`hf`). Run from the root of this repository.

```bash
set -euo pipefail
repo=$PWD
mkdir -p .local/nano-lab
cd .local/nano-lab
archive=gufo-v0.46.0-linux-x86_64.tar.gz
curl -fL -o "$archive" "https://github.com/gufo-org/gufo/releases/download/v0.46.0/$archive"
hf download unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF \
  UD-Q4_K_XL/NemoChonk-Nano-95B-A7B-Preview-UD-Q4_K_XL-0000{1,2}-of-00002.gguf \
  'mtp-NemoChonk-Nano-95B-A7B-Preview-Q8_0.gguf' 'mmproj-BF16.gguf' \
  --revision 25d0e9572ce7fec24a70273d1b1e745f5f052290 \
  --local-dir .
sha256sum -c "$repo/engines/gufo-nano/SHA256SUMS"
tar -xzf "$archive"
./gufo-v0.46.0-linux-x86_64/bin/gufo diagnose
```

All five [checksums](../engines/gufo-nano/SHA256SUMS) must pass. Keep the
[release](https://github.com/gufo-org/gufo/releases/tag/v0.46.0) directory intact.
The launcher uses its bundled ROCm 10.1 runtime. Keep both
[weight shards](https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/25d0e9572ce7fec24a70273d1b1e745f5f052290)
together. Pass only the first shard to Gufo. See [licences](../NOTICE.md).

## Start and check

From `.local/nano-lab`, in the same shell:

```bash
gufo=$PWD/gufo-v0.46.0-linux-x86_64/bin/gufo
bash "$repo/engines/gufo-nano/serve.sh" standard "$gufo"
```

The [launcher](../engines/gufo-nano/serve.sh) binds to loopback only.
It enables Q8_0 MTP, the BF16 projector, automatic expert allocation,
512 MiB of RAM checkpoints and a 256 MiB request limit. No disk checkpoints.
Watch for the expert seed and cache configuration in the startup log.
One start loaded 10,124 entries in 31.51 GiB. The grant varies with free RAM.

In a second shell on the server:

```bash
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/v1/models
curl -fsS http://127.0.0.1:8080/props
curl -fsS http://127.0.0.1:8080/slots
```

Check the served name `nemochonk-nano-95b-a7b-preview` and two slots.
Use an SSH tunnel for a remote client. For example, run
`ssh -N -L 8080:127.0.0.1:8080 user@server` on the client and configure
its OpenAI-compatible base URL as `http://127.0.0.1:8080/v1`.
Set the client context limit to 524,288 and leave space for generation.

## Large requests

A request can fit in tokens and still exceed the HTTP limit. The original
limit rejected a declared 140,653,581-byte body with HTTP 413. The updated
limit accepted a synthetic body of that size and Nano identified six red
images. This checks the transport and a simple vision task. Images in JSON
also cost bytes on each subsequent turn.

Changing an old tool result can invalidate a live prefix. In a separate
three-screen Pi test, rotating the earlier images reused 0 of 1,345 tokens.
Keeping the previous image blocks intact reused 1,317 of 1,432. The latter
request was larger. Check both serialized bytes and fresh tokens before
increasing a cache budget. The client experiment is separate from Gufo.
