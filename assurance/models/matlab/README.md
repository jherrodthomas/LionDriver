# MATLAB and Simulink models

| Field | Value |
|---|---|
| What | MATLAB models of two LionDriver safety rules, with tests, and drawings of three state-machine records |
| Status | Draft, AI-assisted (Claude), not reviewed |
| Tool | MATLAB and Simulink R2026b. Not yet in the [modelling plan](../README.md) and not yet classified in [WP-P-07](../../07-supporting/WP-P-07-tool-classification-qualification.md) |
| Written from | LionDriver `cab6057ef`, opendbc `f23b4fa1` |

**These tests check MATLAB models of the rules, not the C code that runs in the car.** A passing run is not verification evidence and verifies no requirement.

## What is here

| Folder | Content |
|---|---|
| [`src`](src), [`tests`](tests) | SWSR-102: the steering torque limit across the possible speed range, and its 32 tests |
| [`authority`](authority) | A runnable Simulink model of [`sm-toy-auth.yaml`](../../05-software/state-machines/sm-toy-auth.yaml) and its 39 tests |
| [`results`](results) | The SWSR-102 plot and drawings of the SM-TOY-AUTH, SM-SELFDRIVED and SM-SAFETY-MODE records |

## Limits

- **The torque tables are made up.** The real table, CD-22, does not exist yet, so the test `realTableCD22` is skipped.
- The SWSR-102 plot compares the rule with a hand copy of the C formula in opendbc `lateral.h`, and assumes the true speed is within 1 m/s of the measured one. Toyota leaves that C mechanism switched off.
- SM-SELFDRIVED and SM-SAFETY-MODE are drawings only. Nothing here tests them.
- `ToyotaAuthority.m` lists what the Simulink model simplifies or leaves out.

## Run

In MATLAB, from this folder:

```matlab
run_all                                              % SWSR-102 tests, plot and drawings
addpath authority; runtests("authority/tests")       % tests of the Simulink model
```

`authority/randomRun.m` writes a random run to a CSV file. `compare_with_python.py` and `compare_with_c.c` replay that file through LionDriver's Python reference model and its C safety code.
