# Subject-specific MyoFullBody models and walking data (138 able-bodied adults, 50 stroke survivors)

MuJoCo musculoskeletal models scaled to 188 people, with 600 overground walking trials solved on them: joint angles,
joint moments, ground forces and estimated muscle forces. Made from the motion capture of Van Criekinge et al. 2023.

**The model's licence allows non-commercial use only** (its arm and hand parts); see Licences.

## Start

    pip install mujoco numpy
    python load_example.py                          # SUBJ01, first trial
    python load_example.py SUBJ01 SUBJ01_1 --view   # play it

MuJoCo 3.3.3 or newer (3.2.0 cannot read the files). Keep the folders together: each model finds its bone meshes in
`meshes_root/` by a relative path.

## Contents

| | |
|---|---|
| `myofullbody/<subject>/model.xml` | the subject's model: segment lengths, body mass, markers as sites `mk_<label>` |
| `myofullbody/<subject>/scale.json` | the scale factors of each segment (lateral, anterior, superior) and the lengths behind them |
| `myofullbody/<subject>/markers.csv` | marker positions, m, in the frame of the body they are on |
| `myofullbody/<subject>/<trial>.npz` | one walking trial |
| `meshes_root/` | bone meshes used by every model |
| `subjects.csv` | the subjects |
| `trials.csv` | the quality of every trial: **read this before choosing trials** |
| `load_example.py` | loads a model and a trial |
| `checksums.txt` | SHA-256 of every file: `sha256sum -c checksums.txt` |
| `licenses/` | licences and notices |

Subjects `SUBJ01`-`SUBJ138` are able-bodied, `TVC..` are stroke survivors, numbered as in the original dataset.

## Trial files

T frames at 100 Hz. Lengths in m, forces in N, moments in N m, angles in rad. World frame: z up.

| Key | Shape | |
|---|---|---|
| `time`, `rate` | T; one number | s; Hz |
| `qpos` | T x 129 | joint positions, in the order of `model.xml`; the first 7 are the pelvis (x, y, z, quaternion w, x, y, z) |
| `joint_names` | 123 | names in model order; the first, `root`, takes 7 values of `qpos`, every other joint one |
| `unsolved` | T | frames that were not solved from markers (17 trials, 146 frames in all): do not use |
| `moments`, `moment_names` | T x 17 | net joint moments; the name gives the positive direction (`knee_r_ext`: right knee extension) |
| `moment_uncertain`, `reserve_names` | T x 17 | true: the moment could not be determined. Columns in the order of `reserve_names`, the same as `moment_names` |
| `grf` | T x 2 x 3 | ground force on each foot, **left then right** |
| `cop` | T x 2 x 3 | centre of pressure of each foot; only meaningful while that foot carries load |
| `on_plate` | T x 2 | true: a force plate measured this foot alone. Elsewhere its force is at least partly estimated |
| `activation`, `muscle_force`, `muscle_names` | T x 316 | muscle activation (0-1) and force from static optimisation |
| `moment_reserve` | T x 17 | the part of the moment the muscles could not supply |
| `marker_error`, `marker_names` | T x n | distance between measured and model marker; NaN: marker missing or rejected |
| `body_kg` | one number | body mass used |

## Choosing trials and frames

`trials.csv`, one row per trial:

| Column | |
|---|---|
| `quality` | PASS (489), WARN (79) or FAIL (32): automatic checks of the **motion** only |
| `problem_area` | where the flagged problems are: `legs`, `arms`, `trunk`, `fit` (markers fit the model badly overall), `calibration` (few standing frames, or none, to calibrate on). Several may apply. Empty for PASS |
| `force_problem` | `yes` (5 trials): physically impossible ground forces or leg moments. Do not use this trial's forces, moments or muscles. One frame (312) of SUBJ85_4, where the moments had no solution, is filled from its neighbours. The motion is graded separately: SUBJ91_3 is a PASS |
| `fail`, `warn` | the checks that failed or warned (below) |
| `marker_residual_mm` | median distance between measured and model markers |

Checks: `flips`, frames with a joint faster than 15 rad/s (warn over 0.3 %, fail over 1 %); `limb_lost_s`, longest time a
limb was lost (0.1 s, 0.5 s); `gap_max`, share of frames the worst marker is missing; `resid_*`, `frame_*`, marker
distances; `stand_*`, joint angles in quiet standing; `calib_stand`, standing frames in the calibration.

Suggested use:

- **Leg joint angles:** all trials without `legs` or `fit` in `problem_area`. This keeps 30 FAIL trials whose problems are in
  the arms or trunk (mostly a few frames where an arm joint jumps; the walking trials have no upper-arm or forearm
  markers, so little fixes the arm's rotation).
- **Leg moments, ground forces, leg muscles:** also leave out `force_problem` trials, and use only frames where that foot's
  `on_plate` is true **and** `moment_uncertain` is false (over a quarter of the frames). `moment_uncertain` alone is not enough: while both feet
  share the load the split between them is estimated, and hip moments can spike there. See `joint_moment` in
  `load_example.py`.
- **Simulation or training on whole motions:** PASS trials.
- **SUBJ66:** the dataset's standing trial for this subject is another, shorter person's (probably SUBJ67's), so it is not used. The markers
  fit well, but with no standing pose to calibrate on, the leg angles have a constant offset: against the dataset's Plug-in-Gait angles,
  ankle +7 to 10 deg, knee +7 to 12, hip -2 to -5. Use the shape of the curves rather than their level.

## Subjects

`subjects.csv`: `Height` (cm), `Weight` (kg, **the mass used**), `Sex`, `Age`, `Group`, `Lesion`, `Note`, `RecordedWeight` (the
dataset's) and `MassSource`. The mass is the static trial's force-plate reading for most subjects, typically about 2.5 %
below the recorded one. It differs clearly for a few, among them SUBJ46 (86.1 against 58.9 kg), TVC14, TVC35 and TVC17;
`MassSource` gives the reason. SUBJ66 has the recorded mass, as the standing trial is not theirs. TVC17 (from walking only) and TVC23 (recorded, unchecked) are the least certain. SUBJ46's
recorded height may be wrong as well.

## Method

- Lengths: scale factors per segment from Plug-in-Gait joint centres; segments that could not be measured use height.
  For 10 subjects (SUBJ11, 37, 45, 58, 66, 69, 77, 99, 100, 120) that includes the pelvis, trunk, feet and hands.
- Mass: body mass divided over the segments after de Leva 1996, by sex.
- Motion: inverse kinematics on the markers. Moments: inverse dynamics with the force plates. Muscles: static optimisation.
- Code: https://github.com/NJITBioDynamics/mocap-to-myofullbody, branch `vancriekinge2023`,
  `examples/vancriekinge2023/combined/run.sh`, which sets everything (steps: `REPRODUCE.md` there). `M2M_IK_ANCHOR_W=0.5` is a weaker
  lock on the standing foot: the default (3) made the ankle jump at foot-off in 66 trials; with 0.5 the heel slides a few mm more in stance.
  `M2M_KIN_PLATE_FOOT=contact` gives a force plate to the standing foot also while the other foot swings past close by.
- Changed 2026-12-25: `moments`, `grf`, `cop`, `on_plate`, `moment_uncertain` and the muscle results. Earlier copies of this package lack that second
  setting: their leg moments step in midstance, and where a foot stood on two plates (2391 frames) part of its force is missing.
  Angles, models and grades are the same.

Against the dataset's own Plug-in-Gait results (median offset, able-bodied / stroke): hip flexion 5.7 / 7.5 deg, knee flexion
3.1 / 4.5, ankle 3.5 / 3.9; hip extension moment 16.3 / 14.7 N m, knee 5.2 / 9.4, ankle 6.3 / 5.4.
The hip moment is shifted towards extension through most of stance.

## Limits

- Muscle strength is the generic model's, not the subject's, also for the stroke survivors. Muscle results are estimates, not EMG.
- Four helper bodies at each shoulder keep the generic model's placeholder inertias (0.7-1 kg m^2), which were left out of the moments:
  arm dynamics simulated from `model.xml` differ from the saved moments.
- `qpos` belongs to that subject's `model.xml`. On another model, or the generic one, the feet do not meet the floor.

## Licences and citation

- Motion capture data: Van Criekinge T. et al. 2023, Scientific Data, doi:10.1038/s41597-023-02767-y (CC0,
  figshare doi:10.6084/m9.figshare.c.6503791). Please cite it.
- MyoFullBody (MuscleMimic Team), built on MyoSuite and MyoSim: Apache 2.0 with third-party terms. The arm and hand parts
  come from the MoBL-ARMS model, released for **non-commercial use only**. See `licenses/MODEL_LICENSE` and `MODEL_NOTICE`.
  The models here are modified: scaled to the subjects, their masses set, markers added, and the left knee's
  coupling coefficients corrected (`licenses/CODE_NOTICE`).
- mocap-to-myofullbody: Apache 2.0, `licenses/CODE_LICENSE`.
