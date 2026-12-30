# Data sources and credits

The software license covers original code. The detector scores, annotations and images used here retain their source terms. Apply [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) to data derivatives including comparison images, preserve attribution and identify changes. Consult the [Vesuvius Challenge data policy](https://scrollprize.org/data#how-to-cite) and the source repositories for additional terms. No endorsement by the providers is implied.

**Scan citation.** Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker and W. Brent Seales. *Vesuvius Challenge – CT Scans of Herculaneum Papyri*. Vesuvius Challenge. Credit also goes to the Vesuvius Challenge team and its contributors for the surfaces, masks, models, infrared photograph and annotations.

## Provenance and transformations

[The source loader](sources.py) identifies every input by repository revision, path and SHA-256 digest. It reorganizes archived scores and annotations into separate two-dimensional arrays. The subsequent experiment processes the existing detector maps and computes comparisons against the source labels. All pitches below are nominal surface distances. Flattening may distort local distances.

| Cases | Published material | Pixel pitch in µm | Evaluation area |
|---|---|---:|---|
| 0500p2 | PHerc. 500P2, surface −1 | 8.860 | 2,797,764 cells |
| 0841 | PHerc. 841, w00 | 9.612 | 1,529,624 cells |
| 0009b | PHerc. 9B, auto_grown_20250919055754487_inp_hr_2um | 9.604 | 791,464 cells |
| w058 | PHerc. 1447, winding 58 | 8.640 | 1,763,160 pixels |
| w060 | PHerc. 1447, winding 60 | 8.640 | 1,378,107 pixels |
| reader-v3, reader-v2, v8-in, hecate-9.6um | PHerc. 343P, same fragment in four detector maps | 8.640 | 2,054,825 shared pixels |

### Three public validation surfaces

HTC682’s [Ink Depth score archives](https://github.com/HTC682/ink-depth/tree/36eb9f4ff0126d31482036ced3db3d62ed8d3ae4/scores) contain frozen [ScrollPrize ink_9um](https://huggingface.co/scrollprize/ink_9um/tree/7109667e2607db1b90c37c8b09cb876ea7fe7bb1) predictions on the [July 2026 public ink dataset](https://scrollprize.org/data_datasets#ink-labels-2026-07). We scatter the mixed-spacing scores into the provided valid footprint in row-major order. Scores outside it are unavailable. Footprint geometry is therefore visible to a mask-aware filter. Only the evaluation function reads ink votes. It requires at least 8 positive subpixels out of 16, following the [published protocol](https://github.com/HTC682/ink-depth/blob/36eb9f4ff0126d31482036ced3db3d62ed8d3ae4/scores.py). These labels combine human input and iterative pseudo-labeling. Keep these validation examples out of training for comparisons on the same regions. See [HTC682’s data credits](https://github.com/HTC682/ink-depth/blob/36eb9f4ff0126d31482036ced3db3d62ed8d3ae4/DATA.md).

### Two PHerc. 1447 windings

salasana7’s [Papyrus repair examples](https://github.com/salasana7/papyrus-repair/tree/bae01dea0e894d54e7e5ff9cf4f21455c4dad67d/examples) use scan 20250521151220, [surfaces and labels by Youssef Nader and collaborators](https://huggingface.co/datasets/YoussefMoNader/ink-8um-pherc1447-surfaces/tree/7e4d918712a8d8642a6fdeee45b80217c1e98317) and [Domenico Russo’s Reader V3](https://github.com/DomRusso2/reader-v3). We use their intact-mesh detector logits, apply the [upstream Gaussian smoothing](https://github.com/salasana7/papyrus-repair/blob/bae01dea0e894d54e7e5ff9cf4f21455c4dad67d/check.py) with σ = 4 pixels, then take the sigmoid. The detector sees the full field. Evaluation uses every certainty-mask pixel, including the area outside the artificial gaps of the original repair experiment. Its published gap scores cover a different area.

### One infrared reference

Domenico Russo’s [IR Truth 9 µm](https://github.com/DomRusso2/ir-truth-9um/tree/7e96b969d3a1407504db4826543136573bda78b8) registers the Vesuvius Challenge team’s infrared photograph and traces onto the 8.64 µm PHerc. 343P scan. The four maps come from Domenico Russo’s Reader V3 and Reader V2, Youssef Nader’s v8-in and the team’s Hecate. All four share the same scored pixels. Count them as one physical control. The v8-in PNG is normalized by 65,535, the other three by 255. These numbers are scaled detector responses. The evaluation mask combines 227,278 marked ink pixels and 1,827,547 clean pixels. Pixels in neither region are excluded. The filter uses the full detector image without consulting the photograph or annotation masks. Registration and boundary errors remain possible.

### Review demo and comparison plates

The infrared photograph for the demo and visual exercise is [ir_photo_on_8.64um.png](https://github.com/DomRusso2/ir-truth-9um/blob/7e96b969d3a1407504db4826543136573bda78b8/data/ir_photo_on_8.64um.png), SHA-256 b3aa7e79ddfc38bacadd52540e5d42b93c460caa596347c62084927166153d1c. The demo places crosshairs on registered photographs, detector images and rescaled ranks. The two closed-scroll demos use the registered public outputs and masks listed above. Figure panels threshold scores, mask unknown areas and reduce resolution. The PDF crops the panel headers and repeats the key. Gray regions are unscored. The browser and script code are original work offered under MIT. The embedded and derivative data and graphics retain CC BY-NC 4.0 terms.

OpenAI Codex assisted with design, implementation, analysis, writing and tests. The exploratory visual checks are recorded AI answers, with no expert involvement. They are neither labels for redistribution as ground truth nor independent human reviews.

## Release 2 additions

[IR Truth's training note](https://github.com/DomRusso2/ir-truth-9um/tree/7e96b969d3a1407504db4826543136573bda78b8) says Reader V3 trained on this segment with the team’s 2.2 µm map as labels. It identifies v8-in as untrained on this fragment. Hecate’s training overlap is unverified here. The photo pilot uses v8-in and an infrared crop from columns 250 through 1599 and rows 300 through 1799. The Challenge team produced the photo and traces. D. Russo supplied the 8.64 µm registration. We added questions, a timer and separate point scoring. No tester names or actual human responses are included.

[hera-user, Scroll Ink Brush](https://github.com/hera-user/scroll-ink-brush/tree/df8aebc8b80c54880f4b74a60b47bd626011088b/Compare) provides the five real 1024² tiles. We read the embedded two-plane arrays, interpreting the reference as 0 unknown, 1 clear and 2 ink. The source program is never executed. [The pinned index](followup/patches.json) records all paths, origins, pitches, upstream selection and per-packet digests. Archive names in the index identify intermediate extractions. The runner reads the source page directly. The labels are September 2026 supervision masks, possibly model-assisted. [Open question on the 841 mask](https://github.com/ScrollPrize/villa/issues/3057).

[Alex Clark, inkbench](https://github.com/Alex55288/inkbench/tree/a0ff572c88a669b115255c95e8a58aaeba7d37c3) supplies three held-out display panels, with seed 42 at step 75,000 and a 14-checkpoint ensemble. We split the three image planes at their original 10-pixel gutters. The maps were clipped independently at the 2nd and 99.5th percentiles. Black outside the validation region is inseparable from some clipped values. Support is the union of nonzero score pixels across the two maps. These are within training scrolls. [Source files and checksums](followup/panels.json).

The optional importer targets [Villa](https://github.com/ScrollPrize/villa/tree/521da2e0150349d3cbff46c549b5cec9ed479a37) by ScrollPrize and contributors. The [original license](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/LICENSE) governs upstream material. The integration CSV fixtures extract reference classes from archived crops in the comparison, in local display coordinates. Do not add them to any training set. The figure overlays are enlarged visual markers on detector scores. The rendered reference scores, AI exercises, validation panels and replays remain research data with separate upstream terms. The optional Data folder in the full offline distribution keeps upstream inputs unmodified, with Compare.html renamed Compare.html.data to distinguish it from the demos.

The optional Villa patch includes surrounding source context under [Villa’s license](integration/VILLA-LICENSE.txt). Test and review the proposed change before publishing it. No private project inputs are required to reproduce this release.
