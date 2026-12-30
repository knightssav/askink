# Run a timed review

## Two-person practice on P.Herc. 343P

Give one person **A.html** and a different person **B.html** from the Pilot folder. Each file opens locally. Send each tester only their own file. Keep the answer key, code, AI results, demos and other form away from both people until the exercise ends. Ask them to use a current desktop browser. The files send nothing automatically.

**Shipped-pair warning.** The Pilot pair included in this repository is a worked example whose key is public in this repository — Coordinator.html, coordinator.json and private.npz are published alongside the two forms — so it must not be used for a blinded trial. For a real trial, generate a fresh pair with `pilot.py make` into a private location; never publish its coordinator or private files; shuffle presentation order per form with the permutation kept coordinator-side; and drop the shared `trial_id` from the forms.

The forms show the same registered infrared photograph with different ordered questions. Neither contains detector pixels, a policy name or the answer key. A reviewer judges the exact center of each crosshair as ink, clear papyrus or uncertain. Starting the exercise begins a three-minute local timer. Export JSON after 32 attempts or when time runs out. Record any interruptions. Use original filenames and anonymized participant codes. Ask what was hardest and whether they could use the tool in their normal work. Get permission before quoting feedback or sharing responses.

Open **Coordinator.html** locally after both returns. Select review-A.json and review-B.json. The summary shows direct point counts and timing. For surrounding map metrics, from the release folder run the following with the Pilot folder next to Release.

```sh
python pilot.py score ../Pilot/review-A.json ../Pilot/review-B.json > ../pilot-result.json
```

The score script needs private.npz and coordinator.json alongside the two original forms. To generate a fresh pair with a new trial ID and randomized policy assignment, use `python pilot.py make ../Data ../NewPair` and score it with `--folder ../NewPair`. The key checks detect mistakes, not deliberate forgery. Timing starts on Start review and stops at the last decision for a complete set or at export for an incomplete set, capped at 180 seconds. A background tab is still on the clock. The first exported result is the record. No autosave, restart or second attempt.

This optical exercise can reveal UI defects, registration trouble, false ink and missed strokes. It reuses a selected public fragment. Its two reviewers are confounded with the two queues. A positive difference cannot establish superiority or an effect on unopened scrolls. The included results do not contain a completed human review.

## A better study on new fields

Choose four new fields on at least two scrolls before inspecting results. Pick an independent evidence source an annotator can inspect and a separate fixed reference for scoring. Keep held-out labels away from the forms. Use an ordinary support mask independent of positive marks. Record detector, pitch, crop origin, version, available views and the planned comparison in advance.

```sh
python trial.py detector.tif field1 --pitch 9.36 --mask valid.png --reference registered-ir.png
python trial.py detector.tif field1 --pitch 9.36 --mask valid.png --score A.json B.json known.png ink.png > field1-metrics.json
```

Choose `--compact` on generation only for a prespecified compact study. Without a reference the form shows only the original detector. Give both reviewers the same independent evidence outside the form. Never request guesses from a detector alone. trial.py tests the standard level-0 planner. Answer timing is diagnostic. The CLI will reject exposed answer keys, simulations, incompatible trial IDs and malformed records. Pilot exports cannot create manual training files.

1. Two experienced reviewers each see each field once. Counterbalance the schedules privately using coordinator.json. Give each reviewer two AskInk and two uncertainty queues. Keep assignments concealed. Record elapsed time and access problems.
2. After time expires retain skips and unvisited points. Compare correct scorable calls per minute, fraction scorable, false ink, missed strokes and change in AP outside the union of both queues and farther than 250 µm. Use equal field weights. Show every loss and leave out each field in turn. If a mask lacks both classes its metric is null.
3. Separately compare with the team's normal annotation tool on matched fields with equal time. An independent reviewer should inspect shuffled before/after views for damaged strokes. Stop applying inferred corrections if damage increases. Require improvement across both reviewers and across fields before claiming time savings. Click counts alone do not suffice.

## Suggested tester note

Please try one three-minute ink review. Download the attached HTML, open it in a desktop browser and press Start review. Judge only the center of the crosshair. Skip anything ambiguous. Export the JSON before closing and return it to the coordinator. The file includes decisions and timing. Please mention any interruptions, unclear points or controls that got in the way. Let us know if we may quote your comments.
