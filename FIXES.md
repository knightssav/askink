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
transport property. In a replay on four public fields, a level-2-aligned
32-question queue kept all 123 of its answered positions (128 slots, 5 skips)
through Villa conversion, versus 5 of 123 answered for the unaligned queue;
the queues ask different locations (72 vs 64 ink answers), and any
grid-aligned sampler retains its answers by construction. The aligned
planner was designed after seeing the original loss (Release/followup/
PLAN.md). The package also carries an optional generic CSV
point importer proposed for Villa (integration/points_to_labels.patch), an
offline reviewer, a two-form infrared pilot for P.Herc. 343P (masked forms;
the shipped pair's key is public in this repository — see the Pilot section
below), and a
self-critical decision memo (Entrant/Decision.md) that recommends entering
the interoperability result and explicitly does not claim first place on
present evidence.

## Mechanical verification

- SHA256SUMS manifest: `verify.py` passes — all 140 listed files present and
  hash-exact; no listed file missing. Scope: FIXES.md and the manifest itself
  sit outside the manifest, and `verify.py` checks listed files only — it
  does not detect extra unlisted files.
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
- Replay scope: every "byte-identical" claim in this audit covers the
  recorded environment (Python 3.12, pinned requirements, Linux x86-64) and
  the replayed subset only — the evidence CSV/JSON files and the eight
  followup CSVs. Figures, HTML demos, the Pilot pack, native conversion and
  the PDF sit outside the replay; other platforms may differ in low-order
  digits (Release/REPRODUCE.md says the same).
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

## Pilot blinding — form-level masking verified; pair burned by publication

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

**Scope of the claim.** The forms are masked forms; blinding depends on
isolating each tester from the package and public data — it is not
cryptographic, and the shipped pair is public.

**Pair retired as a worked example.** The shipped Pilot pair is a worked
example whose key is public in this repository; it must not be used for a
blinded trial. `Pilot/Coordinator.html` embeds the per-form policy names and
truth arrays in plain text, `Pilot/coordinator.json` maps the policy order,
`Pilot/private.npz` ships in the same tree as the cards, and this audit
publishes the assignment (A = Uncertainty queue, B = AskInk queue). That A/B
pair can never be run blind again.

**Fresh-pair protocol.** For any real future trial: generate a fresh pair
with `pilot.py make` into a private location; never publish its coordinator
or private files; shuffle presentation order per form with the permutation
kept coordinator-side; drop the shared `trial_id` from the forms.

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
and its worked example recomputes exactly. One factual edit was later
required — its proof sentence conflated the in-patch tests (levels 0–1)
with the separate six-level native harness — and was applied 2026-12-29;
see the corrections record at the end of this file. By
its own text it still requires the human steps before filing — personal
verification, human-written "why this is useful" commentary, and a personal
run in a real Villa environment (the Python 3.14 / full upstream suite
item is disclosed in the packet as unverified). No PR has been filed.

## Corrections applied 2026-12-29 (Knights 1095 review; Savage's ruling)

The audit above stands as written on the delivery date, and the "Fixes
made: none" record above is the delivery-time record. On Knights' go-getter
review (1095) and Savage's ruling, the following corrections were then
applied to the published package. No data, code or recorded result changed;
the package remains public in full.

- Retention headline replaced in Entrant/Contribution.txt,
  Release/README.md, Entrant/Decision.md and this file with the corrected
  sentence (see "What AskInk is", above): the two queues ask different
  locations (72 vs 64 ink answers), 123 counts answered positions only
  (128 slots, 5 skips), and grid-aligned retention holds by construction.
  The post-hoc disclosure — the aligned planner was designed after seeing
  the original loss — now sits next to the headline in each filing text.
  Retention and AP are nowhere merged into a single "improvement" claim
  (aligned AskInk mean AP 0.7275 still trails aligned uncertainty 0.7338,
  as the package already disclosed).
- Pilot claim rescoped (heading and Pilot section, above): form-level
  masking is verified; the shipped pair's key is public in this
  repository, so the pair is retired as a worked example and must not be
  used for a blinded trial; a fresh-pair protocol is recorded there.
- Root README.md and NOTICE.md added — a judge-facing entry point and a
  license-scope note (code MIT per Release/LICENSE; data, figures and
  demos CC BY-NC 4.0 or upstream terms per Release/CREDITS.md; integration
  fixtures are evaluation replays, not training material). NOTICE.md
  pointers added in Data/ and Pilot/.
- Replay claims scoped to the recorded environment and the replayed
  subset (Mechanical verification, above). Release/VILLA.md now states
  that `native_check.py` does not itself assert the pinned Villa revision
  (521da2e) or the zarr version; the named versions describe the recorded
  environment as installed.
- Entrant/Villa-PR.md proof sentence rewritten: the importer's own tests
  cover levels 0–1; the six-level, 65-plane verification belongs to the
  separate `native_check.py` harness.
- SHA256SUMS regenerated for the changed tree: 140 listed files.
  FIXES.md and the manifest itself remain outside it, and `verify.py`
  does not detect extra unlisted files.
