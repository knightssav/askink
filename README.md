# AskInk

AskInk plans a fixed queue of 32 single-pixel ink questions on the grid the
target Villa pyramid level will retain, so a reviewer's verified decisions
survive multiscale label conversion instead of disappearing. It never moves
a reviewed point or paints an inferred answer into the label masks; only
directly reviewed positions enter the manual label masks.

**Headline result.** In a replay on four public fields, a level-2-aligned
32-question queue kept all 123 of its answered positions (128 slots,
5 skips) through Villa conversion, versus 5 of 123 answered for the
unaligned queue; the queues ask different locations (72 vs 64 ink answers),
and any grid-aligned sampler retains its answers by construction. The
aligned planner was designed after seeing the original loss. These are
public replays, not a blind holdout.

## Where things live

- [Release/](Release/) — the standalone release: code, documentation,
  evidence and the optional Villa CSV importer patch. Start with
  [Release/README.md](Release/README.md).
- [Entrant/Contribution.txt](Entrant/Contribution.txt) — the entrant's
  contribution statement.
- [Entrant/Decision.md](Entrant/Decision.md) — the entrant's self-critical
  decision memo.
- [FIXES.md](FIXES.md) — the independent verification and claims audit,
  including the 2026-12-29 corrections record.
- `verify.py` + `SHA256SUMS` — the content manifest. It lists 140 files;
  FIXES.md and the manifest itself sit outside it, and `verify.py` checks
  listed files only — it does not detect extra unlisted files.

## License scope

Code is MIT — see [Release/LICENSE](Release/LICENSE) and
[NOTICE.md](NOTICE.md). Data, figures, HTML demos and the Pilot pack are
CC BY-NC 4.0 or carry upstream terms; per-source terms are listed in
[Release/CREDITS.md](Release/CREDITS.md). The integration fixtures are
evaluation replays and must not be used for training.
