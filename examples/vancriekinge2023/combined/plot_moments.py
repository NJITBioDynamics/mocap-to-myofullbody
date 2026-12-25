"""Our sagittal hip, knee and ankle moments against the Plug-in-Gait moments stored in the dataset's C3D files.
  uv pip install matplotlib
  python plot_moments.py RESULTS [TRIAL ...]      RESULTS: run.sh's folder; figures and tables go to RESULTS/plots/
Without trials: moments_cycle.png, moments_stance.png (mean and SD over the subjects), moments_peaks.png (each subject's peak), moments_*.csv.
With trials: moments_<trial>.png, both moments over the trial.

Same frames for both. The foot in contact: where its ground force is measured, so foot_source 1 (alone on a plate), or
single support with the force of our estimate within 5 % of body weight of the plates' sum (midstance: the other foot
swings past close by, and foot_source is 0), and where Plug-in-Gait has its ground reaction. The foot in the air: always.
A foot on the floor beside the plates is left out: Plug-in-Gait then has no ground force in its moments.
Stance: contact to toe-off; gait cycle: contact to the next contact of the foot. A mean per subject
first, then over the subjects. One sign for all trials (pig_compare.py turns Plug-in-Gait's when a trial correlates
negatively). N m per kg: ours over our body mass; Plug-in-Gait's as stored, normalised by the mass it was given.
Left out: trials with impossible forces, FORCE below."""
import csv, os, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = os.path.abspath(sys.argv[1])
FORCE = {"SUBJ69_2", "SUBJ70_3", "SUBJ84_2", "SUBJ85_4", "SUBJ91_3"}  # force_problem of the package's trials.csv
J = [("Hip extension", "HipMoment", "hip_{}_ext"), ("Knee extension", "KneeMoment", "knee_{}_ext"), ("Ankle plantarflexion", "AnkleMoment", "ankle_{}_plantar")]
G = ("Able-bodied", "Stroke")
OURS, PIG, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"
P = np.linspace(0, 100, 101)
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "lines.solid_capstyle": "round", "legend.frameon": False})


def load(t):
  """per side: (ours [T, 3], Plug-in-Gait [T, 3]) N m/kg, NaN where not comparable; contact [T, 2]; seconds"""
  g = "sacr" if t.startswith("SUBJ") and int(t[4:].split("_")[0]) < 118 else "psis"
  k, c = np.load(f"{R}/{g}/kin/{t}.npz"), np.load(f"{R}/{g}/raw_cache/{t}.npz")
  L = list(c["other_labels"]); n = min(len(k["hip_r_ext"]), len(c["other_data"])); out = []
  for i, s in enumerate("lr"):
    S = s.upper()
    if any(S + x not in L for x in ("GroundReactionForce", "HipMoment", "KneeMoment", "AnkleMoment")):
      out.append(None); continue
    v = lambda lab, a: np.where(c["other_data"][:n, L.index(S + lab), a] == 0, np.nan, c["other_data"][:n, L.index(S + lab), a]).astype(float)
    c1 = k["foot_contact"][:n].astype(bool); down = c1[:, i]
    same = np.abs(k["foot_force"][:n, i, 2] - k["plates_fz"][:n]) < 0.05 * 9.81 * float(k["body_kg"])
    ok = (k["foot_source"][:n, i] == 1) | (down & ~c1[:, 1 - i] & same)
    ok = np.where(down, ok & np.isfinite(v("GroundReactionForce", 2)), True) & ~k["unsolved"][:n]
    a = np.stack([k[key.format(s)][:n] for *_, key in J], 1) / float(k["body_kg"]); b = np.stack([v(lab, 0) for _, lab, _ in J], 1) / 1000
    ok &= np.isfinite(a).all(1) & np.isfinite(b).all(1)
    out.append((np.where(ok[:, None], a, np.nan), np.where(ok[:, None], b, np.nan)))
  return out, k["foot_contact"][:n].astype(bool), np.arange(n) / float(k["rate"])


def curves(t):
  """(trial, {"stance", "cycle"}: [(ours, Plug-in-Gait)] [101, 3]) with a value in at least 90 % of the frames"""
  X, contact, _ = load(t); out = dict(stance=[], cycle=[])
  for i, x in enumerate(X):
    if x is None: continue
    e = np.flatnonzero(np.diff(contact[:, i].astype(int)))
    for q, a in enumerate(e):
      if not contact[a + 1, i]: continue
      for kind, w in (("stance", 1), ("cycle", 2)):
        if q + w >= len(e): continue
        b = e[q + w]; st = np.isfinite(x[0][a + 1:e[q + 1] + 1, 0])
        if e[q + 1] - a < 30 or st.mean() < 0.9: continue
        p = np.linspace(0, 100, b - a)
        out[kind].append([np.stack([np.interp(P, p, y[a + 1:b + 1, j]) for j in range(3)], 1) for y in x])  # NaN stays NaN
  return t, out


def figure(D, kind):
  """mean curves"""
  what = dict(stance="stance", cycle="the gait cycle")[kind]
  f, A = plt.subplots(2, 3, figsize=(11, 6.4), dpi=200, sharex=True, sharey="col")
  rows = []
  for r, g in enumerate(G):
    M = np.stack([x for s, x in sorted(D.items()) if (s[0] == "T") == r])  # [subject, ours / PiG, 101, 3]
    for j, (name, *_) in enumerate(J):
      ax = A[r, j]; ax.axhline(0, color="#b0b0b0", lw=1, zorder=1)
      for q, (lab, col) in enumerate((("This work", OURS), ("Plug-in-Gait (dataset)", PIG))):
        y = M[:, q, :, j]; n = np.isfinite(y).sum(0); u = n >= len(M) / 2
        m, sd = np.where(u, np.nanmean(y, 0), np.nan), np.nanstd(y, 0)
        ax.fill_between(P, m - sd, m + sd, color=col, alpha=0.13, lw=0); ax.plot(P, m, color=col, lw=2, label=lab)
        rows += [[g, name, lab, int(p), int(k), round(float(a), 4), round(float(b), 4)] for p, k, a, b in zip(P, n, m, sd)]
      if r == 0: ax.set_title(name, loc="left", fontsize=11, fontweight="bold")
      if r: ax.set_xlabel(dict(stance="Stance (%)", cycle="Gait cycle (%), from foot contact")[kind])
      ax.set_xlim(0, 100)
    A[r, 0].set_ylabel(f"{g} (n = {len(M)})\nMoment (N m/kg)")
  f.legend(*A[0, 0].get_legend_handles_labels(), loc="upper right", ncol=2, bbox_to_anchor=(0.99, 0.985))
  f.suptitle(f"Joint moments in {what}: this work and Plug-in-Gait", x=0.012, y=0.975, ha="left", fontsize=13, fontweight="bold")
  f.text(0.012, 0.012, "Lines: mean over subjects; bands: ± 1 SD. Only steps on the force plates.", color=INK2, fontsize=9)
  f.tight_layout(rect=(0, 0.03, 1, 0.95)); f.savefig(f"{R}/plots/moments_{kind}.png"); plt.close(f)
  with open(f"{R}/plots/moments_{kind}.csv", "w", newline="") as h:
    csv.writer(h).writerows([["group", "moment", "source", kind + "_pct", "subjects", "mean_Nm_per_kg", "sd_Nm_per_kg"]] + rows)


def peaks(D):
  """each subject's peak moment"""
  f, A = plt.subplots(2, 3, figsize=(11, 7.6), dpi=200); S = sorted(D); rows = {s: [s] for s in S}
  for j, (name, *_) in enumerate(J):
    V = np.array([np.nanmax(D[s][:, 10:, j], 1) for s in S])  # of the subject's mean curve, without the spikes at contact
    lo, hi = V.min() - 0.1, V.max() + 0.1
    for s, v in zip(S, V): rows[s] += [round(float(x), 3) for x in v]
    for r, g in enumerate(G):
      ax = A[r, j]; v = V[[(s[0] == "T") == r for s in S]]
      ax.plot([lo, hi], [lo, hi], color=INK2, lw=1.5, dashes=(4, 2.7), zorder=2)
      ax.scatter(v[:, 1], v[:, 0], s=34, color=OURS, edgecolor="white", lw=0.9, zorder=3)
      ax.set(xlim=(lo, hi), ylim=(lo, hi), aspect="equal"); ax.set_yticks(ax.get_xticks()); ax.set(xlim=(lo, hi), ylim=(lo, hi))
      d = v[:, 0] - v[:, 1]
      ax.text(0.04, 0.96, f"r = {np.corrcoef(v.T)[0, 1]:.2f}\nmean difference {d.mean():+.2f}".replace("-", "−"), transform=ax.transAxes, va="top", fontsize=9, color=INK)
      if r == 0: ax.set_title(name, loc="left", fontsize=11, fontweight="bold")
      else: ax.set_xlabel("Plug-in-Gait peak (N m/kg)")
      if j == 0: ax.set_ylabel(f"{g} (n = {len(v)})\nThis work, peak (N m/kg)")
  f.suptitle("Peak joint moment of each subject", x=0.012, y=0.98, ha="left", fontsize=13, fontweight="bold")
  f.text(0.012, 0.012, "One dot per subject; dashed line: equal values. Peak within 10–100 % of stance, which leaves out Plug-in-Gait's spikes at foot contact.", color=INK2, fontsize=9)
  f.tight_layout(rect=(0, 0.03, 1, 0.97), h_pad=2.5); f.savefig(f"{R}/plots/moments_peaks.png"); plt.close(f)
  with open(f"{R}/plots/moments_peaks.csv", "w", newline="") as h:
    csv.writer(h).writerows([["subject"] + [f"{n.split()[0].lower()}_{q}_peak_Nm_per_kg" for n, *_ in J for q in ("ours", "pig")]] + list(rows.values()))


def one(t):
  """a trial over time"""
  X, contact, s = load(t); f, A = plt.subplots(2, 3, figsize=(11, 5.6), dpi=200, sharex=True, sharey="col")
  for i, side in enumerate(("Left", "Right")):
    for j, (name, *_) in enumerate(J):
      ax = A[i, j]; ax.axhline(0, color="#b0b0b0", lw=1, zorder=1)
      if X[i] is not None:
        for y, lab, col in zip(X[i], ("This work", "Plug-in-Gait (dataset)"), (OURS, PIG)): ax.plot(s, y[:, j], color=col, lw=2, label=lab)
      if i == 0: ax.set_title(name, loc="left", fontsize=11, fontweight="bold")
      else: ax.set_xlabel("Time (s)")
    A[i, 0].set_ylabel(f"{side} leg\nMoment (N m/kg)")
  h = next((a.get_legend_handles_labels() for a in A[:, 0] if len(a.lines) > 1), ([], []))
  f.legend(*h, loc="upper right", ncol=2, bbox_to_anchor=(0.99, 0.985))
  f.suptitle(f"{t}: joint moments", x=0.012, y=0.975, ha="left", fontsize=13, fontweight="bold")
  f.text(0.012, 0.012, "Blank: that foot is on the floor without a usable force-plate reading.", color=INK2, fontsize=9)
  f.tight_layout(rect=(0, 0.03, 1, 0.95)); f.savefig(f"{R}/plots/moments_{t}.png"); plt.close(f)


if __name__ == "__main__":
  os.makedirs(R + "/plots", exist_ok=True)
  if sys.argv[2:]:
    for t in sys.argv[2:]: one(t)
    sys.exit()
  import warnings; warnings.filterwarnings("ignore", "Mean of empty|Degrees of freedom")
  T = [r["trial"] for r in csv.DictReader(open(R + "/trials.csv")) if r["trial"] not in FORCE]; C = {k: defaultdict(list) for k in ("stance", "cycle")}
  with ProcessPoolExecutor(8) as p:
    for t, x in p.map(curves, T, chunksize=8):
      for k, y in x.items():
        if y: C[k][t.split("_")[0]] += y
  for k in C:
    print(k, sum(map(len, C[k].values())), "of", len(C[k]), "subjects")
    C[k] = {s: np.nanmean(np.array(x), 0) for s, x in C[k].items()}  # a mean per subject
    figure(C[k], k)
  D = C["stance"]; peaks(D)
  for r, g in enumerate(G):
    for j, (name, *_) in enumerate(J):
      c = [(np.corrcoef(*x[:, k, j])[0, 1], np.abs(np.diff(x[:, k, j], axis=0)).mean()) for s, x in D.items() if (s[0] == "T") == r for k in [np.isfinite(x[:, :, j]).all(0)]]
      print(f"{g:12}{name:22} median over subjects: curve r {np.median([a for a, _ in c]):.2f}, mean absolute difference {np.median([b for _, b in c]):.2f} N m/kg")
