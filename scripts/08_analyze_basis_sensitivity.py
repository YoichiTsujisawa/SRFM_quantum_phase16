from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"

hw_path = RESULTS / "phase16_step06_hardware_proxy_features.csv"
meta_path = RESULTS / "phase16_step03_validation_circuit_metadata.csv"

if not hw_path.exists():
    raise FileNotFoundError("Missing phase16_step06_hardware_proxy_features.csv")

if not meta_path.exists():
    raise FileNotFoundError("Missing phase16_step03_validation_circuit_metadata.csv")

hw = pd.read_csv(hw_path)
meta = pd.read_csv(meta_path)

meta_cols = [
    "circuit_id",
    "state_noise",
    "coupling_noise",
    "structural_survival_score",
    "erosion_risk_index",
    "basin_competition_index",
    "phase16_case_role",
]

meta = meta[meta_cols].drop_duplicates()

hw = hw.merge(meta, on="circuit_id", how="left")

z_df = hw[hw["basis"] == "z"].copy()
x_df = hw[hw["basis"] == "x"].copy()

feature_cols = [
    "distribution_entropy",
    "parity_balance",
    "max_probability",
    "mean_hamming_weight",
]

z_df = z_df.rename(columns={
    c: f"{c}_z" for c in feature_cols
})

x_df = x_df.rename(columns={
    c: f"{c}_x" for c in feature_cols
})

merge_keys = [
    "phase16_case_id",
]

merged = z_df.merge(
    x_df,
    on=merge_keys,
    how="inner",
    suffixes=("_zmeta", "_xmeta")
)

# Preserve metadata
for col in [
    "state_noise",
    "coupling_noise",
    "structural_survival_score",
    "erosion_risk_index",
    "basin_competition_index",
    "phase16_case_role",
]:
    c1 = f"{col}_zmeta"
    c2 = f"{col}_xmeta"

    if c1 in merged.columns:
        merged[col] = merged[c1]
    elif c2 in merged.columns:
        merged[col] = merged[c2]

# Basis gaps
for f in feature_cols:
    merged[f"{f}_basis_gap"] = (
        merged[f"{f}_x"] -
        merged[f"{f}_z"]
    )

    merged[f"{f}_basis_abs_gap"] = (
        merged[f"{f}_basis_gap"].abs()
    )

# Composite basis sensitivity norm
basis_components = [
    "distribution_entropy",
    "parity_balance",
    "max_probability",
    "mean_hamming_weight",
]

merged["basis_sensitivity_norm"] = np.sqrt(
    sum(
        merged[f"{f}_basis_gap"] ** 2
        for f in basis_components
    )
)

# Correlations
corr_rows = []

for feature in basis_components:
    gap_col = f"{feature}_basis_gap"

    corr_rows.append({
        "feature": feature,
        "corr_sss_basis_gap":
            merged["structural_survival_score"].corr(
                merged[gap_col]
            ),

        "corr_eri_basis_gap":
            merged["erosion_risk_index"].corr(
                merged[gap_col]
            ),

        "corr_bci_basis_gap":
            merged["basin_competition_index"].corr(
                merged[gap_col]
            ),
    })

corr_df = pd.DataFrame(corr_rows)

# Role-level analysis
role_df = merged.groupby(
    "phase16_case_role"
).agg(
    mean_basis_sensitivity_norm=(
        "basis_sensitivity_norm", "mean"
    ),

    max_basis_sensitivity_norm=(
        "basis_sensitivity_norm", "max"
    ),

    mean_entropy_basis_gap=(
        "distribution_entropy_basis_gap", "mean"
    ),

    mean_parity_basis_gap=(
        "parity_balance_basis_gap", "mean"
    ),

    mean_maxprob_basis_gap=(
        "max_probability_basis_gap", "mean"
    ),
).reset_index()

# Summary
summary = pd.DataFrame([{
    "mean_basis_sensitivity_norm":
        merged["basis_sensitivity_norm"].mean(),

    "max_basis_sensitivity_norm":
        merged["basis_sensitivity_norm"].max(),

    "mean_entropy_basis_abs_gap":
        merged["distribution_entropy_basis_abs_gap"].mean(),

    "mean_parity_basis_abs_gap":
        merged["parity_balance_basis_abs_gap"].mean(),

    "mean_maxprob_basis_abs_gap":
        merged["max_probability_basis_abs_gap"].mean(),

    "corr_sss_entropy_basis_gap":
        corr_df[
            corr_df["feature"] == "distribution_entropy"
        ]["corr_sss_basis_gap"].iloc[0],

    "corr_eri_entropy_basis_gap":
        corr_df[
            corr_df["feature"] == "distribution_entropy"
        ]["corr_eri_basis_gap"].iloc[0],
}])

# Save
out_detail = RESULTS / "phase16_step08_basis_sensitivity_detail.csv"
out_corr = RESULTS / "phase16_step08_basis_sensitivity_correlations.csv"
out_role = RESULTS / "phase16_step08_basis_sensitivity_by_role.csv"
out_summary = RESULTS / "phase16_step08_basis_sensitivity_summary.csv"

merged.to_csv(out_detail, index=False)
corr_df.to_csv(out_corr, index=False)
role_df.to_csv(out_role, index=False)
summary.to_csv(out_summary, index=False)

print("Phase16 Step08 complete.")
print(f"Saved: {out_detail}")
print(f"Saved: {out_corr}")
print(f"Saved: {out_role}")
print(f"Saved: {out_summary}")