"""failed_trials.csv: where and when every FAIL trial has its problem.  python failed_trials.py RESULTS"""
import csv, sys
import numpy as np
import make_package as mp


def runs(b, gap):
  """[(first, last)] of the true frames, joined over gaps up to `gap` frames"""
  i = np.flatnonzero(b)
  return [(s[0], s[-1]) for s in np.split(i, np.flatnonzero(np.diff(i) > gap) + 1)] if len(i) else []


def where(z, reason, H):
  """(joints over 15 rad/s, or the arm without markers; its times)"""
  if "flips" in reason:
    v = np.abs(np.diff(z["qpos"][:, [a for _, a in H]].astype(float), axis=0)) * float(z["rate"]) > 15
    n = v.sum(0)
    return " ".join(H[i][0] for i in np.argsort(-n, kind="stable") if n[i]), runs(v.any(1), 5)
  if "limb_lost_s" in reason:  # the longest time with two of an arm's markers missing or over 60 mm off
    names, best = [str(x) for x in z["marker_names"]], []
    for side, arm in (("L", "left"), ("R", "right")):
      e = z["marker_error"][:, [names.index(side + q) for q in ("ELB", "WRA", "WRB", "FIN") if side + q in names]]
      best += [(b - a, arm + " arm markers", [(a, b)]) for a, b in runs((np.isnan(e) | (e > 0.06)).sum(1) >= 2, 2)]
    if best: return max(best)[1:]
  return "", []


if __name__ == "__main__":
  rep, qa, H = mp.inputs(); out = []
  for x in csv.DictReader(open(mp.R + "trials.csv")):
    if x["quality"] != "FAIL": continue
    z = np.load(f"{mp.R}myofullbody/{x['subject']}/{x['trial']}.npz"); hz = float(z["rate"])
    j, t = where(z, x["fail"], H)
    out.append([x["trial"], x["subject"], mp.trial((x, rep[x["trial"]], qa[x["trial"]], H))[0], x["fail"], j,
                " ".join(f"{a / hz:.2f}-{(b + 1) / hz:.2f}" for a, b in t), f"{len(z['qpos']) / hz:.2f}"])
  with open(mp.R + "failed_trials.csv", "w", newline="") as f:
    csv.writer(f).writerows([["trial", "subject", "problem_area", "reason", "where", "times_s", "length_s"]] + out)
  print(len(out), "failed trials")
