"""Exploratory changes at one working-score cutoff without label-based threshold resetting."""
import argparse
import csv
from pathlib import Path
import json
import numpy as np
from askink import ranking, update, questions
from bench import avoid, oracle
import sources


def study(case, cache):
    p, valid, pitch = sources.load_map(cache, case)
    q = ranking(p, valid)
    plans = {k: questions(q, valid, pitch, 64, k) for k in ('reach','uncertain')}
    known, y = sources.load_labels(cache, case)
    score = avoid(known, plans.values(), pitch, 0)
    baseline = (q[score] >= 0.5)
    truth = y[score]
    wrong = truth != baseline
    rows = []
    for policy, pts in plans.items():
        for count in (0, 32, 64):
            if not count and policy != 'reach':
                continue
            answers = oracle(pts[:count], known, y)
            z = update(q, valid, pitch, pts, answers)
            pred = z[score] >= 0.5
            mistakes = pred != truth
            rows.append(dict(case=case, policy=policy if count else 'raw', count=count,
                             scored=len(truth), skip=answers.count(None), tp=int((pred & truth).sum()),
                             fp=int((pred & ~truth).sum()), fn=int((~pred & truth).sum()),
                             fixed=int((wrong & ~mistakes).sum()), harmed=int((~wrong & mistakes).sum())))
    print(case, 'done', flush=True)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with args.output.open('x', newline='') as f:
        for i, case in enumerate(sources.CASES):
            rows = study(case, args.cache)
            if i == 0:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
                writer.writeheader()
            writer.writerows(rows)
