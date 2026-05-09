# SRFM Quantum Phase16  
## Hardware-Constrained Diagnostic Validation of Metastable Structural Indicators

SRFM Quantum Phase16 is the first hardware-constrained validation phase of the SRFM (Self-Regulating Field Model) quantum diagnostic framework.

This phase investigates whether metastable structural diagnostics identified in earlier SRFM Quantum phases remain partially preserved under real IBM Quantum hardware execution.

The study focuses on:

- Structural Survival Score (SSS)
- Erosion Risk Index (ERI)
- Measurement-basis sensitivity
- Hardware drift
- Repeatability stability

rather than quantum advantage or computational performance claims.

---

# Core Objective

Phase15 established a metastable diagnostic landscape using ideal and noisy simulations.

Phase16 extends this work into real quantum hardware environments by testing whether:

- diagnostic correlations survive hardware execution,
- erosion-sensitive configurations exhibit stronger basis deformation,
- hardware drift remains structured rather than fully random,
- repeated hardware runs maintain statistical consistency.

---

# Main Findings

## 1. Diagnostic correlation persistence

Negative correlation between SSS and entropy remained partially preserved across:

- ideal simulation,
- noisy Aer simulation,
- IBM hardware execution.

Likewise, positive ERI–entropy correlation remained stable across execution layers.

---

## 2. Basis sensitivity and erosion structure

A strong correlation was observed between:

- Phase15 erosion risk,
- hardware X–Z entropy basis gap.

Observed result:

\[
R = -0.963
\]

suggesting that metastable erosion geometry may amplify measurement-basis sensitivity under hardware noise.

---

## 3. Hardware drift characterization

Real IBM hardware execution showed measurable but bounded deviation from noisy Aer baselines.

X-basis measurements exhibited consistently larger drift than Z-basis measurements.

---

## 4. Repeatability validation

Repeated IBM hardware executions demonstrated extremely strong entropy reproducibility:

- Correlation:
  
\[
R = 0.9993
\]

- Mean absolute error:

\[
MAE = 0.0168
\]

indicating that observed hardware behavior was not dominated by uncontrolled randomness.

---

# Repository Structure

```text
SRFM_QUANTUM_PHASE16/
│
├── circuits/
│
├── paper/
│   ├── figures/
│   ├── phase16_summary.md
│   └── phase16_summary.pdf
│
├── results/
│
├── scripts/
│
├── README.md
├── requirements.txt
├── LICENSE
├── CITATION.cff
└── run_all.ps1
```

---

# Key Figures

| Figure | Description |
|---|---|
| Figure 1 | SSS vs entropy across execution layers |
| Figure 2 | ERI vs entropy across execution layers |
| Figure 3 | Diagnostic correlation preservation summary |
| Figure 4 | Hardware drift relative to noisy Aer baseline |
| Figure 5 | IBM hardware repeatability validation |
| Figure 6 | ERI vs hardware entropy basis gap |

---

# Reproducibility

All experiments were executed with reproducible workflows.

Typical execution settings:

- shots = 4096
- seed = 42

Noisy Aer simulations used depolarizing and readout noise models aligned with previous SRFM Quantum phases.

IBM hardware execution used:

- Qiskit Runtime
- SamplerV2
- IBM Quantum Platform backends

---

# Scientific Positioning

This work does NOT claim:

- quantum error correction,
- fault tolerance,
- quantum computational advantage,
- universal hardware laws.

Instead, Phase16 should be interpreted as:

> an exploratory hardware validation layer for metastable structural diagnostics.

The primary contribution is demonstrating that SRFM-derived diagnostic structure exhibits partial persistence under realistic hardware execution conditions.

---

# Relationship to Earlier Phases

| Phase | Main Focus |
|---|---|
| Phase1–7 | Topology and instability discovery |
| Phase8–15 | Metastable diagnostic formalization |
| Phase16 | Hardware-constrained validation |

Phase16 represents the first direct contact between SRFM metastable diagnostics and real quantum hardware environments.

---

# Future Directions

Potential future extensions include:

- multi-backend validation,
- larger qubit systems,
- temporal hardware stability analysis,
- predictive diagnostic modeling,
- formal SRFM diagnostic functionals,
- spectral/geometric physical derivation of basis sensitivity.

---

# Citation

If you use or reference this work, please cite:

Yoichi Tsujisawa,  
"SRFM Quantum Phase16: Hardware-Constrained Diagnostic Validation of Metastable Structural Indicators"  
Zenodo (2026)

See:

- `CITATION.cff`
- Zenodo DOI record

for full citation metadata.

---

# License

This repository is released under the MIT License.

---

# Author

Yoichi Tsujisawa  
Independent Researcher