# Sources and notices

- [Crucible 0.62.0](https://github.com/jaedync/crucible-strix-halo/tree/426f5d820ae3f7e1a8c32e200d4fd411088319a7)
  and [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/52df7c2ec049388326a0c898f5505a6d41b52dd3)
  are external dependencies. The profiles link to
  [Mistral's Nano Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/9cd610c3f4de49ebdaed5ca745acee74757713d6)
  and [JackAgentLead's Diet GGUF, projector and test image](https://huggingface.co/JackAgentLead/NemoChonk-Diet-95B-A7B-K384-GGUF/tree/bf7de48fd81b675c9a27ad6face767cd93fc871f).
  Check the respective terms before use or redistribution. Model files are not included.

- The [experimental K384 patch](engines/crucible/native-k384/native-k384.patch)
  contains modified Crucible source, Copyright 2026 jaedync.
  See the [Apache 2.0 licence](engines/crucible/native-k384/LICENSE.crucible)
  and [original notices](engines/crucible/native-k384/NOTICE.crucible).
  Audit8Mind modifications are marked in the affected files.
- Nano model attribution **2026 - Mistral**. Both pinned model cards
  identify the [Mistral 5 Ecosystem Open Weight License](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/blob/9cd610c3f4de49ebdaed5ca745acee74757713d6/LICENSE.md).
  The expert selection is recovered locally from JackAgentLead's Diet
  GGUF and Mistral's native checkpoint. The Diet card credits
  [ISTA-DASLab](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF)
  as its base. No expert map or transformed weights are distributed here.
  Check the terms for your use case before serving or sharing derivatives.

- [Gufo](https://github.com/gufo-org/gufo) · [MIT notice](engines/nano/LICENSE.gufo).
  The [Nano ranking backport](engines/gufo-nano/nano-rank.patch) adapts
  [Gufo 0.46.0](https://github.com/gufo-org/gufo/blob/bfb658d4fc406042e2bac270613df935a41678f9/src/models/nemochonk_nano/nemochonk_engine.cpp#L1663-L1665)
  to [Gufo PR #2584](https://github.com/gufo-org/gufo/pull/2584),
  Copyright (c) 2026 gufo contributors. The build reads the
  [ranking table](https://github.com/gufo-org/gufo/blob/bfb658d4fc406042e2bac270613df935a41678f9/src/models/nemochonk_nano/expert_rank.inc)
  from upstream. Retain the Gufo notices and third-party licences.
  [Unsloth's Nano quantization, drafter and projector](https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/25d0e9572ce7fec24a70273d1b1e745f5f052290)
  remain subject to their respective terms. No weights are distributed.
- [NemoChonk extension](https://github.com/lucasmcoleman/nemochonk-gufo-extension) ·
  [MIT notice](engines/nano/LICENSE.extension). The tool syntax patch ships in that archive.
  Keep the notices in its third_party directory, including inkling2.
- [Gufo runtime images](https://github.com/gufo-org/toolboxes) supply their own dependencies.
- [Mistral 5 Nano](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/blob/734979ee6f2e51b194a223139ce58b00f7a6dde2/LICENSE.md)
  uses the Mistral 5 Ecosystem Open-Weight License. Attribution notice 2026 - Mistral.
- [Swift](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF/tree/660ec6cb76afef682697c24d03c331ee2d9c0d05)
  and [Unsloth](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c)
  declare Apache-2.0 in their model metadata. Check the model terms before redistribution.
- [muse_glimmer](https://github.com/franzmoca/muse-glimmer-gufo-extension/tree/d6bc049e7ff9d79e1bdecddce76cac5cfae0d214)
  ships its own MIT licence and Inkling2 notice. Keep the licences and usage policies
  with both Meta model directories. [Source revisions](engines/glimmer/README.md)
  and [file hashes](profiles/glimmer.sha256).
- [InferDeck](https://github.com/audit8mind/inferdeck) is a separate project and the target
  of the Pi benchmark. The benchmark checks out its pinned revision.
  The [Swift video](https://github.com/user-attachments/assets/98f872ae-4f77-4429-a554-3926b348eefc) is a three-minute excerpt from
  a live InferDeck 0.8.0-dev recording on 17 December 2026. It keeps the original
  timing, crops the display to server metrics and adds a title above them.
  The [terminal frame](assets/inferdeck-nano.svg) comes from a live InferDeck 0.8.0-dev
  recording on 18 December 2026 at 20:15:04 CET. It shows only the server, with a
  generic host name and the PID row omitted. [InferDeck MIT notice](assets/LICENSE.inferdeck).

No model weights, images or upstream source archives are bundled. [sources.json](sources.json)
records the revisions, input hashes and local changes. The notices above cover their
respective components.

Audit8Mind's original contributions are licensed under the [MIT License](LICENSE).
Model weights remain subject to their respective licences.
