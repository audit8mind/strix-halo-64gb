# Building Glimmer

Start with [host setup](../../system.md). Run from the repository root in Bash
with GNU tar. The build creates `$LAB/glimmer-build` and stops if it already exists.

```sh
python3 scripts/assets.py fetch glimmer-sources "$LAB"
python3 scripts/serve.py glimmer "$LAB" --pull
bash engines/glimmer/build.sh "$LAB"
```

| Component | Tested revision |
| --- | --- |
| [Gufo](https://github.com/gufo-org/gufo/tree/107c2c2f88de1d6c2a7df130b3b9b8edcbd6d816) | Development build `107c2c2f`, extension API 0.3.122 |
| [muse_glimmer](https://github.com/franzmoca/muse-glimmer-gufo-extension/tree/d6bc049e7ff9d79e1bdecddce76cac5cfae0d214) | v0.1.0, `d6bc049e`, requires API ≥0.3.116 |
| [Target](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4/tree/a40eef960bfbb0afd41ced4ba1fc168f46d968bf) | Original Meta INT4 safetensors |
| [Assistant](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-INT4-assistant/tree/1966a87abdb368b106ae19d1382667ecf6d0b928) | Matching DFlash-2 weights |

The [build script](build.sh) checks both archive hashes and the SDK image ID.
It uses the [Nano SDK environment](../nano/sdk.sh) with Glimmer's own
[HIP build](compile.sh). No local patches. The build container runs offline
with four Ninja jobs, five CPUs, a 10 GiB memory limit and no GPU devices.
For a local image alias, skip the pull and set `LOCAL_IMAGE` as in the host guide.

The recorded binary SHA-256 was
`ccc5899a8dee9db954ee489d152e22922871baa895b88bfe467712ba2eba16a5`.
Seven extension CPU tests passed in a separate test tree. A clean rebuild
from this checkout remains open. [Verification](../../verification.md)

[Fetch the model and start Glimmer](../../profiles/glimmer.md)
