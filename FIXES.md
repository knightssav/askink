# AskInk — verification and claims audit (Tights, 2026-12-29)

Full treatment of the four-part handoff (AskInk1–4 zips): extraction, mechanical
verification, claims audit, end-to-end runs, publication. **No text in the
package required correction.** Every quantitative claim in the Entrant
documents and Release text that the package's own data can check was
recomputed or regenerated and matched. Findings and standing caveats are
recorded below so the record is complete.

## What AskInk is (the build's own terms)

AskInk plans a fixed queue of 32 single-pixel ink questions on the grid the
target Villa pyramid level will retain, so a reviewer's verified decisions
survive multiscale label conversion instead of disappearing. It never moves
a reviewed point or paints an inferred answer into the label masks; a
separate, reversible local reranking uses the answers, and only directly
reviewed positions enter the manual label masks. The headline result is a
transport property: through the real Villa OME-Zarr conversion, the original
schedule retained 5 of 123 simulated decisions at level 2; the aligned
schedule retained all 123. The package also carries an optional generic CSV
point importer proposed for Villa (integration/points_to_labels.patch), an
offline reviewer, a blinded two-form infrared pilot for P.Herc. 343P, and a
self-critical decision memo (Entrant/Decision.md) that recommends entering
the interoperability result and explicitly does not claim first place on
present evidence.

## Mechanical verification

- SHA256SUMS manifest: `verify.py` passes — all 136 listed files present and
  hash-exact; no listed file missing.
- Every `.npz` loads. Score volumes carry `valid/origin/cores/votes/shift/
  mixed`; vote counts match the CREDITS evaluation areas exactly
  (0500p2: 2,797,764; 0841: 1,529,624; 0009b: 791,464).
- Unit tests: 21 tests, all pass (`python -m unittest discover`, pinned
  requirements in a clean venv, Python 3.12).
- `sources.py ../Data --offline`: all 13 pinned inputs verified.
- `retention.py` regeneration: the regenerated retention CSV is
  **byte-identical** to `Release/followup/retention.csv`, and the regenerated
  integration fixtures are identical to `Release/integration/fixtures/`.
- `replay.py ../Data` (full study rerun): **"All recorded Python benchmark
  results reproduced"**; every regenerated evidence/followup CSV compared
  byte-identical to the recorded one.
- Native conversion record (`Release/integration/native-results.txt`): the
  16 PASS rows' per-level counts match the regenerated fixtures exactly;
  PROBE patch-finder rows sum to the published totals (original → aligned:
  5 → 113 at minimum coverage 0; 0 → 29 at 0.05).

## Recomputed headline numbers (from the package's own data)

- README AP table (four fields, raw / original / aligned, both policies):
  every cell matches `followup/retention.csv` at four decimal places.
  Means recompute exactly: raw .6741, original AskInk .7471, original
  uncertainty .7352, aligned AskInk .7275, aligned uncertainty .7338.
- Budget hits at 5% background allowance are the `hits` sums in
  retention.csv: aligned AskInk 745,921; aligned uncertainty 714,999;
  original detector 599,791. Difference 745,921 − 714,999 = **30,922**, as
  claimed in Contribution.txt and README.md.
- Retention at level 2: original schedule 0 + 0 + 4 + 1 = **5**; aligned
  32 + 32 + 32 + 27 = **123** of 128 slots (123 answers in both schedules).
- Villa-PR.md worked example (turn 60, grid 2): 11 ink, 16 clear, 5 skips,
  27 supervised, all 27 surviving level 2 — matches the native record.
- METHOD.md 64-question table and budgets means (.7471 / .7352 / .7210)
  match `evidence/scores.csv` and `evidence/budgets.csv`.

## Pilot blinding verdict — REAL

- A.html and B.html are byte-identical outside the embedded payload script.
- Each card's payload contains the infrared photograph (pixel-identical to
  the registered crop of `Data/data/ir_photo_on_8.64um.png`, rows
  300–1800, cols 250–1600), a support mask, its 32 question coordinates and
  an opaque plan key. `truth` is null; no reference labels, detector scores
  or selection-policy name are in either card. The two question sets are
  disjoint (0 shared coordinates).
- The coordinator key corresponds exactly: Coordinator.html's per-form keys
  match the cards' keys, and its embedded per-question truth arrays match
  `Pilot/private.npz` element for element (A = Uncertainty queue,
  B = AskInk queue), recomputed from the private labels.
- `private.npz` itself checks out against the public Data: `p` equals the
  v8-in map crop normalised by 65,535 (max abs diff 3×10⁻⁸, float32
  rounding), `y` equals the truth_ink crop, `known` equals the
  ink ∪ no-ink crop, and the ink/no-ink masks do not overlap.
- The Python scorer (`pilot.py score`) was run end-to-end on synthetic
  perfect returns: it reproduced the expected point counts (A: 5 ink /
  12 clear scorable; B: 3 ink / 15 clear) with zero errors and produced the
  surrounding-map metrics. No completed human review exists in the package,
  and the package says so (TRIAL.md).

## Held-out hygiene — flags (disclosed inside the package; not Entrant overclaims)

- The three inkbench ground-truth files in Data/ carry upstream "heldout"
  filenames. They are held out only relative to inkbench's own ensemble
  split; CREDITS.md itself states "These are within training scrolls," and
  followup/PLAN.md says to treat two panels as possible overlap. The
  Entrant text calls them "validation panels," not held-out evidence, and
  they feed only the compact-mode follow-up, not the headline numbers.
- The four main comparison fields are public replays, not a blind holdout:
  PLAN.md states this in words ("These are public replays, not a
  competition holdout"), labels on 841/9B combine human input with
  iterative pseudo-labeling (CREDITS.md), and the aligned planner was
  designed after the original schedule's level-2 loss was seen
  (followup/PLAN.md). The retention claim is a deterministic transport
  property verified through the actual Villa converter, and the Entrant
  text labels the AP figures "replay results on correlated public labels,
  some model-assisted."
- Both pilot cards carry an identical `update_mode: "reach"` payload field
  (the shared local update rule, not the selection policy). It is the same
  in both forms, so it cannot unblind the assignment; noted for the record.

## Fixes made

None. No Entrant or Release text overclaimed against the package's own
data, so no text was changed and SHA256SUMS stands as delivered. This file
is the only addition, and it is not covered by the original manifest.

## Villa-PR readiness

Entrant/Villa-PR.md is consistent with the verified package: the importer
patch, fixtures and native results it cites are the ones verified above,
and its worked example recomputes exactly. It needs no factual edits. By
its own text it still requires the human steps before filing — personal
verification, human-written "why this is useful" commentary, and a personal
run in a real Villa environment (the Python 3.14 / full upstream suite
item is disclosed in the packet as unverified). No PR has been filed.
