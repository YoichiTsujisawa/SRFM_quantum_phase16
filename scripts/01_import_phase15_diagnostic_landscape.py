from pathlib import Path
import pandas as pd

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
IMPORT = ROOT / "data" / "phase15_import"
RESULTS = ROOT / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

required_files = {
    "regimes": "phase15_step05_diagnostic_regimes.csv",
    "eri": "phase15_step03_erosion_risk_index.csv",
    "redistribution": "phase15_step04_redistribution_profiles.csv",
    "sss": "phase15_step02_structural_survival_scores.csv",
}

dfs = {}

for key, filename in required_files.items():
    path = IMPORT / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing required Phase15 file: {path}")
    dfs[key] = pd.read_csv(path)

# Start from regime table as diagnostic backbone
landscape = dfs["regimes"].copy()

merge_keys = ["state_noise", "coupling_noise"]

for key in ["sss", "eri", "redistribution"]:
    df = dfs[key].copy()
    common_keys = [k for k in merge_keys if k in df.columns and k in landscape.columns]

    if len(common_keys) != 2:
        print(f"[WARN] Skipping merge for {key}: missing merge keys")
        continue

    add_cols = [c for c in df.columns if c not in landscape.columns or c in common_keys]
    landscape = landscape.merge(
        df[add_cols],
        on=common_keys,
        how="left",
        suffixes=("", f"_{key}")
    )

landscape["phase16_reference_role"] = "phase15_diagnostic_reference"

out_landscape = RESULTS / "phase16_step01_diagnostic_landscape_import.csv"
landscape.to_csv(out_landscape, index=False)

summary = pd.DataFrame([{
    "imported_cases": len(landscape),
    "state_noise_min": landscape["state_noise"].min(),
    "state_noise_max": landscape["state_noise"].max(),
    "coupling_noise_min": landscape["coupling_noise"].min(),
    "coupling_noise_max": landscape["coupling_noise"].max(),
    "has_structural_survival_score": "structural_survival_score" in landscape.columns,
    "has_erosion_risk_index": "erosion_risk_index" in landscape.columns,
    "has_diagnostic_regime": "diagnostic_regime" in landscape.columns,
}])

out_summary = RESULTS / "phase16_step01_import_summary.csv"
summary.to_csv(out_summary, index=False)

print("Phase16 Step01 complete.")
print(f"Saved: {out_landscape}")
print(f"Saved: {out_summary}")