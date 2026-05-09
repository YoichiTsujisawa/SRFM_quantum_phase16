from pathlib import Path
from datetime import datetime, timezone
import json
import pandas as pd

from qiskit import QuantumCircuit, transpile
from qiskit.qasm2 import dumps as qasm2_dumps
from qiskit_ibm_runtime import QiskitRuntimeService

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"
JOBS_DIR = ROOT / "hardware" / "jobs"
TRANSPILED_DIR = ROOT / "circuits" / "transpiled"

JOBS_DIR.mkdir(parents=True, exist_ok=True)
TRANSPILED_DIR.mkdir(parents=True, exist_ok=True)

SHOTS = 4096
OPTIMIZATION_LEVEL = 1
SEED_TRANSPIILER = 42

metadata_path = RESULTS / "phase16_step03_validation_circuit_metadata.csv"
if not metadata_path.exists():
    raise FileNotFoundError("Run 03_build_phase16_validation_circuits.py first.")

metadata = pd.read_csv(metadata_path)

print("Connecting to IBM Quantum Runtime...")
service = QiskitRuntimeService()

backends = service.backends(
    operational=True,
    simulator=False,
    min_num_qubits=4
)

if not backends:
    raise RuntimeError("No suitable IBM Quantum hardware backend available.")

backend_infos = []

for backend in backends:
    status = backend.status()
    config = backend.configuration()

    backend_infos.append({
        "backend_name": backend.name,
        "backend_version": getattr(backend, "version", None),
        "num_qubits": config.num_qubits,
        "basis_gates": ",".join(config.basis_gates),
        "coupling_map_size": len(config.coupling_map or []),
        "pending_jobs": status.pending_jobs,
        "operational": status.operational,
        "status_msg": status.status_msg,
    })

backend_df = pd.DataFrame(backend_infos)
backend_df = backend_df.sort_values(
    ["pending_jobs", "num_qubits"],
    ascending=[True, True]
)

out_backend = RESULTS / "phase16_step05_available_backends.csv"
backend_df.to_csv(out_backend, index=False)

selected_backend_name = backend_df.iloc[0]["backend_name"]
backend = service.backend(selected_backend_name)

print(f"Selected backend: {selected_backend_name}")

job_plan_rows = []
transpile_rows = []

for _, row in metadata.iterrows():
    circuit_id = row["circuit_id"]
    qasm2_path = Path(row["qasm2_path"])

    if not qasm2_path.exists():
        raise FileNotFoundError(f"Missing QASM2 file: {qasm2_path}")

    qc = QuantumCircuit.from_qasm_file(str(qasm2_path))

    tqc = transpile(
        qc,
        backend=backend,
        optimization_level=OPTIMIZATION_LEVEL,
        seed_transpiler=SEED_TRANSPIILER
    )

    transpiled_qasm_path = (
        TRANSPILED_DIR / f"{circuit_id}_{selected_backend_name}_transpiled.qasm"
    )

    transpiled_qasm_path.write_text(
        qasm2_dumps(tqc),
        encoding="utf-8"
    )

    ops = tqc.count_ops()
    depth = tqc.depth()

    # Gate-specific counts
    cx_count = ops.get("cx", 0)
    ecr_count = ops.get("ecr", 0)
    cz_count = ops.get("cz", 0)
    rzz_count = ops.get("rzz", 0)

    # Robust 2-qubit gate detection for IBM native gate differences
    twoq_gate_names = []
    twoq_count = 0

    for inst in tqc.data:
        op = inst.operation
        if getattr(op, "num_qubits", 0) == 2:
            twoq_count += 1
            twoq_gate_names.append(op.name)

    twoq_gate_set = ",".join(sorted(set(twoq_gate_names)))

    transpile_rows.append({
        "circuit_id": circuit_id,
        "phase16_case_id": row["phase16_case_id"],
        "basis": row["basis"],
        "backend_name": selected_backend_name,
        "optimization_level": OPTIMIZATION_LEVEL,
        "seed_transpiler": SEED_TRANSPIILER,
        "transpiled_depth": depth,
        "transpiled_num_cx": cx_count,
        "transpiled_num_ecr": ecr_count,
        "transpiled_num_cz": cz_count,
        "transpiled_num_rzz": rzz_count,
        "transpiled_num_2q_gates": twoq_count,
        "transpiled_2q_gate_types": twoq_gate_set,
        "transpiled_size": tqc.size(),
        "transpiled_width": tqc.width(),
        "transpiled_qasm_path": str(transpiled_qasm_path),
    })

    job_plan_rows.append({
        "circuit_id": circuit_id,
        "phase16_case_id": row["phase16_case_id"],
        "basis": row["basis"],
        "backend_name": selected_backend_name,
        "shots": SHOTS,
        "optimization_level": OPTIMIZATION_LEVEL,
        "seed_transpiler": SEED_TRANSPIILER,
        "qasm2_path": row["qasm2_path"],
        "transpiled_qasm_path": str(transpiled_qasm_path),
        "job_status": "planned_not_submitted",
        "job_id": "",
        "created_utc": datetime.now(timezone.utc).isoformat(),
    })

transpile_df = pd.DataFrame(transpile_rows)
job_plan_df = pd.DataFrame(job_plan_rows)

out_transpile = RESULTS / "phase16_step05_transpile_summary.csv"
out_job_plan = JOBS_DIR / "phase16_step05_ibm_job_plan.csv"

transpile_df.to_csv(out_transpile, index=False)
job_plan_df.to_csv(out_job_plan, index=False)

summary = pd.DataFrame([{
    "selected_backend": selected_backend_name,
    "planned_circuits": len(job_plan_df),
    "shots": SHOTS,
    "optimization_level": OPTIMIZATION_LEVEL,
    "mean_transpiled_depth": transpile_df["transpiled_depth"].mean(),
    "max_transpiled_depth": transpile_df["transpiled_depth"].max(),
    "mean_transpiled_2q_gates": transpile_df["transpiled_num_2q_gates"].mean(),
    "max_transpiled_2q_gates": transpile_df["transpiled_num_2q_gates"].max(),
    "twoq_gate_types_observed": ",".join(
        sorted(
            set(
                ",".join(
                    transpile_df["transpiled_2q_gate_types"]
                    .dropna()
                    .astype(str)
                    .tolist()
                ).split(",")
            ) - {""}
        )
    ),
}])

out_summary = RESULTS / "phase16_step05_job_plan_summary.csv"
summary.to_csv(out_summary, index=False)

manifest = {
    "phase": "SRFM Quantum Phase16",
    "step": "05_prepare_ibm_runtime_jobs",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "selected_backend": selected_backend_name,
    "shots": SHOTS,
    "optimization_level": OPTIMIZATION_LEVEL,
    "seed_transpiler": SEED_TRANSPIILER,
    "planned_circuits": len(job_plan_df),
    "mean_transpiled_depth": float(transpile_df["transpiled_depth"].mean()),
    "max_transpiled_depth": int(transpile_df["transpiled_depth"].max()),
    "mean_transpiled_2q_gates": float(
        transpile_df["transpiled_num_2q_gates"].mean()
    ),
    "max_transpiled_2q_gates": int(
        transpile_df["transpiled_num_2q_gates"].max()
    ),
    "note": "No IBM Runtime jobs were submitted in this step."
}

manifest_path = JOBS_DIR / "phase16_step05_job_plan_manifest.json"
manifest_path.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8"
)

print("Phase16 Step05 complete.")
print(f"Available backends: {out_backend}")
print(f"Transpile summary: {out_transpile}")
print(f"Job plan: {out_job_plan}")
print(f"Summary: {out_summary}")
print("No IBM Runtime jobs submitted.")