"""Compare a run with another one, or with the shared package: grades, models and every array of every trial.
  python compare.py NEW REFERENCE      each: run.sh's folder, or the package. Exit code 1 if anything is beyond the limits"""
import csv, glob, os, sys
import mujoco
import numpy as np
from concurrent.futures import ProcessPoolExecutor

N, R = (os.path.abspath(x) + "/" for x in sys.argv[1:3])
# largest difference taken as the same result (another processor or maths library changes the last digits)
LIMIT = dict(qpos=1e-3, marker_error=1e-4, moments=0.5, grf=1.0, cop=1e-3, muscle_force=5.0, activation=0.01, moment_reserve=0.5)


def trial(f):
  a, b = np.load(N + f), np.load(R + f); d = {}
  if set(a.files) != set(b.files): return f, "arrays differ", d
  for k in a.files:
    x, y = a[k], b[k]
    if x.shape != y.shape: return f, k + " shape", d
    if np.array_equal(x, y, equal_nan=x.dtype.kind == "f"): continue
    if x.dtype.kind != "f": d[k] = float(np.mean(x != y)); continue  # share of the values
    d[k] = np.inf if (np.isnan(x) != np.isnan(y)).any() else float(np.nanmax(np.abs(x - y)))
  return f, "", d


def model(f):
  """(file, largest relative difference of any number of the two models as MuJoCo loads them)"""
  a, b = (mujoco.MjModel.from_xml_path(p + f) for p in (N, R)); d = 0.0
  for k in dir(a):
    x, y = getattr(a, k), getattr(b, k)
    if k[0] == "_" or not isinstance(x, np.ndarray) or k in ("paths",): continue
    if x.shape != y.shape: return f, np.inf
    if x.size and x.dtype.kind in "fiu": d = max(d, float(np.abs(x.astype(float) - y).max() / max(np.abs(y.astype(float)).max(), 1e-12)))
  return f, d


if __name__ == "__main__":
  L = lambda p, e: {x[len(p):] for x in glob.glob(p + "myofullbody/*/*" + e)}
  bad = 0
  for e in (".npz", "model.xml", "scale.json", "markers.csv"):
    a, b = L(N, e), L(R, e); bad += len(a ^ b)
    print(f"{e}: {len(a)} files, {len(b)} in the reference", *sorted(a ^ b)[:10])
    if e == "model.xml":
      with ProcessPoolExecutor(8) as p: x = sorted(((d, f) for f, d in p.map(model, sorted(a & b))), reverse=True)
      o = sum(d > 1e-6 for d, _ in x); bad += o
      print(f"  loaded models identical: {sum(d == 0 for d, _ in x)}, largest relative difference {x[0][0] if x else 0:.2g}, beyond 1e-6: {o}")
    elif e != ".npz":
      x = [f for f in sorted(a & b) if open(N + f).read() != open(R + f).read()]
      print("  files not identical:", len(x), *x[:5])
  with ProcessPoolExecutor(8) as p:
    res = list(p.map(trial, sorted(L(N, ".npz") & L(R, ".npz")), chunksize=8))
  print("trials bit-identical:", sum(not e and not d for _, e, d in res), "of", len(res))
  for f, e, _ in res:
    if e: print(" ", f, e); bad += 1
  for k in sorted({k for *_, d in res for k in d}):
    v = sorted(((d[k], f) for f, _, d in res if k in d), reverse=True); o = sum(x > LIMIT.get(k, 0.01) for x, _ in v); bad += o
    print(f"  {k}: differs in {len(v)} trials, largest {v[0][0]:.2g} ({os.path.basename(v[0][1])}), beyond {LIMIT.get(k, 0.01)}: {o}")
  g = [{r["trial"]: r["quality"] for r in csv.DictReader(open(p + "trials.csv"))} for p in (N, R)]
  x = [(t, q, g[1].get(t)) for t, q in g[0].items() if q != g[1].get(t)]; bad += len(x)
  print("grades that differ:", len(x), *x[:10])
  print("SAME RESULTS" if not bad else "DIFFERENT")
  sys.exit(bool(bad))
