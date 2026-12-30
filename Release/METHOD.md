# What does a question buy?

The input is a frozen 2-D detector image, a nominal spatial scale and a support mask. The tool has no access to the answer class when planning. It never infers a letter or synthesizes a CT slice.

## Question planning

For each pixel, form its midrank fraction among available scores and raise it to the fourth power, giving a working score q. This compresses the long background tail and puts q = 0.5 near the 84th percentile. It is a hand-set prior on score order. It can be inappropriate for unusual ink densities. It is not calibrated. Equal inputs keep equal ranks.

On a regular grid about 95 µm apart, give each grid site j weight [qⱼ(1 − qⱼ)]^0.7. Its contribution to a candidate i is this weight times exp(−d²/0.4² − (qᵢ − qⱼ)²/0.5²), with d in mm. Sum the contributions. A Gaussian convolution per candidate score bin approximates the sum, with 17 candidate levels. The planner takes the largest remaining sum, discounting candidates near earlier choices by the minimum of 1 − exp(−d²/(2 × 0.4²)) over those choices. A tiny numerical floor preserves progress on flat maps. Grid spacing shrinks when there are too few candidates. The queue can be shared before review. The criterion estimates uncertain support, not measured information gain.

## Propagation

For an ink answer a = 1 or clear answer a = 0 at i, add this amount to the working score at each available pixel j within 1.2 mm.

```text
0.75 × (a − qᵢ) × exp(−0.5 × [(d / 0.4)² + ((qᵢ − qⱼ) / 0.5)²])
```

All terms use the original q. A skip adds zero. The correction decays with distance and original score difference. A nearby false call can overwhelm a real stroke. Distance is measured on the rendered grid, so seams, nearby disconnected pieces and incorrect geometry can mix unrelated evidence. Crop independent pieces separately. The tool writes only the point answers into label files.

## What was compared

The primary selection policies are AskInk (`reach`), uncertainty q(1 − q), highest score, spatial separation alone and a random sample without replacement. All deterministic policies share the same spacing discount. A 0.20 mm radius hard disk and a Gaussian update without the score-difference term receive the same selected answers as AskInk. The latter is a particularly strong control. On the four main fields, its AP is 0.7834 vs 0.7821. There is no evidence here that the score kernel adds value.

AP sums precision over recall increments at distinct scores. For the additional hit counts, allow floor(number of background pixels / 20) false calls per field and method. At a tied boundary use the expected fraction of the tied group. This requires reference information at evaluation time. The tool does not select a threshold for unseen data.

| Main comparison | Raw AP | AskInk 64 | Same points, spatial only | 64 uncertainty | Skips from 64 |
|---|---:|---:|---:|---:|---:|
| [841](figures/0841.png) | .6750 | .7665 | .7700 | .7737 | 0 |
| [9B](figures/0009b.png) | .8178 | .9166 | .9122 | .9063 | 0 |
| [1447 w058](figures/w058.png) | .7241 | .8185 | .8207 | .8150 | 0 |
| [1447 w060](figures/w060.png) | .4796 | .6268 | .6306 | .5866 | 9 |
| [500P2, development only](figures/0500p2.png) | .7731 | .8287 | .8301 | .8328 | 0 |

Every selected position across the five 64-point queues is excluded from the main evaluation. The four comparison fields contain 5,461,163 eligible pixels after exclusion. The mean gives equal weight to each field, so P.Herc. 1447 contributes half. It reuses charts in the team's earlier repair work. Baseline scores and related prior work were available during planning. The HTC682 maps already exclude unscored areas, exposing the shapes of their validation masks. Other maps use all actual scores, including unanswerable locations. Nearby pixels are correlated. This small sample cannot establish generalization or a winning margin.

For the same four fields the primary replay gives the following sensitivity results.

| Pixels scored | Mean AP raw → updated | Matched raw → updated hits |
|---|---:|---:|
| All except clicked coordinates | .6741 → .7821 | 599,646 → 827,287 |
| More than 0.25 mm from AskInk questions | .6673 → .7402 | 492,648 → 598,813 |
| More than 0.15 mm from any policy | .6442 → .7417 | 430,114 → 566,327 |
| More than 0.30 mm from any policy | .4322 → .5514 | 125,494 → 166,381 |

Each row has a different test population. All methods in a row use one evaluation mask. Permuting the non-skip answers with seed 882 drops primary AP to .5858, below the detector. Flipping every tenth slot starting at the fifth leaves .7416. These are stress tests, not forecasts of human error. The detector scores were produced upstream from overlapping windows. No spatial exclusion can turn this into a blind scan test.

## Additional checks after seeing the comparison

**Question budget.** budgets.py excludes the union of four deterministic queues and 20 random queues (seeds 0–19). It evaluates 16, 32 and 64 early questions and charges for skips. Across the four comparison fields, the 32 AskInk mean was .7471 vs .7352 for uncertainty, .7210 for peaks and .7012 for spatial separation. The 64-question random mean was .7203. Twenty seed means ranged from .7015 to .7379. The 32 AskInk value exceeded each field’s mean random result, although some individual random runs beat it on a field. On 500P2 the 32-question uncertainty baseline was slightly better. This is a secondary analysis with no wall-clock claim.

**Unopened scroll.** Each of two fresh AI calls received one score overview and 64 crops from one P.Herc. 1447 field. The goal was to classify the center of the open crosshair as ink, clear or skip, without reading letters or seeing labels. Turn 58 had 40 correct of 54 scored calls. Turn 60 had 19 of 39. AP dropped on both (.7241 to .6934 and .4796 to .3923). Do not use detector-only guesses to produce training labels. [All results](evidence/closed.csv)

**Infrared reference.** Each map has its own primary queue. [Reader V3](figures/reader-v3.png) received 31 clear calls, no positives and 33 skips. Its small gain (.6689 to .6797) survived shuffling because all answers were identical. [Reader V2](figures/reader-v2.png), [v8-in](figures/v8-in.png) and [Hecate](figures/hecate-9.6um.png) also improved under simulated answers. Peak selection was stronger on all four maps. All are one registered fragment.

Separately, two AI instances of the same family reviewed only numbered infrared crops at the Hecate questions. They returned near-identical answers. Each correctly marked one of the five comparable ink points it answered and all 34 comparable clear points. AP improved for Hecate but hits at the fixed budget fell. Applying the same answers to the three other detectors made each worse. This test uses only the Hecate points as exclusions. [All results](evidence/infrared.csv) · [Recorded answers](blind.py)

A preliminary check on a reduced grid also tried learning local appearance from one or both 1447 queues and transferring the correction without any target questions. Results varied by training field and weighting. No such model was included in the released method or its scores.

## Related work

[Scroll Ink Brush](https://github.com/hera-user/scroll-ink-brush) edits user-selected strokes and can [suggest a second point](https://github.com/hera-user/scroll-ink-brush/tree/main/TwoPoint). Its published clicks use a different protocol. [ScribblePU](https://github.com/DomRusso2/scribble-pu) trains from partial positive marks. [Annotation targeting](https://github.com/khj1222/vesuvius-challenge/blob/main/docs/20_annotation_targeting.md) compares region selection for retraining. AskInk's contribution is a precomputed batch of single-pixel questions, a local update without fitting, separate label exports and a matched decision-budget evaluation. No head-to-head superiority over those tools or claim of worldwide priority is implied.

## Grid choice and label retention

The optional `--level L` planner chooses a step equal to 2^L times the nearest integer to 95/(pitch × 2^L), with a minimum multiplier of one. It places the first candidate near the half-step on each axis, aligned so that both full-resolution coordinates, including the supplied crop origin, are divisible by 2^L. The step can shrink by integer multiples of that stride. Too few valid aligned positions cause an error. Reach and uncertainty use the same candidate grid and spatial spacing discount. The rank update still uses the full map.

This invariant applies to the tested Villa integer nearest-neighbor pyramid. It does not cover a different origin, pixel-center convention, resize, flattening, re-registration or a different downsampler. If an earlier point lies off-grid, preserve the original and use that level. Do not snap a known answer to a different location. Lower-resolution retention is a property of grid alignment. Neither a new detector nor a particular point ranking is required for it.

For [the new 32-position comparison](followup/retention.csv), drop all positions in reach and uncertainty at levels 0 and 2, use the same AP and hit metrics as above, and keep development separate. Each closed-scroll field improves against raw with the aligned plan, but L2 reach falls below L2 uncertainty in mean AP. L2 uncertainty also retains all its observed positions by construction. [Native verification](integration/native-results.txt) covers both reach schedules. The projected test uses output masks with a shape-only volume to isolate discovery. No CT or optimization enters the patch count. See VILLA.md.

## Additional controls and tests

* [Answer matching](followup/observed.csv) charges the 32 original slots but uses only the first k known answers for each policy, where k is the smaller of their available counts per field. On 121 answers each, mean AP is .74495 vs .73516. This controls availability, leaving review difficulty unmeasured.
* [Grid shifts](followup/phase.csv) start the original 95 µm selection lattice in nine places per field. Both methods share an exclusion mask over all 18 queues. Mean AP is .74154 vs .72948. AskInk wins 28 of 36 paired field/origin comparisons and 8 of 9 four-field averages. These reuses of the same four fields are correlated.
* [Fixed cutoff](followup/fixed.csv) at working q ≥ .5, excluding both full 64-slot paths, with 32 answers requested per field. Original AskInk removes 294,348 disagreements and introduces 98,378. Approximately one in four changed pixels becomes wrong. These errors explain why propagation remains separate from the direct labels.
* [Five small tiles](followup/patches.csv) from Scroll Ink Brush. With four queries the four upstream median examples average .8205 raw, .8509 AskInk and .8155 uncertainty. Two strong maps get worse. A single random draw is higher at .8884. The separate stress example scores .9482 raw and .9683 updated. We then tried alternative scales on a subsample. [Compact mode](followup/compact.csv) halves the correction width, cutoff radius and strength, keeping the planner fixed. It changes the four-example mean to .8309 and reduces the largest loss from .0390 to .0018, while surrendering much of the benefit on the weak tile. These are development comparisons for compact mode.
* [Three inkbench panels](followup/panels.csv) test compact mode at eight queries. The 14-checkpoint ensemble changes from .8340 to .8502, below uncertainty at .8541. The single checkpoint changes from .7612 to .7897 vs .7851. Beyond 250 µm on the common masked subset, the ensemble changes only from .7393 to .7397. Four- and sixteen-question results are included. The panels are clipped validation displays. Two may overlap the earlier tile source. These results are separate from the full-field averages.
* [Photograph-only dry run](followup/optical.csv) uses two fresh same-family AI sessions with all 64 distinct questions shuffled together, contextual infrared crops and no detector or key. The region had already been seen by the experiment designer. Consensus answered 30 AskInk points, 17 scorable. It got 14 clears correct and missed all 3 scorable ink points. With the other 13 answers at unscorable locations also applied, AP changed from .4693 to .5321. A constant clear control scored .4400. On uncertainty the consensus missed all 5 scorable ink points and yielded .4560 AP. A rise in AP does not establish that the reviewed labels are trustworthy. No autonomous transfer is recommended.

## Other relevant projects

[LabelSuggest](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/labelsuggest.md) ranks tiles. [Villa Ink Review Workflow](https://github.com/Dayron-Flores/villa-ink-review-workflow) selects windows and integrates review TIFFs. [Vesuvius Ink Review](https://github.com/Drakokorian/vesuvius-ink-review) and [Ink Viewer](https://github.com/LimeGS/ink-viewer) support edits and sparse supervision. The distinct contribution here is choosing individual verified locations for a downstream resolution before annotation, with the entire queue fixed, labeling and reranking separated, and the resulting positions tested through conversion and discovery. We have no evidence of being first or of outperforming an expert using those systems.
