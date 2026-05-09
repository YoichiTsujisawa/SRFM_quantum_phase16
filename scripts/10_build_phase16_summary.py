from pathlib import Path
import subprocess
import pandas as pd

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"
PAPER = ROOT / "paper"

PAPER.mkdir(parents=True, exist_ok=True)

# ============================================================
# Load CSVs
# ============================================================

corr = pd.read_csv(RESULTS / "phase16_step07_correlation_preservation.csv")
repeat_summary = pd.read_csv(RESULTS / "phase16_step07b_repeatability_summary.csv")
basis_summary = pd.read_csv(RESULTS / "phase16_step08_basis_sensitivity_summary.csv")
drift_summary = pd.read_csv(RESULTS / "phase16_step07_drift_summary.csv")

# ============================================================
# Extract metrics
# ============================================================

hardware_corr_sss = corr.loc[
    corr["system"] == "hardware",
    "corr_sss_entropy"
].iloc[0]

hardware_corr_eri = corr.loc[
    corr["system"] == "hardware",
    "corr_eri_entropy"
].iloc[0]

repeat_r = repeat_summary["entropy_run1_run2_corr"].iloc[0]
repeat_mae = repeat_summary["mean_entropy_abs_diff"].iloc[0]

basis_corr = basis_summary["corr_eri_entropy_basis_gap"].iloc[0]
mean_basis_norm = basis_summary["mean_basis_sensitivity_norm"].iloc[0]
max_basis_norm = basis_summary["max_basis_sensitivity_norm"].iloc[0]

mean_drift = drift_summary["mean_hw_drift_vs_noisy"].iloc[0]
max_drift = drift_summary["max_hw_drift_vs_noisy"].iloc[0]

# ============================================================
# Markdown
# ============================================================

md = f"""# SRFM Quantum Phase16:
# Hardware-Constrained Diagnostic Validation on IBM Quantum Systems

## Yoichi Tsujisawa

---

# Abstract

This study investigates whether SRFM-derived structural-survival diagnostics remain partially interpretable under realistic IBM Quantum hardware noise conditions.

Using representative diagnostic cases extracted from the Phase15 metastable survival landscape, small proxy validation circuits were evaluated across ideal simulation, noisy-Aer simulation, and IBM Quantum hardware execution layers.

The results show partial preservation of diagnostic ordering and correlation structure under hardware-constrained execution. In particular, the signs of both SSS–entropy and ERI–entropy relationships remain preserved across all execution environments despite measurable diagnostic drift.

Repeated IBM hardware execution additionally demonstrates strong repeatability of entropy observables (R = {repeat_r:.4f}, MAE = {repeat_mae:.4f}), indicating that the observed diagnostic behavior is not dominated by unconstrained stochastic fluctuation.

Measurement-basis-dependent deformation is also observed, with X-basis measurements exhibiting stronger drift than Z-basis measurements. Furthermore, erosion-oriented diagnostic structure strongly correlates with entropy basis-gap behavior under hardware execution.

---

# 1. Introduction

Phase15 introduced phenomenological diagnostic metrics describing metastable structural survival behavior within adaptive basin landscapes.

The primary Phase15 metrics included:

- Structural Survival Score (SSS)
- Erosion Risk Index (ERI)
- Basin Competition Index (BCI)

Phase15 established diagnostic relationships between survival-oriented and erosion-oriented basin structure under simulated perturbation environments. However, no physical quantum hardware validation was performed.

Phase16 investigates whether these diagnostic structures remain partially interpretable under realistic IBM Quantum hardware noise conditions.

The goal of this work is not to demonstrate quantum advantage, quantum error correction, or universal topological protection. Instead, Phase16 evaluates exploratory hardware-constrained persistence of SRFM diagnostic structure.

---

# 2. Validation Design

Representative diagnostic cases were selected from the Phase15 metastable basin landscape, including:

- deep survival anchor cases
- stable partial retention cases
- metastable redistribution cases
- maximum erosion-risk cases

Small 4-qubit proxy validation circuits were constructed to remain compatible with IBM Quantum hardware constraints.

Three execution layers were evaluated:

1. ideal simulation
2. noisy-Aer simulation
3. IBM Quantum hardware execution

All runs used 4096 shots. IBM Runtime SamplerV2 execution was performed using the `ibm_fez` backend.

---

# 3. Correlation Preservation Across Execution Layers

The relationship between Phase15 Structural Survival Score and entropy remains directionally preserved across ideal, noisy, and hardware execution layers.

Hardware-layer diagnostic correlations:

- corr(SSS, entropy)_hardware = {hardware_corr_sss:.6f}
- corr(ERI, entropy)_hardware = {hardware_corr_eri:.6f}

The observed hardware-layer correlations exhibit reduced magnitude relative to ideal simulation while preserving overall directional structure.

---

## Figure 1

![Figure 1](figures/figure1_sss_vs_entropy_across_layers.png)

*Relationship between the Phase15 Structural Survival Score (SSS) and output distribution entropy across ideal simulation, noisy-Aer simulation, and IBM hardware execution layers. Negative SSS–entropy correlations remain directionally preserved across all execution layers, although correlation magnitude gradually decreases under hardware-constrained execution. This result suggests that Phase15 survival-oriented diagnostic structure remains partially interpretable under realistic quantum hardware noise conditions.*

---

## Figure 2

![Figure 2](figures/figure2_eri_vs_entropy_across_layers.png)

*Relationship between the Phase15 Erosion Risk Index (ERI) and output distribution entropy across ideal simulation, noisy-Aer simulation, and IBM hardware execution layers. Positive ERI–entropy correlations remain consistently observable across all execution layers, indicating that erosion-oriented diagnostic ordering persists under hardware-constrained execution despite moderate diagnostic drift.*

---

## Figure 3

![Figure 3](figures/figure3_correlation_preservation.png)

*Summary comparison of diagnostic entropy correlations across ideal simulation, noisy-Aer simulation, and IBM hardware execution layers. Both SSS–entropy and ERI–entropy relations preserve their correlation signs across all execution environments, demonstrating partial structural persistence of the Phase15 diagnostic landscape under hardware-constrained conditions.*

---

# 4. Hardware Drift and Repeatability

Hardware execution exhibits measurable diagnostic drift relative to noisy-Aer baselines.

Observed drift metrics:

- mean hardware drift norm vs noisy-Aer = {mean_drift:.6f}
- maximum hardware drift norm vs noisy-Aer = {max_drift:.6f}

X-basis measurements systematically exhibit larger drift magnitudes than Z-basis measurements, indicating stronger basis-sensitive deformation under physical hardware noise.

Repeated IBM hardware execution demonstrates strong entropy repeatability:

- entropy repeatability correlation = {repeat_r:.6f}
- entropy repeatability MAE = {repeat_mae:.6f}

---

## Figure 4

![Figure 4](figures/figure4_hardware_drift_vs_noisy.png)

*Case-level diagnostic drift between IBM hardware execution and noisy-Aer simulation baselines. X-basis measurements systematically exhibit larger hardware drift magnitudes than Z-basis measurements across the selected validation cases, indicating stronger measurement-basis sensitivity under physical hardware noise.*

---

## Figure 5

![Figure 5](figures/figure5_hardware_repeatability_entropy.png)

*Repeatability analysis of entropy diagnostics across repeated IBM hardware executions using identical proxy circuits, transpilation conditions, and shot counts. The observed entropy distributions exhibit extremely strong run-to-run consistency (R = {repeat_r:.4f}) with low mean absolute error (MAE = {repeat_mae:.4f}), indicating that the measured diagnostic behavior is not dominated by unconstrained stochastic fluctuation.*

---

# 5. Basis-Dependent Diagnostic Deformation

Measurement-basis-dependent entropy deformation is strongly correlated with erosion-oriented diagnostic structure.

Observed basis sensitivity metrics:

- mean basis sensitivity norm = {mean_basis_norm:.6f}
- maximum basis sensitivity norm = {max_basis_norm:.6f}
- corr(ERI, entropy basis gap) = {basis_corr:.6f}

This suggests that metastable erosion-oriented structure may influence observable basis-dependent hardware response characteristics.

---

## Figure 6

![Figure 6](figures/figure6_eri_vs_entropy_basis_gap.png)

*Relationship between the Phase15 Erosion Risk Index (ERI) and the measurement-basis-dependent entropy deformation observed under IBM hardware execution. High-erosion configurations exhibit systematically reduced or negative X–Z entropy gaps, whereas low-erosion anchor configurations retain positive basis-separated entropy structure. The strong negative correlation suggests that Phase15 erosion-oriented metastable geometry may influence observable measurement-basis response under realistic quantum hardware noise conditions.*

---

# 6. Limitations

This study represents an exploratory hardware-constrained validation of SRFM diagnostic persistence.

Several limitations remain:

- small representative case count
- limited qubit scale
- single-backend hardware execution
- limited temporal calibration sampling
- phenomenological rather than physically derived diagnostics

Accordingly, the present work should not be interpreted as proof of universal quantum protection, quantum error correction, or hardware-level quantum advantage.

---

# 7. Conclusion

Phase16 demonstrates that SRFM-derived diagnostic structure remains partially interpretable under IBM Quantum hardware-constrained execution.

Across ideal simulation, noisy-Aer simulation, and IBM hardware execution layers:

- diagnostic correlation signs remain preserved
- entropy observables remain repeatable
- basis-sensitive deformation emerges systematically
- erosion-oriented structure correlates with basis-gap behavior

These results support the interpretation that metastable SRFM diagnostic structure can remain partially transferable to realistic quantum hardware environments while exhibiting measurable hardware-dependent deformation.

Future work will investigate larger hardware validation sets, multi-basis extensions, backend comparison, and temporal drift dynamics under repeated calibration conditions.
"""

# ============================================================
# Save markdown
# ============================================================

md_path = PAPER / "phase16_summary.md"
md_path.write_text(md, encoding="utf-8")
print(f"Saved markdown: {md_path}")

# ============================================================
# Build PDF with Pandoc
# Important:
# cwd=PAPER makes relative image paths like figures/xxx.png resolve correctly.
# ============================================================

pdf_path = PAPER / "phase16_summary.pdf"

try:
    subprocess.run(
        [
            "pandoc",
            md_path.name,
            "-o",
            pdf_path.name,
            "--pdf-engine=xelatex",
        ],
        check=True,
        cwd=PAPER
    )
    print(f"Saved PDF: {pdf_path}")

except Exception as e:
    print("Pandoc PDF generation failed.")
    print("Markdown was still generated.")
    print(e)