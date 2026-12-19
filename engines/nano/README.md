# Building Nano

Start with [host setup](../../system.md). The image supplies ROCm 10.1, GCC 16.2,
HIP Clang 24 and the offline Rust dependencies. Its bundled Gufo revision is
`3803461` (extension API 0.3.111). The extension needs 0.3.113.
Build Gufo from the separate source archive.

```sh
python3 scripts/assets.py fetch sources "$LAB"
python3 scripts/serve.py nano192 "$LAB" --pull
python3 scripts/prepare.py "$LAB/sources" "$LAB/build"
bash scripts/build.sh "$LAB/build"
```

Preparation requires a new directory. It checks the two archive hashes, unpacks them with
Linux symlinks intact and checks every source tree after patching. Build again in the same
prepared directory to resume compilation. The default is four Ninja jobs.
The container has no network or GPU devices. The last steps run the option parser,
`gufo serve llm --help` and Gufo's JSON constraint test, then print the binary SHA-256.

For the **earlier build without MTP**, use the same archives and image and stop after patch 04.

```sh
python3 scripts/prepare.py "$LAB/sources" "$LAB/build-off" --historical
bash scripts/build.sh "$LAB/build-off"
```

## Source changes

[Gufo 4b866ba](https://github.com/gufo-org/gufo/tree/4b866ba6c57a04895e23dd10a449fb7618edc2fb)
gets the two-file `patches/gufo-tool-calls-without-close.patch` shipped by
[the NemoChonk extension 0.1.10](https://github.com/lucasmcoleman/nemochonk-gufo-extension/tree/5d2322a5541a0309a7679d1348c22d0f311588ed).
It accepts a tool syntax with no closing literal. The patched test fails on the original
constraint implementation. This change is upstream work.

The following [local patches](patches/) apply to the **extension**, in order.
The local Git history began with a tarball import. All 28 files matched upstream.
The IDs below identify local commits. The patch files contain the changes.

| Patch | Change |
| --- | --- |
| 01 · `6e5bcf3` | Read `NEMOCHONK_CHUNK` in the server. Upstream fixed it at 2,048 even when the oracle used a different value. |
| 02 · `342f700` | `NEMOCHONK_MTP=0` omits the draft layer and its session rows. Use `--speculative off` too. The cache layout changes. |
| 03 · `4bf4e7e` | `NEMOCHONK_EMBED=file` gathers the trunk's BF16 rows from mapped safetensors. This version requires MTP off. |
| 04 · `13bf919` | Tokenizer, prompts and comparison probe. This was the 256K build. |
| 05 · `672c6fe` | Gather draft inputs too. Two drafts introduce two stream waits per step. The GPU kernels stay unchanged. |

The extension compiles into Gufo. No runtime extension download or model conversion is needed.
The trace branch was a separate experiment. Historical README and changelog text inside
the diffs describes what was known when each commit was made.

## What the change cost

On 18 December the reference, patched device-table and patched file-backed probes produced
identical tables of 4,525 rows including the logit hashes. Seven prompts, 28–3,000 tokens,
context 4,096, chunk 256, 32 tokens with and without two drafts per prompt.
Weights dropped from 53.93 to 52.43 GiB in the file build. The mapped rows can still occupy
the Linux page cache. With less memory available, reads from the NVMe increase.

The compiler profile and Nix store paths in [sdk.sh](sdk.sh) belong to the pinned image.
The build supplies a `cc` link for Cargo. The original first build failed without it.
The full Gufo test configuration required missing OpenSSL headers, so [check-tools.sh](check-tools.sh)
links the constraint test against the built libraries directly.
