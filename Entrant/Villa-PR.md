# Villa review packet

**Suggested change** — Import reviewed pixel coordinates as paired ink and supervision TIFFs

I would keep the interactive planner in the standalone project. The proposed upstream addition reads a generic CSV. It adds one module, four tests and a documentation section. It has no AskInk dependency. The [contribution rules](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/CONTRIBUTING.md#ai-guidelines) require real human involvement on scroll work, human-written commentary and review of AI-assisted code. The [PR template](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/.github/pull_request_template.md) asks for personal verification. Please supply those yourself after doing the work. No PR has been filed.

## Personal run

Use a clean local branch based on ScrollPrize/villa commit `521da2e0150349d3cbff46c549b5cec9ed479a37`. Set ASKINK to the absolute path of the extracted Release folder. Follow Release/VILLA.md for prerequisites, applying the patch and running tests. Use a new private staging location. The examples are replayed crop coordinates and must never be copied into training data.

From a configured Villa environment, after applying the patch, run the same real P.Herc. 841 example on two different queues.

```sh
STAGE="$(mktemp -d)"
for GRID in 0 2
do
  python -m vesuvius.ink_detection.preprocessing.points_to_labels \
    "$ASKINK/integration/fixtures/0841/grid-$GRID/reference.csv" \
    "$STAGE/grid-$GRID/0841" --width 1728 --height 3072
  python -m vesuvius.ink_detection.preprocessing.create_label_zarrs \
    "$STAGE/grid-$GRID/0841" --workers 1
done
python "$ASKINK/native_check.py"
```

Read the importer and its tests. Compare outputs with Release/integration/native-results.txt. Inspect the staged TIFFs at level 0 and the Zarr center plane at level 2. Use a registered map in your own scroll workflow to establish why the operation matters to you. For the full end-to-end experience, generate a level-2 review, verify several calls using independent evidence, export it, then import points.csv on the matching full grid. No blind guesses. If your setup differs, describe your actual result. Recheck against the current upstream revision before requesting review.

## Editable technical material for the pull request

**In one sentence** — Import individual reviewed ink and clear positions from a spreadsheet into the two binary TIFFs that Villa already converts.

**One real example** — A P.Herc. 1447 turn 60 comparison field is 1536 × 1152 pixels. The level-2-aligned replay CSV contains 11 ink decisions, 16 clear and five skips. Its output contains 11 positive pixels and exactly 27 supervised pixels. All 27 remain in level 2 after conversion.

**Before** — The converter expects image labels. A list of verified coordinates needs a separate rasterization step. A positive-only image loses the distinction between a checked negative and an unchecked pixel.

**After** — The proposed importer reads x,y,ink. It rejects duplicates, invalid labels, out-of-range positions and an existing output directory. It keeps unobserved locations unsupervised. The existing image converter remains unchanged.

**Proof** — Attach the real input CSV and the corresponding two PASS rows for turn 60 in integration/native-results.txt. Include your own run output. The importer's own tests in this patch verify the stored pixels at levels 0–1. The six-level, 65-plane verification is a separate result, produced by the native_check.py harness in the recorded environment and recorded in integration/native-results.txt. The importer preserves input coordinates. Grid alignment belongs to the external planner. A CSV containing off-grid points still loses them at lower resolution, as expected.

**Why this is useful** — Add your own description of what you tried to do, where it was awkward and why you would use the importer. The contribution must reflect actual human use.

- [ ] I personally verified that the example and proof above were produced by this PR on the stated data.

**Details** — Disclose that OpenAI Codex assisted implementation. Include your exact commit, platform, commands, data credits and any adjustments. The development check used Python 3.12 and a native CPU reader at 521da2e. Four targeted tests passed. The official Python 3.14 environment and full suite remain unverified. No model training or accuracy gain from the importer is claimed.
