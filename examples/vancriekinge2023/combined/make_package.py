"""The deliverable: all models with relative mesh paths, all trials, tables with the problem columns.
  python make_package.py RESULTS OUT      RESULTS: run.sh's folder; OUT: a new folder. README.md and load_example.py: share/"""
import collections, csv, json, os, re, shutil, sys
import numpy as np, mujoco
from concurrent.futures import ProcessPoolExecutor
X = os.path.dirname(os.path.abspath(__file__)) + "/"
C, R = os.path.abspath(X + "../../..") + "/", os.path.abspath(sys.argv[1]) + "/"
A = C + "mocap2myo/assets/myofullbody/"
KEEP = {"SUBJ69_2"}  # force problem just under the limit after the ankle fix (1.6 x body weight; hip moments still 4.7 N m/kg)
ORDER = ["legs", "arms", "trunk", "fit", "calibration"]


def joint_area(n):
  if re.match(r"(hip_|knee|ankle|subtalar|mtp)", n): return "legs"
  return "trunk" if re.match(r"(flex_extension|lat_bending|axial_rotation|Abs_|L\d_)", n) else "arms"


def marker_area(l):
  if re.match(r"[LR](THI|KNE|TIB|ANK|HEE|TOE)", l): return "legs"
  return "arms" if re.match(r"[LR](SHO|UPA|ELB|FRM|WRA|WRB|FIN)", l) else "trunk"


def inputs():
  """report.json and qa.json of both groups, and the hinge joints with their place in qpos"""
  rep, qa = {}, {}
  for g in ("sacr", "psis"):
    rep.update(json.load(open(f"{R}{g}/ik/report.json"))); qa.update(json.load(open(f"{R}{g}/ik/qa.json")))
  m = mujoco.MjModel.from_xml_path(R + "myofullbody/SUBJ01/model.xml")
  return rep, qa, [(m.joint(i).name, int(m.jnt_qposadr[i])) for i in range(m.njnt) if m.jnt_type[i] == mujoco.mjtJoint.mjJNT_HINGE]


def trial(a):
  """(problem areas of every flag of the trial, force problem)"""
  x, rep, qa, H = a
  z = np.load(f"{R}myofullbody/{x['subject']}/{x['trial']}.npz"); s = set()
  for k in (x["fail"] + " " + x["warn"]).split():
    if k == "flips":  # hinge joints over 15 rad/s, as pipeline/qa.py
      v = (np.abs(np.diff(z["qpos"][:, [i for _, i in H]].astype(float), axis=0)) * float(z["rate"]) > 15).any(0)
      s |= {joint_area(n) for (n, _), b in zip(H, v) if b}
    elif k == "limb_lost_s": s |= {"arms" if l.startswith("arm") else "legs" for l, t in qa["limb_lost_s"].items() if t > 0.1}
    elif k == "gap_max": s.add(marker_area(rep["gap_worst"]))
    elif k.startswith("stand"): s.add("legs")
    else: s.add("calibration" if k == "calib_stand" else "fit")
  kg = float(z["body_kg"]); n = list(z["moment_names"]); L = [i for i, q in enumerate(n) if q.split("_")[0] in ("hip", "knee", "ankle")]
  M = np.where(z["moment_uncertain"], 0, np.abs(z["moments"]))[:, L].max() / kg
  return " ".join(sorted(s, key=ORDER.index)), "yes" if np.abs(z["grf"][..., 2]).max() / kg / 9.81 > 1.75 or M > 10 or x["trial"] in KEEP else ""


def subject(a):
  s, P = a
  d = f"{P}myofullbody/{s}/"; os.makedirs(d)
  for f in os.listdir(f"{R}myofullbody/{s}"):
    if f != "model.xml": shutil.copy2(f"{R}myofullbody/{s}/{f}", d + f)
  t, n = re.subn(r'(meshdir|texturedir)="[^"]*"', r'\1="../../meshes_root/"', open(f"{R}myofullbody/{s}/model.xml").read())
  assert n == 2, s
  open(d + "model.xml", "w").write(t)
  return set(re.findall(r'file="([^"]*)"', t))


if __name__ == "__main__":
  P = os.path.abspath(sys.argv[2]) + "/"; rep, qa, H = inputs()
  rows = list(csv.DictReader(open(R + "trials.csv"))); os.makedirs(P)
  with ProcessPoolExecutor(12) as p:
    for x, (a, f) in zip(rows, p.map(trial, [(x, rep[x["trial"]], qa[x["trial"]], H) for x in rows])):
      x["problem_area"], x["force_problem"] = a, f
    files = set().union(*p.map(subject, [(s, P) for s in sorted(os.listdir(R + "myofullbody"))]))
  for f in files:
    os.makedirs(os.path.dirname(f"{P}meshes_root/{f}"), exist_ok=True); shutil.copy(A + f, f"{P}meshes_root/{f}")
  with open(P + "trials.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["trial", "subject", "quality", "problem_area", "force_problem", "fail", "warn", "marker_residual_mm"]); w.writeheader(); w.writerows(rows)
  shutil.copy(R + "anthropometrics.csv", P + "subjects.csv")
  for f in ("README.md", "load_example.py"): shutil.copy(X + "share/" + f, P)
  os.makedirs(P + "licenses")
  for s, d in ((A + "LICENSE", "MODEL_LICENSE"), (A + "NOTICE", "MODEL_NOTICE"), (C + "LICENSE", "CODE_LICENSE"), (C + "NOTICE", "CODE_NOTICE")): shutil.copy(s, P + "licenses/" + d)
  print(len(rows), "trials;", len(files), "mesh files;", collections.Counter(x["quality"] + ": " + (x["problem_area"] or "-") for x in rows if x["quality"] == "FAIL"), [x["trial"] for x in rows if x["force_problem"]])
