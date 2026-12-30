# Reproduce the December build

The three HTML examples, two timed forms and point scorer need only a local browser. The analysis uses Python 3.12.14 with the three libraries in requirements.txt. Results were tested on Linux x86-64. No GPU, model downloads, accounts or Google Drive are required. Native conversion is an additional test with a separate Villa environment.

## Verify the core

Run commands from the folder containing askink.py. Use a new output folder. The full handoff contains the pinned inputs in ../Data. A source-only checkout can use `python sources.py ../Data` first. The photo and panel loaders retrieve their own missing inputs when needed. All downloads use pinned public GitHub objects with checksums. To stay offline, use the intact handoff and verify its manifest first.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
python sources.py ../Data --offline
python retention.py ../Data ../retention.csv --fixtures ../check-inputs
```

On Windows, activate using `.venv\Scripts\Activate.ps1` in PowerShell. Compare ../retention.csv with followup/retention.csv and ../check-inputs with integration/fixtures. The local browser test additionally needs Playwright's Python package and a Chromium executable. Run `python smoke_browser.py /path/to/chromium ../Pilot` after the pilot is present. It uses synthetic clicks only and creates no persistent scores.

## Rerun the study

```sh
python replay.py ../Data ../replay --jobs 2
```

The script checks all primary and follow-up CSVs and the original JSON question and answer files. Use one worker to limit memory. Allow several minutes. Hardware, library or platform differences can change low-order floating point digits. For the 64-question plan, see PLAN.md. The added 32-question retention test and small-field checks use followup/PLAN.md. The AI responses in field_check.py, blind.py and optical.py are frozen. Reruns score them again without calling a model. Rebuild the shuffled photo sheets with `python optical.py ../Data ../cards --cards`. To check the actual optional importer, native conversion and geometry-only discovery, see VILLA.md.

## Rebuild the examples

```sh
python figures.py ../Data ../plates
python comparison.py ../Data ../plates
python figures.py ../Data ../infrared.html --demo
python figures.py ../Data ../w058.html --demo --case w058
python figures.py ../Data ../w060.html --demo --case w060
python pilot.py make ../Data ../fresh-pair
```

The optical demo uses Hecate. To replay its JSON with the CLI, supply ../Data/maps/hecate-9.6um.png at pitch 8.64 with the default count. The two turn demos use the first array from `sources.load_map('../Data','w058')` or w060 saved as .npy at pitch 8.64. The independent pilot uses v8-in and a cropped photograph. Always score the two pilot returns with the key created in the same run.

The fixed four-page report uses the supplied figures. Running `python report.py note.pdf` additionally needs ReportLab 4.4.9 and the Open Sans Regular, Semibold, Bold and ExtraBold TTF files in OPEN_SANS or the default Linux Open Sans directory. Update the text if the study changes.
