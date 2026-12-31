# Synthetic narration provenance

The selected V3 film reuses the eight exact stock Kokoro V2 narration cues; no voice cloning or new inference occurred in V3. "Michael" is the stock voice style `am_michael`, not a claim about the identity of a human narrator. Model and voice binaries, runtime code, and training data are not distributed in this repository.

| Component | Source | Observed SHA-256 |
|---|---|---|
| INT8 ONNX, 92,361,271 bytes | [Kokoro ONNX v1.0 release asset](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx) | `6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb` |
| Voice bundle, 28,214,398 bytes | [Kokoro ONNX v1.0 voice asset](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin) | `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d` |
| Selected stock style | [Upstream voice list](https://huggingface.co/hexgrad/Kokoro-82M/blob/c3327e9bac3dbe55779397bfa82de0f8806fb3bc/VOICES.md) | `1d1f21dd8da39c30705cd4c75d039d265e9bc4a2a93ed09bc9e1b1225eb95ba1` |

These are locally observed hashes, not publisher-signed asset digests. The upstream [Kokoro-82M model](https://huggingface.co/hexgrad/Kokoro-82M) identifies Apache-2.0 licensing; the [kokoro-onnx 0.6.1 package](https://pypi.org/project/kokoro-onnx/0.6.1/) identifies MIT licensing. For upstream training-data attribution and limitations, see the model card (including Koniwa and SIWIS acknowledgments). No separate claim of output licensing, personality rights, or distribution permission follows merely from a code/model license.

The original private production archive contains the exact source, provenance and cue recordings, independently hash-verified. The V3 film's procedural score/foley uses original mathematical synthesis, no external music or recorded instruments. See [production notes](PRODUCTION-V3.md). Public media distribution remains contingent on the entrant's explicit approval.
