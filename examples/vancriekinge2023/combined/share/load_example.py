"""Load one subject's model and one walking trial; print a summary, optionally play the motion.

  python load_example.py                      SUBJ01, trial SUBJ01_1
  python load_example.py TVC05 TVC05_4        another trial (see trials.csv)
  python load_example.py SUBJ01 SUBJ01_1 --view

Needs: pip install mujoco numpy   (MuJoCo 3.3.3 or newer)
"""
import csv
import sys
import time
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent


def load(subject, trial):
  m = mujoco.MjModel.from_xml_path(str(HERE / "myofullbody" / subject / "model.xml"))
  return m, np.load(HERE / "myofullbody" / subject / f"{trial}.npz")


def joint_moment(z, name):
  """A leg joint moment (N m), NaN where it does not rest on that foot's own force plate."""
  i = list(z["moment_names"]).index(name)
  foot = 0 if "_l_" in name else 1  # feet are stored left, right
  return np.where(z["on_plate"][:, foot] & ~z["moment_uncertain"][:, i], z["moments"][:, i], np.nan)


def main():
  a = [x for x in sys.argv[1:] if x != "--view"]
  subject = a[0] if a else "SUBJ01"
  rows = [r for r in csv.DictReader(open(HERE / "trials.csv", encoding="utf-8")) if r["subject"] == subject]
  row = next((r for r in rows if len(a) < 2 or r["trial"] == a[1]), None)
  if row is None:
    raise SystemExit(f"no such trial; trials of {subject}: {', '.join(r['trial'] for r in rows) or 'none'}")
  trial = row["trial"]
  m, z = load(subject, trial)
  d = mujoco.MjData(m)
  q = z["qpos"]
  print(f"{trial}: {len(q)} frames at {float(z['rate']):.0f} Hz, body mass {m.body_mass.sum():.1f} kg")
  print(f"quality {row['quality']}, problem area: {row['problem_area'] or 'none'}, "
        f"force problem: {row['force_problem'] or 'no'}")
  # an angle: every joint but the root is one value; its place in qpos comes from the model
  knee = np.degrees(q[:, m.joint("knee_angle_r").qposadr[0]])
  print(f"right knee angle {knee.min():.0f} to {knee.max():.0f} deg")
  k = joint_moment(z, "knee_r_ext")
  if np.isfinite(k).any():
    print(f"right knee extension moment, plate-measured frames: {np.nanmin(k):.0f} to {np.nanmax(k):.0f} N m")
  if "--view" in sys.argv:
    from mujoco import viewer
    with viewer.launch_passive(m, d) as v:
      while v.is_running():
        for x in q:
          if not v.is_running():
            break
          d.qpos[:] = x
          mujoco.mj_forward(m, d)
          v.sync()
          time.sleep(1 / float(z["rate"]))


if __name__ == "__main__":
  main()
