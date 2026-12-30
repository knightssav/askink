"""Exploratory check for dependence on the origin of the candidate lattice."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from askink import ranking, update, questions
from bench import avoid, oracle, metrics
import sources


def study(job):
    case, cache = job
    p, valid, pitch = sources.load_map(cache, case)
    q = ranking(p, valid)
    gap = round(95/pitch)//3
    plans = {}
    for dx in (0, gap, 2*gap):
        for dy in (0, gap, 2*gap):
            pads = ((dy, 0), (dx, 0))
            qp, vp = np.pad(q, pads), np.pad(valid, pads)
            for policy in ('reach', 'uncertain'):
                points = questions(qp, vp, pitch, 32, policy)
                plans[dx, dy, policy] = points - [dx, dy]
    known, y = sources.load_labels(cache, case)
    score = avoid(known, plans.values(), pitch, 0)
    rows = []
    for (dx, dy, policy), points in plans.items():
        answers = oracle(points, known, y)
        z = update(q, valid, pitch, points, answers)
        rows.append(dict(case=case, dx=dx, dy=dy, policy=policy,
                         skip=answers.count(None), **metrics(y[score], z[score])))
    print(case, 'done', flush=True)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('output', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        groups = list(pool.map(study, [(k, args.cache) for k in sources.CASES[:5]]))
    with args.output.open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(groups[0][0]), lineterminator='\n')
        writer.writeheader()
        for rows in groups:
            writer.writerows(rows)
