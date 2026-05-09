from pathlib import Path
import json
import math
import pandas as pd
from qiskit import QuantumCircuit
from qiskit.qasm2 import dumps as qasm2_dumps

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"
QASM2_DIR = ROOT / "circuits" / "qasm2"
QASM3_DIR = ROOT / "circuits" / "qasm3"

QASM2_DIR.mkdir(parents=True, exist_ok=True)
QASM3_DIR.mkdir(parents=True, exist_ok=True)

cases_path = RESULTS / "phase16_step02_selected_hardware_cases.csv"
if not cases_path.exists():
    raise FileNotFoundError("Run 02_select_phase16_hardware_cases.py first.")

cases = pd.read_csv(cases_path)

N_QUBITS = 4

def safe_float(x, default=0.0):
    try:
        if pd.isna(x):
            return default
        return float(x)
    except Exception:
        return default

def build_proxy_circuit(row, basis="z"):
    """
    Hardware-constrained diagnostic proxy circuit.

    Design:
    - 4-qubit ring-like entangling structure
    - state_noise controls local rotation strength
    - coupling_noise controls entangling perturbation strength
    - Z/X basis selectable
    """

    state_noise = safe_float(row.get("state_noise", 0.0))
    coupling_noise = safe_float(row.get("coupling_noise", 0.0))
    sss = safe_float(row.get("structural_survival_score", 0.5), 0.5)
    eri = safe_float(row.get("erosion_risk_index", 0.5), 0.5)

    qc = QuantumCircuit(N_QUBITS, N_QUBITS)

    # Initial structural memory encoding
    # Higher SSS -> more coherent shallow structure
    base_angle = math.pi * (0.15 + 0.35 * sss)

    for q in range(N_QUBITS):
        qc.ry(base_angle, q)

    # Ring-like structural coupling
    ring_edges = [(0, 1), (1, 2), (2, 3), (3, 0)]

    for a, b in ring_edges:
        qc.cx(a, b)

    # Perturbation layer
    # Higher ERI/coupling_noise -> stronger local deformation
    perturb_angle = math.pi * (0.05 + 0.50 * coupling_noise + 0.20 * eri)

    for q in range(N_QUBITS):
        if q % 2 == 0:
            qc.rx(perturb_angle, q)
        else:
            qc.ry(perturb_angle, q)

    # Second constrained coupling pass
    # Avoid excessive depth but preserve structural interference
    for a, b in [(0, 1), (2, 3)]:
        qc.cx(a, b)

    # Weak recovery / survival readout layer
    recovery_angle = math.pi * (0.10 + 0.25 * sss - 0.10 * eri)

    for q in range(N_QUBITS):
        qc.ry(recovery_angle, q)

    # Measurement basis
    if basis.lower() == "x":
        for q in range(N_QUBITS):
            qc.h(q)

    qc.measure(range(N_QUBITS), range(N_QUBITS))
    return qc

metadata_rows = []

for _, row in cases.iterrows():
    case_id = row["phase16_case_id"]

    for basis in ["z", "x"]:
        circuit_id = f"{case_id}_{basis}basis"
        qc = build_proxy_circuit(row, basis=basis)

        qasm2_path = QASM2_DIR / f"{circuit_id}.qasm"
        qasm3_path = QASM3_DIR / f"{circuit_id}.qasm"

        qasm2_path.write_text(qasm2_dumps(qc), encoding="utf-8")

        # QASM3 export fallback
        try:
            from qiskit import qasm3
            qasm3_path.write_text(qasm3.dumps(qc), encoding="utf-8")
            qasm3_status = "exported"
        except Exception as e:
            qasm3_path.write_text(
                f"// QASM3 export failed\n// {repr(e)}\n",
                encoding="utf-8"
            )
            qasm3_status = "failed"

        metadata_rows.append({
            "phase16_case_id": case_id,
            "circuit_id": circuit_id,
            "basis": basis,
            "n_qubits": N_QUBITS,
            "state_noise": row.get("state_noise"),
            "coupling_noise": row.get("coupling_noise"),
            "structural_survival_score": row.get("structural_survival_score"),
            "erosion_risk_index": row.get("erosion_risk_index"),
            "basin_competition_index": row.get("basin_competition_index"),
            "phase16_case_role": row.get("phase16_case_role"),
            "depth_untranspiled": qc.depth(),
            "num_2q_gates_untranspiled": qc.count_ops().get("cx", 0),
            "num_1q_gates_untranspiled": sum(
                v for k, v in qc.count_ops().items()
                if k in ["rx", "ry", "rz", "h"]
            ),
            "qasm2_path": str(qasm2_path),
            "qasm3_path": str(qasm3_path),
            "qasm3_status": qasm3_status,
        })

metadata = pd.DataFrame(metadata_rows)

out_meta = RESULTS / "phase16_step03_validation_circuit_metadata.csv"
metadata.to_csv(out_meta, index=False)

summary = pd.DataFrame([{
    "selected_cases": cases["phase16_case_id"].nunique(),
    "circuits_generated": len(metadata),
    "basis_count": metadata["basis"].nunique(),
    "n_qubits": N_QUBITS,
    "mean_depth_untranspiled": metadata["depth_untranspiled"].mean(),
    "max_depth_untranspiled": metadata["depth_untranspiled"].max(),
    "mean_2q_gates_untranspiled": metadata["num_2q_gates_untranspiled"].mean(),
    "max_2q_gates_untranspiled": metadata["num_2q_gates_untranspiled"].max(),
}])

out_summary = RESULTS / "phase16_step03_validation_circuit_summary.csv"
summary.to_csv(out_summary, index=False)

print("Phase16 Step03 complete.")
print(f"Generated circuits: {len(metadata)}")
print(f"Saved metadata: {out_meta}")
print(f"Saved summary: {out_summary}")