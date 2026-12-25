# Combined models: each subject's segment lengths and body mass

MyoFullBody models with the per-segment lengths of `scale_factors/reference/` and each subject's body mass, and the 600
walking trials' motions, joint moments and muscle forces on them. **To reproduce everything, step by step: [REPRODUCE.md](REPRODUCE.md).**

    uv venv --python 3.10 .venv && uv pip install -r scale_factors/requirements.txt && uv pip install --no-deps -e .
    examples/vancriekinge2023/combined/run.sh RAW OUT [WORKERS]      # from the repository's root

RAW is the C3D release, with `138_HealthyPiG_10.05/` and `50_StrokePiG/` directly in it; OUT a new folder. The result is
`OUT/myofullbody/<subject>/` (`model.xml`, `scale.json`, `markers.csv`, one `<trial>.npz` per trial), with `trials.csv` (quality
grades), `summary.txt` (against Plug-in-Gait) and `verify.txt` (checks). `OUT/sacr/` and `OUT/psis/` are working files.
`run.sh` sets a weaker stance-foot lock than the default (`M2M_IK_ANCHOR_W=0.5`): at 3 the ankle jumped at foot-off in 66 trials.
And `M2M_KIN_PLATE_FOOT=contact`: a plate belongs to the standing foot also while the other swings past close by; without it the leg moments step in
midstance and a foot on two plates can lose the force of one.
The scale factors are used as they are in `reference/`; `scale_factors/compute.sh` computes them again.

| | |
|---|---|
| `body_mass.csv` | the subjects' table of the run: `Weight` = the mass used (kg), `RecordedWeight`, `MassSource` |
| `set_masses.py` | makes `body_mass.csv` from the evidence, with the subjects decided by hand and why |
| `mass_evidence_{sacr,psis}.csv` | the evidence per subject, columns below |
| `body_mass_table.py` | makes the evidence of one group, after a kinetics run with the recorded masses |
| `run.sh` | the whole run |
| `fill_frames.py` | fills the one frame without moments (SUBJ85_4, frame 312, unusable forces) from the frames beside it |
| `package.py`, `trials.py`, `failed_trials.py`, `summary.py`, `verify.py` | its last steps |
| `make_package.py`, `zip_package.py`, `share/` | the package to share, and its README and example |
| `compare.py` | compares two runs, or a run with the package |
| `plot_moments.py` | plots of the hip, knee and ankle moments against Plug-in-Gait's (needs matplotlib) |
| `review_failed.py` | plays the failed trials around their problem |

Columns of the evidence (kg; no header): subject, recorded, static trial's plates summed, those of them over 10 kg, the
largest plate, walking (median of the 3 highest single-leg stances), the range of those 3, number of stances.

Body mass: the static trial's plates where they read within 5 % of the recorded mass (165 subjects); the recorded mass where
there are no static plate data (9); 14 decided one by one (`MANUAL` in `set_masses.py`). Least certain: TVC17 (from walking
only) and TVC23 (recorded, unchecked).

To make the evidence again: `run.sh`'s settings with `datasets/vancriekinge2023_anthropometrics.csv` as
`OUT/anthropometrics.csv`, then for each group
`M2M_DATASET=... M2M_ROOT=OUT/<group> python body_mass_table.py > mass_evidence_<group>.csv`.

Limits: the muscles' strength is the generic model's. Helper bodies keep the stock model's placeholder inertias (1 kg m^2 at
the shoulders), which the moments leave out: arm dynamics simulated from `model.xml` differ from the moments. `model.xml` has
absolute mesh paths to this repository's `mocap2myo/assets/`.
