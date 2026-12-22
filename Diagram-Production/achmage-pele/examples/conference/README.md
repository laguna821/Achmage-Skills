# Actual-paper benchmark

Brynjolfsson, Li & Raymond (2025), Generative AI at Work, QJE140(2),889–942. DOI https://doi.org/10.1093/qje/qjae044 . Published tables and online appendix; reported estimates, not raw-data reanalysis. English slides and Korean analysis inspector have different audiences.

`data.mjs` is the41-record fixed evidence set. `build.mjs` builds six authored scientific SVGs, semantic AST, deck author JSON and evidence details. It imports a locally pinned Pele module: `node build.mjs /absolute/path/to/pele/dist/pele.js`. Tested Pele1.6.0 SHA256 d1ebc1889f3069d7759fe5db34c4ad4b4823285edbee2b537d0ef3d505a76d8d. Rendering output is written to output/. No package installation, skill activation or new public API.

Native Pele outputs are method-native.svg and native-estimates.svg. Confidence intervals, multi-unit panels and model matrix are separate authored SVG. This is not a claim that Pele-native charts support scientific error bars.

`deck.json` is author input for the approved Presentation2.2 renderer, not a bundled replacement engine. Its SVG root is responsive; test the actual host in read/present/fit. Font is Pretendard Variable; fonts are not bundled here. Porting requires a new visual review.

This folder contains the source and fixtures for the benchmark. The separate presentation host, review app and historical evaluation reports are outside this distribution.
