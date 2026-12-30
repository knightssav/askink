# Hand off reviewed points to Villa

Use this bridge after generating the `reviewed/` folder with `askink.py --answers`. It stages a new set of TIFFs for [Villa’s ink labeling workflow](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/vesuvius/docs/ink_detection.md#labeling-loop). The last directory name must be the exact segment ID. The examples use an illustrative ID and pixel offsets. For a crop with top-left (480,620), set `--origin 480 620` on **both** askink.py calls. To preserve marks through level 2 set `--level 2` on both calls. No origin option is needed for full maps. Use only decisions verified against independent evidence. Keep the staging area separate from the active dataset.

## Start a sparse pair

For an entire registered segment grid, run the first command. Use the second example for a cropped map on a larger canvas.

```sh
python villa_bridge.py export reviewed staging/w012
python villa_bridge.py export reviewed cropped/w012 --origin 480 620 --canvas 4100 3600
```

Only translation by an integer number of pixels is supported. Origin gives the zero-based X and Y of the crop’s top left on the original render. Canvas gives width and height. Confirm orientation, scale and alignment before staging. Identical dimensions alone cannot establish registration. The tool reads whole planes into memory and respects Pillow’s image size limits.

## Extend an existing pair

To extend a v1 set of TIFFs in `current/w012/`, preserving its original files, run

```sh
python villa_bridge.py export reviewed next/w012 --base current/w012 --base-version 1 --version 2 --origin 480 620
```

This reads the base canvas dimensions and writes `w012_inklabels_v2.tif` and `w012_supervision_mask_v2.tif` to a new directory. Unversioned inputs count as v1. Base files must use one upright, single-channel 8-bit plane with values 0 and 255 and a lowercase `.tif` or `.tiff` suffix. The same-version validation mask is copied if present. A conflict with an existing decision, a validation hit or an unmatched validation mask stops the export. Check external held-out data separately. A fresh pair without a base has no knowledge of other labels or validation masks.

**Read both planes together.** Supervision marks answered pixels. Ink marks positives. A zero in both planes remains unknown. Skips and untouched locations leave prior values alone. The bridge checks the question and answer records against all three AskInk review images, rejects simulations and records with reference answers shown, and ignores the propagated ranking. It cannot authenticate the reviewer or determine how a decision was made.

## Recover or check the handoff

Keep `askink.json` beside the TIFFs. It stores the original plan, review status and answered indices, without the answer values. Each export reads the saved planes back and recovers the decisions at those indices, checks the original record digest and checks every output pixel by SHA-256. Recover the original review JSON and three review masks into a fresh directory with

```sh
python villa_bridge.py restore next/w012 recovered
```

The detector and ranking are outside this handoff. Preserve the original inputs and base directory. To undo a staged merge, continue using the original version. The checks catch accidental changes. Anyone able to replace both metadata and data could also replace the checksums.

## Optional upstream discovery check

[Villa’s asset selector](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/vesuvius/src/vesuvius/ink_detection/data/segment.py) and [conversion scanner](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/vesuvius/src/vesuvius/ink_detection/preprocessing/create_label_zarrs.py) must both find the same versioned files. To repeat the check with a local Villa checkout at `521da2e0150349d3cbff46c549b5cec9ed479a37`, run

```sh
python check_villa.py /path/to/villa/vesuvius/src/vesuvius/ink_detection next/w012
```

The check verifies the two upstream source hashes, then runs their discovery functions in isolation with a minimal segment descriptor. It needs no network connection or Villa build. A browser smoke test with one ink call, one clear call and one skip passed this check. It tested file selection and review recovery only.

For actual [conversion](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/vesuvius/docs/ink_detection.md#convert-label-images), use the Villa environment from its `vesuvius/` directory, with a fresh staging path.

```sh
uv run --extra models python -m vesuvius.ink_detection.preprocessing.create_label_zarrs /absolute/path/to/next/w012 --workers 1
```

Training still requires the matching volume, dataset configuration and explicitly selected label version such as `v2`. Confirm the level-0 counts before use. Nearest-neighbor pyramid levels can lose single-pixel marks and [patch discovery](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/vesuvius/src/vesuvius/ink_detection/data/patch_finding_default.py) may reject very sparse patches. Never expand points to meet coverage requirements. The native conversion was tested separately below. Training benefit and native VC3D import remain untested.
## Check the actual conversion

In a [Villa environment](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/vesuvius/docs/ink_detection.md#convert-label-images) with `vc_reader`, NumPy, Pillow and `zarr` available, use

```sh
python check_zarr.py --run-villa next/w012
```

This runs the installed `vesuvius.ink_detection.preprocessing.create_label_zarrs` command on temporary copies, then independently reads every Zarr level. To check existing pyramids beside the staged TIFFs, omit `--run-villa`. That check needs the Python `zarr` library and the AskInk dependencies alone.

The smoke test used the unmodified CLI and CPU reader from Villa revision `521da2e0150349d3cbff46c549b5cec9ed479a37`, with `zarr==2.18.7` for independent verification. The TIFF pixels matched slice 32 at level 0. Each coarser slice matched [nearest-neighbor reduction](https://github.com/ScrollPrize/villa/blob/521da2e0150349d3cbff46c549b5cec9ed479a37/vc_reader/src/cpp/zarr/pyramid.cpp#L76-L79), and every other slice was empty. Both the 2060 × 3440 browser test and a synthetic 73 × 69 merge including a validation mask passed.

In the browser test, one ink mark and one clear mark survived level 0. Both disappeared at level 1 and above because neither X coordinate was divisible by two. A successful conversion alone tells you nothing about which points are still present at training resolution. Look at the reported nonzero counts before using a level. The test made no judgment about the correctness of the marks.

## Run the eight reference conversions

The optional generic importer in integration/points_to_labels.patch accepts x,y,ink CSV rows on a full grid. It is separate from the lossless bridge. The importer works in an empty staging directory. It cannot authenticate annotations or check the validation split and it never merges prior labels. Skip the patch if using the TIFF bridge alone. The patch modifies no model, sampler, converter or trainer.

Use a clean local Villa checkout at `521da2e0150349d3cbff46c549b5cec9ed479a37` on a review branch. From its root with the absolute path of this release in ASKINK, run

```sh
git apply --check "$ASKINK/integration/points_to_labels.patch"
git apply "$ASKINK/integration/points_to_labels.patch"
cd vesuvius
uv run --extra models python -m unittest discover -s tests/ink_detection -p 'test_points_to_labels.py' -v
uv run --extra models --with zarr==2.18.7 python "$ASKINK/native_check.py"
```

The last command requires an environment with the Villa native dependencies. If your environment is already provisioned, use its Python directly. The test ran with a local CPU build of the pinned vc_reader, the pinned Villa sources, NumPy, Pillow and zarr 2.18.7 on Python 3.12. Villa specifies Python 3.14 for its complete environment. Neither a clean 3.14 build nor the full upstream suite was validated here. The test used the upstream converter unmodified with one worker. `native_check.py` does not itself assert the Villa revision or the zarr version; the versions named in this document describe the environment as installed when the recorded results were produced.

Each fixture is a public reference replay on a local map of the stated width and height. CSV coordinates are local to the test canvas, not absolute coordinates on the full scroll. Keep the test in a temporary directory. Run `native_check.py` from this release to compare every imported TIFF pixel to its CSV and all six Zarr levels to the expected decimation. Compare the PASS and PROBE lines with [recorded values](integration/native-results.txt). Each PASS row gives counts from L0 through L5.

The PROBE rows call Villa's validation, segment discovery and default patch finder using real exported labels and a **blank** 21-plane image array for dimensions. At volume scale 2 with 21 × 64 × 64 patches and overlap 0.5, the number of candidates changed as follows.

| Field | Original to aligned, minimum 0 | Original to aligned, minimum 0.05 |
|---|---:|---:|
| 841 | 0 to 31 | 0 to 10 |
| 9B | 0 to 26 | 0 to 11 |
| 1447 turn 58 | 4 to 31 | 0 to 6 |
| 1447 turn 60 | 1 to 25 | 0 to 2 |
| Total | 5 to 113 | 0 to 29 |

The coverage setting tests the bounding rectangle of nonzero ink within the candidate, not the fraction of verified pixels. Empty means there was no supervised position at scan scale. Filtered means no valid patches survived. These overlapping windows do not measure training quality. Neither the aligned policy nor the test changes the official discovery code.
