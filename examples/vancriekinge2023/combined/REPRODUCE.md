# Reproducing the results, step by step

Everything in the shared package `Gait-138A-50S_models` (188 subject models, 600 walking trials with joint angles, moments and
muscle forces, and the tables) can be made again from the public C3D files with the commands below. No other files are needed.

**Needs:** Linux, git, [uv](https://docs.astral.sh/uv/), about 8 GB of free disk. No GPU. The run took 2 h 5 min with 14 workers on
a 32-thread machine with 62 GB of memory.

## 1. Code

    git clone -b vancriekinge2023 https://github.com/NJITBioDynamics/mocap-to-myofullbody
    cd mocap-to-myofullbody
    uv venv --python 3.10 .venv
    uv pip install -r scale_factors/requirements.txt
    uv pip install --no-deps -e .

Use the branch `vancriekinge2023`; `main` has no scripts or tables for this dataset. `requirements.txt` has the exact versions
the results were made with: another MuJoCo, NumPy or SciPy can change the numbers. All commands below start in this folder.

## 2. Data

From figshare (doi:10.6084/m9.figshare.c.6503791, CC0), the two archives of C3D files, 0.8 GB:

    mkdir ../raw
    curl -L -o ../138_HealthyPiG.zip https://api.figshare.com/v2/file/download/42450060
    curl -L -o ../50_StrokePiG.zip   https://api.figshare.com/v2/file/download/42450069
    md5sum ../*PiG.zip      # 85235c73455d4df8434810d61517efbb  138_HealthyPiG.zip
                            # 71925450f3c058b145791de7951c8dc9  50_StrokePiG.zip
    unzip -q ../138_HealthyPiG.zip -d ../raw
    unzip -q ../50_StrokePiG.zip -d ../raw

`../raw` now holds `138_HealthyPiG_10.05/` and `50_StrokePiG/`. Leave the files as they are: the known errors in the dataset (copied
or wrong standing trials, wrong heights and masses) are dealt with in the code.

## 3. Run

    examples/vancriekinge2023/combined/run.sh ../raw ../results 12      # 12 = parallel workers

`../results` must not exist yet: after an interrupted run, give another folder or delete the unfinished one. `run.sh` sets every
setting itself and ignores `M2M_*` variables in your shell. It ends with the quality table and the checks, also saved as `summary.txt` and
`verify.txt`. Expected: **489 PASS, 79 WARN, 32 FAIL** (able-bodied 349 / 71 / 30, stroke 140 / 8 / 2). A FAIL is a trial with a known
problem, not an error of the run; `failed_trials.csv` says which joint and when.

## 4. The shared package

    P=.venv/bin/python; X=examples/vancriekinge2023/combined
    $P $X/make_package.py ../results ../Gait-138A-50S_models
    $P $X/zip_package.py ../Gait-138A-50S_models             # checksums.txt and the .zip

## 5. Compare with the original

With the original package unpacked in, for example, `../original/Gait-138A-50S_models`:

    $P $X/compare.py ../results ../original/Gait-138A-50S_models

It compares the models, every array of every trial, and the grades, and ends with `SAME RESULTS` or `DIFFERENT`.
On 2026-12-25 these steps, from a new clone and the unpacked archives, gave all 600 trials bit for bit, the same 188 models and the same grades
(on the machine that made the original). The checksums of the files need not match: the same model can be written with small
differences in the text.
After that, only the use of the force plates changed (`M2M_KIN_PLATE_FOOT`, moments and muscles of all trials); the whole recipe was then repeated for 4 subjects
(SUBJ01, 66, 85, TVC58), again bit for bit. Compare with a package whose README mentions that setting.
On another processor the last digits may differ; the script lists the largest difference of each quantity, and its limits
are in `LIMIT` at its top. A few trials close to a limit may then change grade.

## 6. Look at the results

    $P ../Gait-138A-50S_models/load_example.py SUBJ01 SUBJ01_1 --view    # play one trial
    $P $X/review_failed.py ../results                                    # list the failed trials
    $P $X/review_failed.py ../results SUBJ108_2                          # play one around its problem

    uv pip install matplotlib                                            # only for the plots
    $P $X/plot_moments.py ../results                                     # moments against Plug-in-Gait's: ../results/plots/
    $P $X/plot_moments.py ../results SUBJ01_1                            # the same for one trial, over time

What the files contain, which trials to use for what, and the limits: the package's `README.md` (`share/README.md` here).

## Inputs that are stored rather than computed by `run.sh`

| Input | Made by | Make it again |
|---|---|---|
| Segment scale factors, `scale_factors/reference/` | an earlier version of the code, frozen in `scale_factors/code/` | `scale_factors/compute.sh ../raw ../scale_check 8`: computes them from the C3D files and compares; all 188 identical, 8 min |
| Body masses, `body_mass.csv` | `set_masses.py`, from `mass_evidence_*.csv` and 14 decisions by hand, with reasons, in the script | `$P $X/set_masses.py` |
| Evidence on body mass, `mass_evidence_*.csv` | `body_mass_table.py`, after a first run with the recorded masses | see [README.md](README.md). That first run had the default stance-foot lock and SUBJ66's wrong standing trial, so a new one may differ slightly in the walking columns; only TVC17's mass comes from those |
| Subjects' table, `datasets/vancriekinge2023_anthropometrics.csv` | from the authors' MAT file and Supplementary Table 2, corrected by hand | sources in the header of `datasets/vancriekinge2023_sacr.toml` |

## Settings that matter

All are in `run.sh`. Leaving one out gives plausible but different results.

| Setting | |
|---|---|
| `M2M_SCALE=segments` | each segment's own scale factors, not one from body height |
| `M2M_BODY_MASS=table`, `M2M_MODEL_MASS=subject` | the masses of `body_mass.csv`, in the models and the moments |
| `M2M_IK_ANCHOR_W=0.5` | a weaker stance-foot lock. At the default, 3, the ankle jumps at foot-off in 66 trials |
| `M2M_KIN_PLATE_FOOT=contact` | a force plate belongs to the standing foot also while the other swings past. At the default, `clear`, the leg moments step in midstance, and a foot on two plates can lose the force of one |
| `M2M_POST=1` | the stage after the inverse kinematics: continuous shoulder angles, floor repair |

Two exceptions are built in: SUBJ66's standing trial is another person's and is not used (`static_regex` in the profile), and frame
312 of SUBJ85_4, whose moments have no solution, is filled from the frames beside it (`fill_frames.py`).

## Not covered here

The electromyography comparison and the earlier results with height-scaled models (`../run_all.sh`, `../README.md`).
