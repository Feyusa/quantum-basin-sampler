# Reproducible experiment and validation log

## VAL-001: initial source-snapshot audit (2026-12-29)
Commit: 357a896cc5b9215cf0e8cbee64827ec72c95b625. Environment: retrieved source, available Python/NumPy/SciPy; Pulser unavailable. Fifteen selected classical, geometry and hierarchy tests passed. No quantum evolution or HPC jobs performed. See repository audit.

Analytic three-spin case: delta=4, V_ij=10 (off-diagonal) in angular units. E for states of 0/1/2/3 excitations is 0/-4/2/18. Code matched all 8 states. Local minima 001,010,100; deterministic steepest tie order yields basin sizes 4,2,2 respectively. P(q=1)=3/8 and P(q=-1/3)=5/8; N_eff=8/3. All minima connect at saddle E/hbar=0, activation 4 rad/us = 4/(2*pi) MHz. Two binary merges at equal height are not a meaningful ordering. This is a validation case, not evidence of quantum effects.

VAL-002: archived nine-atom quickstart g00_p000_r00. Input and basin total 300 shots; exact landscape 512 configurations; all seven independently computed overlap masses agree within 2.8e-17; collision=0.1715111111 and effective basins=5.830526043. Recomputed from stored counts, not a rerun.

## New record template
- ID, date, roadmap stage, question/hypothesis or check:
- Code SHA, model, definitions, units, versions and environment:
- Geometry, disorder/seed, N, initial state, pulse, solver, precision and tolerances:
- Sampling, matched baseline, hold-out and uncertainty protocols:
- Configuration file, exact command, output paths and checksums:
- TRUBA job ID/resources/wall time if applicable:
- Predeclared success criteria, convergence/independent checks:
- Results, failed attempts, limitations, interpretation:
- Next decision, links to plots/data and reproducibility instructions:

Keep large generated output outside Git by default; archive manifests and selected reproducible results according to repository policy.
