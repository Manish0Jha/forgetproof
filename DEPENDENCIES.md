# Source and distribution inventory

ForgetProof is independent research under [Apache 2.0](LICENSE). Preserve [NOTICE](NOTICE). Both `native/proofs/Guarantee.antt` and `workflow/proofs/Guarantee.antt` in the application adapt the upstream cat guarantee and retain the Anthropic header. The reference OS adapter follows upstream syscall signatures. No compiler checkout belongs in the source archive.

| Path | Inputs and distribution boundary |
|---|---|
| Offline walkthrough and validation | Python 3.11+ standard library. The static site uses project SVGs, HTML, CSS, JavaScript and local system fonts. The preview PNG renders the project diagram and typography. No font file, CDN or analytics. |
| Documentation generation | Python with markdown-it-py 3.0.0 for maintainers. The guide ships as static HTML with a local search index. The separate paper PDF uses pdfLaTeX, Latin Modern and standard TeX Live packages. The bibliography is embedded in the manuscript. |
| Native build | [Pinned upstream](tools/fetch-rattle.sh) supplies Rattle, AnTT, x86 model, libraries and their manifests. Rustup, nightly Rust, musl target, Cargo, Bazel, GNU tools and Ubuntu packages are separate installations. See [setup](applications/forgetproof/desktop/rattle-wsl.sh). |
| Optional interoperability | [Pinned SDK packages](applications/forgetproof/desktop/sdk-requirements.txt) and [Playwright, Chromium and Linux libraries](applications/forgetproof/desktop/browser-env.sh) stay outside Git. |
| Optional CPU inference | llama-cpp-python 0.3.18 and locally supplied Qwen2.5-7B-Instruct and GPT-OSS-20B weights. Check the specific model and quantization terms before use. No weights or raw generation journals are distributed. |

Before distributing an executable, identify the linked standard library and runtime components, inspect the upstream notices listed in NOTICE including library/third_party, and resolve applicable redistribution terms and notice obligations with the owner. This review covers the source boundary only. Neither compiler nor native executable nor verdict bytes are included in release archives.
