# Research handover · 2026-12-29 · Stage 1 opened

## Provenance and decisions

- Live GitHub main via connector, local main and initial HEAD all matched 357a896cc5b9215cf0e8cbee64827ec72c95b625. Shell Git remote DNS failed. The local research branch research/stage-0-audit records the audit only. The working tree already contained 14 modified and 178 untracked files, including signed science code, tests, documentation and TRUBA assets. No upstream publication. The commit alone cannot reconstruct this working tree. source.sha256 fingerprints Python sources, tests, the signed configuration, package metadata and audit script. Preserve the source snapshot before moving machines.
- Adopt the user's physics-first, simulation-first direction. Preserve the RUBY path. Use the local signed implementation as the provisional teaching reference. The supplied project instructions and draft roadmap were read. The workflow ZIP could not be retrieved. Reconcile it when accessible.
- Proposed change from v0.1: require symmetry and tie checks before interpreting basin statistics. Retain the existing labeling as a reference. No production algorithm or input changed. A fractional rule is a diagnostic pending scientific review.
- Session start instructions are in repository AGENTS.md. Each session should log date, live and local revisions, source changes, stage, decision and reason, evidence, unknowns and next exercise. Each run should add configuration, seeds, versions, solver tolerances, command, output, failures and interpretation.

## E00 · Local regression

From the repository root, OPENBLAS_NUM_THREADS=1 PYTHONPATH=src ../.venv/bin/python -m unittest discover -s tests ran 47 tests, 46 passed and optional Qadence skipped. Using ../.venv-core instead gave 6 errors in the full discovery run with Pulser unavailable and 2 skips. This environment can run the signed audit. tests/test_signed_pipeline.py covers graph guards, energy and flip identities, plateau examples, static dense propagation, limiting dynamics and resume. Legacy tests cover landscape, metrics, geometry, hierarchy, screening and hardware. Passing these tests did not validate symmetry of labels.

## E01 · Exact six-spin diagnostic

Python 3.11.16, NumPy 2.4.6, SciPy 1.17.1. Run from the repository root in the original working tree.

```bash
sha256sum -c docs/research/source.sha256
PYTHONPATH=src ../.venv-core/bin/python docs/research/check_partition.py
```

Compare with check_partition.txt. Columns are seed, ground energy, downhill endpoint count, sorted volumes and count of inversion-inconsistent assignments. Direct bond sums agreed for all 1,024 configuration-instance pairs. All 16 seeds had only two terminal components, inversion partners at ground energy. Thus low-energy basin mass equals one for every possible sampler here. Coverage can differ at small budgets, but both coverage and mass were one in all 80 archived rows of results/signed_stage_b_verified/summary.csv.

Only seed 0 was evolved here. No shot noise was added. See AUDIT.md for the 80-step result. Raw and grouped 80-to-160 step TV were 1.37634×10⁻⁴ and 3.81992×10⁻⁵. Equal splitting over tied steepest edges respected inversion for all 16 partitions. This does not select a universally correct descent rule.

## Compute status and next step

hpc/truba/PERFORMANCE.md records earlier CPU validation, benchmarks and scaling on 30 November with 6, 9 and 12 spins. TECHNICAL_REPORT.md identifies exact basin analysis as the 12-spin bottleneck. Inspect suite.py, ensemble.py, job.slurm and packed-worker.py with their matching manifests before reuse. Historical timings are not a current allocation check. signed-plan, signed-run and signed-aggregate separate task planning, execution and aggregation. Across distinct tasks completion records support restart, with no mid-evolution checkpoint. No new cluster job or hardware run.

Review ROADMAP.md and choose the triangle for Stage 1 or revise. Ask for a prediction before giving the table. Keep open the choice of hard versus fractional labels and the first graph with inequivalent metastable components. Confirm the next scientific source snapshot before an ensemble study.

## E02 · Implementation review and Stage 1 launch, 2026-12-29

The roadmap, first-principles teaching and versioning were approved. Local main and remote main matched 357a896. Local audit 40ed889 was based on that commit. The separate remote workflow 50cfb68 documents the earlier geometric model. Retain it for historical reference. The active signed-spin definitions are in AUDIT.md. The original Stage 0 test hashes are preserved in audit-original.sha256.

The implementation snapshot includes signed simulations, legacy emulators, the embedding tools and portable TRUBA scripts. Machine-specific reports, raw outputs and deployment archives remain local. No changes to simulator physics during review. Six Pulser-dependent tests now skip explicitly without the optional dependency. Clean staged export tested with PYTHONPATH=src and one numerical thread. Core 39 passed, 8 optional skips. Expanded environment 46 passed, Qadence skipped. The six-spin diagnostic reproduced the saved text exactly. Shell syntax checked, no cluster submission.

Next exercise: predict satisfiable bonds and energy for the positive triangle. Ask whether ground-state multiplicity determines the number of connected minima. Compare a single bond reversal after the prediction. Learning gate remains open. Record potential contributions alongside prior work, controls and disconfirming outcomes.
