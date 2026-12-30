# AskInk

**Which 32 ink decisions will survive a change of resolution?** A reviewer may check one precise location on a scroll, only to have that mark disappear during a multiscale export. AskInk plans questions on the grid that Villa will keep. It selects locations before it knows the answers. It never moves a reviewed point or paints an inferred answer into the label masks.

[Read the four-page brief](AskInk.pdf) · [Try the infrared demo](AskInk.html) · [Reproduce the results](REPRODUCE.md) · [Review the Villa integration](VILLA.md)

![P.Herc. 841. The original 32 positions were all lost at level two. Planning on the target grid retained all 32, shown enlarged on the same background.](figures/retention.png)

## What worked

The comparison uses public reference labels to simulate 32 questions on each of four fields across three closed scrolls. Skips use a slot. In a replay on four public fields, a level-2-aligned 32-question queue kept all 123 of its answered positions (128 slots, 5 skips) through Villa conversion, versus 5 of 123 answered for the unaligned queue; the queues ask different locations (72 vs 64 ink answers), and any grid-aligned sampler retains its answers by construction. This is a test of data transport. The aligned planner was designed after seeing the original loss (followup/PLAN.md).

We ran the proposed CSV importer and the unmodified Villa TIFF-to-OME-Zarr converter at [521da2e](https://github.com/ScrollPrize/villa/tree/521da2e0150349d3cbff46c549b5cec9ed479a37). Every voxel of 16 label pyramids matched the expected output at six levels. A geometry-only test using empty image arrays and those real label coordinates found 5 versus 113 candidate patches at level 2 with zero minimum coverage, and 0 versus 29 at 0.05. Overlapping candidates do not measure training improvement.

### Does the map get better?

Each score is average precision (AP) over published labels after removing the union of all four query sets. Both selection methods use the same local update. The original grid is intended for full-resolution inspection. L2 constrains the questions to survive two XY reductions.

| Field | Raw | Original AskInk | Original uncertainty | L2 AskInk | L2 uncertainty | L2 retained, original to aligned |
|---|---:|---:|---:|---:|---:|---:|
| [P.Herc. 841](figures/0841-grid.png) | .6750 | .7234 | .7122 | .7332 | .7236 | 0 to 32 |
| [P.Herc. 9B](figures/0009b-grid.png) | .8178 | .9118 | .8954 | .8477 | .8753 | 0 to 32 |
| [1447 turn 58](figures/w058-grid.png) | .7241 | .7868 | .7851 | .7867 | .7761 | 4 to 32 |
| [1447 turn 60](figures/w060-grid.png) | .4796 | .5663 | .5480 | .5423 | .5602 | 1 to 27 |
| **Mean AP / total marks** | **.6741** | **.7471** | **.7352** | **.7275** | **.7338** | **5 to 123** |

![9B comparison, every assisted map uses the same budget. The stronger measured AP here belongs to uncertainty sampling.](figures/0009b-grid.png)
![P.Herc. 1447 turn 58. The predicted curves still differ from the reference.](figures/w058-grid.png)
![P.Herc. 1447 turn 60. Both methods miss substantial ink.](figures/w060-grid.png)
![P.Herc. 841. Both aligned methods improve average precision on this fragmented footprint.](figures/0841-grid.png)

Two metrics favor different choices. The L2 uncertainty queue leads L2 AskInk on mean AP. Under an evaluation budget allowing 5% of labeled background per field, L2 AskInk finds 745,921 marked pixels versus 714,999 for aligned uncertainty and 599,791 for the original detector. These comparisons use label-based thresholds and correlated pixels. No extra letters or new readings are claimed. Full-resolution AskInk wins on mean AP. Use the grid required by your next step.

[All four plans and results](followup/retention.csv) · [Native output checks](integration/native-results.txt) · [Controls, failures and prior work](METHOD.md)

## Where to be careful

Actual reviewer accuracy and time savings remain unmeasured. Detector-only AI marked both tested 1447 maps worse. Photograph-only AI missed every scorable positive it attempted in the selected v8-in exercise. On two strong small tiles, perfect reference answers still hurt ranking. Independent evidence and a skip button are essential. Some published labels are model-assisted. No one has trained a new model on these sparse outputs.

## Try the three local demos

Open [AskInk.html](AskInk.html) in a current desktop browser. It contains P.Herc. 343P, a registered infrared photograph and the Hecate ink detector. No upload or installation is needed. The other demos cover [P.Herc. 1447 turn 58](Turn-58.html) and [turn 60](Turn-60.html). They have no photograph. Their simulated answers come from released labels.

1. Use the default **Infrared** view where available. The amber crosshair marks one pixel. Use **I** for ink, **C** for clear papyrus or **S** to skip. Use **Z** to undo.
2. Switch between Detector, Before and After. The last two show a monotone rescaling and its update. The colored overlay identifies increases and decreases.
3. **Simulate answers** compares any manual decisions with the reference, then shows the reference replay. The button also lets you return to your work. Revealing answers makes subsequent review unblinded. A revealed key prevents manual label export.
4. **Export JSON** before closing. Nothing saves automatically. Skipped and untouched answers are null. The reviewed array distinguishes them. Simulations are marked separately.

## Make a review for your own map

Test environment is 64-bit Linux, Python 3.12. Use a fresh directory for every output. No GPU, weights, API or server are needed.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python askink.py map.tif batch --pitch 9.36 --count 32 --mask support.png --level 2
```

Supply a 2-D, single-channel TIFF, PNG or NumPy score file with larger values indicating more ink. Pitch is nominal µm per pixel in the **rendered image**. Use square pixels. An optional nonzero support mask restricts the planning domain. Omit it if all finite scores are available. An optional `--reference aligned.png` adds a co-registered grayscale reference. The interface calls this view Infrared. The software checks size, not alignment. Start with a cropped field similar to the tests, roughly 70–220 mm² of scored material. Large canvases need more RAM and may exceed browser limits.

Use `--level 2` for level 2 retention, or omit for ordinary full-resolution review. Use `--origin X Y` at planning and export if the map is cropped. This is the full-resolution location of the crop's top left. Use `--policy uncertain` to select by uncertainty or `--compact` to halve the correction strength and width on small, high-confidence maps. The compact option is experimental.

Open `batch/review.html`. Save the exported JSON beside your input file, then run the same inputs and planning parameters with a new output directory.

```sh
python askink.py map.tif reviewed --pitch 9.36 --count 32 --mask support.png --level 2 --answers askink-answers.json
```

* `ranking.tif` contains a float32 ordering score, with NaN outside support. Larger means higher rank. Values may fall outside [0,1]. The preview is an 8-bit approximation.
* `answers.tif` contains 255 for ink, 127 for clear and 0 for unknown on the original pixel lattice. `inklabels.tif` and `supervision_mask.tif` separate positives and observed positions, both 0/255. Use the two together. No unreviewed position is declared background. Verify dataset naming, orientation and suitability before integrating with any trainer.
* `questions.json` records zero-based XY from the top left. The accompanying `points.csv` has only answered coordinates translated by the declared crop origin for full-canvas use. Keep the sparse TIFFs on the crop grid until staging. The plan key binds the working ranks, footprint, pitch, points and update settings. It does not certify the reviewer, source identity or registration. Preserve your source and transform versions.
* Simulation mode exports `simulation.tif` and a ranking with its answer record. It omits the manual masks. Keep demo data away from training.

## Run a reviewer trial

[TRIAL.md](TRIAL.md) describes a blinded, equal-budget comparison on new fields. The trial.py script generates randomized offline forms without reference answers and scores the exports on a common mask. Use new material to measure actual reviewer performance.

## Stage decisions for Villa

Run `python villa_bridge.py export reviewed staging/w012` with your exact segment identifier. For crops, existing datasets and validation masks, follow [VILLA.md](VILLA.md). The external bridge works without changing Villa. A [separate optional patch](integration/points_to_labels.patch) imports a generic CSV, independent of this review policy. Neither has been merged into Villa.

[Reproduction and quality checks](REPRODUCE.md) · [Study plan](PLAN.md) · [Additional checks](followup/PLAN.md) · [License](LICENSE) · [Data, model and image credits](CREDITS.md). Original code is MIT. Derived data and figures retain their noncommercial terms.
