# Unbound · Nano IQ2_M

22 December 2026 · Header inspection only.
[Unbound IQ2_M](https://huggingface.co/nokeepai/Mistral-5-Nano-95B-A7B-Unbound-GGUF/tree/b41572653d8f24d80f784654b3eb7c1d63f13447)
is a separate model variant. The GGUF v3 trunk identifies as `nemochonk`
and lists 1,048 tensors. Gufo 0.44.0 checks individual tensor types at binding.

| Tensor suffix | Header entries | Native Nano loader |
| --- | --- | --- |
| `ffn_up_exps.weight` | 28 IQ2_S | MXFP4 |
| `ffn_down_exps.weight` | 23 IQ2_S, 5 IQ3_S | MXFP4 |
| `hc_attn_mix.weight` | 40 BF16 | F32 |
| `indexer.proj.weight` | 8 BF16 | F32 |

Compare the GGUF tensor directory with the
[exact type check](https://github.com/gufo-org/gufo/blob/6162ae2b8e6a1368fa421eddf60ecca300c2869d/src/models/nemochonk_nano/nemochonk_weights.cpp#L29-L36),
[attention bindings](https://github.com/gufo-org/gufo/blob/6162ae2b8e6a1368fa421eddf60ecca300c2869d/src/models/nemochonk_nano/nemochonk_weights.cpp#L68-L90)
and [expert bindings](https://github.com/gufo-org/gufo/blob/6162ae2b8e6a1368fa421eddf60ecca300c2869d/src/models/nemochonk_nano/nemochonk_weights.cpp#L119-L122).

The trunk fails this type contract independently of the drafter or projector.
The check used header ranges only. No load time, memory use, context capacity
or throughput was measured. Other loaders and quantizations remain open.
