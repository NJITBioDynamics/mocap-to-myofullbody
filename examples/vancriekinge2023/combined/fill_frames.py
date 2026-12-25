"""Single frames of a trial's kinetics without a value (the vertical ground force passes through zero in a recording
with unusable forces: SUBJ85_4, frame 312) become the mean of the frames beside them; the muscle step stops on them.
Prints the trials changed, for run.sh to solve their muscles again.  M2M_DATASET, M2M_ROOT: the study"""
import glob, os, sys
import numpy as np
sys.path.insert(0, os.environ["PYTHONPATH"])
from pipeline import config

for f in sorted(glob.glob(os.path.join(config.KIN_DIR, "*.npz"))):
  z = dict(np.load(f, allow_pickle=True))
  if np.isfinite(z["hip_r_ext"]).all():
    continue
  t = os.path.basename(f)[:-4]
  u = np.load(os.path.join(config.IK_DIR, f"{t}.npz"))["unsolved_frames"]
  T, n = len(u), 0
  for i in np.flatnonzero(~np.isfinite(z["hip_r_ext"]) & ~u):
    if not 0 < i < T - 1 or not np.isfinite(z["hip_r_ext"][[i - 1, i + 1]]).all():
      continue
    for k, a in z.items():
      if a.dtype.kind == "f" and a.ndim and len(a) == T and not np.isfinite(a[i]).all():
        a[i] = np.where(np.isfinite(a[i]), a[i], (a[i - 1] + a[i + 1]) / 2)
    n += 1
  if n:
    np.savez_compressed(f[:-4] + ".part.npz", **z)
    os.replace(f[:-4] + ".part.npz", f)
    print(t)
