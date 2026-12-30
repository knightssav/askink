"""Post hoc check using budgets.py masks. Charge all slots, keep equal counts of answers.

Both queues spend the full 32 or 64 slots. Keep only the first k non-skips
in order, where k is the smaller observed count at that budget in this field.
No replacement questions. No class balancing. Do not change the scoring set.
"""
import argparse
import csv
from statistics import mean

from askink import POLICIES, questions, ranking, update
from bench import avoid, metrics, oracle
import sources


def run(case, cache):
    p, v, pitch = sources.load_map(cache, case)
    q = ranking(p, v)
    plans = {s: questions(q, v, pitch, 64, s) for s in POLICIES if s != 'random'}
    random = [questions(q, v, pitch, 64, 'random', i) for i in range(20)]
    known, y = sources.load_labels(cache, case)
    score = avoid(known, [*plans.values(), *random], pitch, 0)
    for count in (32, 64):
        calls = {s: oracle(plans[s][:count], known, y) for s in ('reach', 'uncertain')}
        keep = min(count - a.count(None) for a in calls.values())
        for policy, ans in calls.items():
            observed = [i for i, a in enumerate(ans) if a is not None]
            prefix = observed[keep - 1] + 1 if keep else 0
            used = ans[:prefix]
            z = update(q, v, pitch, plans[policy], used)
            yield dict(case=case, policy=policy, charged=count, skips=ans.count(None),
                       discarded=len(observed) - keep, used=keep, through_slot=prefix,
                       ink=used.count(1), clear=used.count(0), **metrics(y[score], z[score]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('output')
    args = parser.parse_args()
    rows = [row for case in ('0841', '0009b', 'w058', 'w060') for row in run(case, args.cache)]
    with open(args.output, 'x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for count in (32, 64):
        for policy in ('reach', 'uncertain'):
            group = [r for r in rows if r['charged'] == count and r['policy'] == policy]
            print(count, policy, 'answers', sum(r['used'] for r in group),
                  'mean AP', round(mean(r['AP'] for r in group), 8))
