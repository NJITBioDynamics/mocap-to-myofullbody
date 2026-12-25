"""Play the failed trials around their problem, in slow motion (failed_trials.csv, of failed_trials.py, has the times).
RESULTS, run.sh's folder, comes first in every command:

  python review_failed.py RESULTS                    list them
  python review_failed.py RESULTS SUBJ108_2          one trial: 0.4 s before to 0.4 s after each problem, at 1/5 speed
  python review_failed.py RESULTS SUBJ108_2 --full   the whole trial (also --speed 1)
  python review_failed.py RESULTS all                one after another: close the window for the next, Ctrl+C in the terminal to stop

In the window: space pauses, the left / right arrow steps one frame. The floor turns red during the problem.
"""
import argparse
import csv
import os
import sys
import time

import mujoco
import numpy as np

R = os.path.abspath(sys.argv.pop(1)) if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else sys.exit(__doc__)
SPACE, RIGHT, LEFT = 32, 262, 263
GREY, RED = [0.55, 0.58, 0.62, 1], [0.8, 0.25, 0.2, 1]


def load(row):
  f = f"{R}/myofullbody/{row['subject']}/"
  spec = mujoco.MjSpec.from_file(f + "model.xml")
  spec.worldbody.add_geom(name="review_floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[20, 20, 0.1], rgba=GREY, contype=0, conaffinity=0)
  return spec.compile(), np.load(f + row["trial"] + ".npz")


def segments(row, n, rate, full):
  """[(first, last)] frames to play, and [n] frames of the problem."""
  bad = np.zeros(n, bool)
  t = [tuple(float(x) for x in w.split("-")) for w in row["times_s"].split()]
  for a, b in t:
    bad[int(round(a * rate)):int(round(b * rate)) + 1] = True
  if full or not t:
    return [(0, n)], bad
  near = np.zeros(n, bool)
  for a, b in t:
    near[max(0, int((a - 0.4) * rate)):int((b + 0.4) * rate) + 1] = True
  e = np.flatnonzero(np.diff(np.r_[0, near.astype(int), 0]))
  return list(zip(e[::2], e[1::2])), bad


def play(row, speed, full):
  from mujoco import viewer
  m, z = load(row)
  d, q, rate = mujoco.MjData(m), z["qpos"], float(z["rate"])
  seg, bad = segments(row, len(q), rate, full)
  frames = [i for a, b in seg for i in range(a, b)]
  floor = m.geom("review_floor").id
  s = dict(k=0, pause=False)

  def key(c):
    if c == SPACE:
      s["pause"] = not s["pause"]
    elif c in (LEFT, RIGHT):
      s["pause"] = True
      s["k"] = (s["k"] + (1 if c == RIGHT else -1)) % len(frames)

  print(f"{row['trial']}: {row['where']} | problem at {row['times_s'] or 'the whole trial'} s | playing "
        + ", ".join(f"{a / rate:.2f}-{b / rate:.2f} s" for a, b in seg), flush=True)
  with viewer.launch_passive(m, d, key_callback=key, show_left_ui=False, show_right_ui=False) as v:
    v.cam.type, v.cam.trackbodyid = mujoco.mjtCamera.mjCAMERA_TRACKING, m.body("sacrum").id if "sacrum" in [m.body(i).name for i in range(m.nbody)] else 1
    v.cam.distance, v.cam.elevation, v.cam.azimuth = 3.0, -10, 60
    while v.is_running():
      i = frames[s["k"]]
      d.qpos[:] = q[i]
      d.time = i / rate
      mujoco.mj_forward(m, d)
      m.geom_rgba[floor] = RED if bad[i] else GREY
      v.sync()
      time.sleep(1 / rate / speed if not s["pause"] else 0.02)
      if not s["pause"]:
        s["k"] = (s["k"] + 1) % len(frames)


def main():
  p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  p.add_argument("trial", nargs="?", help="a trial, or all")
  p.add_argument("--full", action="store_true", help="the whole trial")
  p.add_argument("--speed", type=float, default=0.2, help="1: real speed (default 0.2)")
  a = p.parse_args()
  if a.speed <= 0:
    p.error("--speed must be above 0")
  rows = list(csv.DictReader(open(R + "/failed_trials.csv")))
  if not a.trial:
    for r in rows:
      print(f"{r['trial']:10} {r['problem_area']:22} {r['where'][:44]:46}{r['times_s'] or 'whole trial'}")
    return
  sel = rows if a.trial == "all" else [r for r in rows if r["trial"] == a.trial]
  if not sel:
    sys.exit(f"{a.trial} is not a failed trial; run without arguments for the list")
  for r in sel:
    play(r, a.speed, a.full)


if __name__ == "__main__":
  try:
    main()
  except KeyboardInterrupt:
    print()
