# Sources and notices

- [Gufo](https://github.com/gufo-org/gufo) · [MIT notice](engines/nano/LICENSE.gufo).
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
