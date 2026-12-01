"""Run the Project 2 Bernstein-Vazirani circuits on a real IBM quantum computer.

Setup (one time):
    pip install qiskit qiskit-ibm-runtime

Run:
    python run_bv_hardware.py --token YOUR_IBM_API_KEY

Your API key is on the IBM Quantum Platform dashboard (quantum.cloud.ibm.com).
After the first run you can drop --token; the account is saved locally.

The script submits ONE job (8 circuits, 1,024 shots each), waits for it,
and writes bv_hardware_results.json in the current folder.
Expected quantum run time is well under a minute.
"""

import argparse
import json
from datetime import datetime, timezone

from qiskit import QuantumCircuit
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler

SECRETS = ["101", "1011", "110101", "10110101"]
DEMO_SECRET = "1011"


def add_oracle(qc, s):
    n = len(s)
    for i, bit in enumerate(reversed(s)):
        if bit == "1":
            qc.cx(i, n)


def bv_circuit(s):
    n = len(s)
    qc = QuantumCircuit(n + 1, n, name=f"BV_{s}")
    qc.x(n)
    qc.h(range(n + 1))
    qc.barrier()
    add_oracle(qc, s)
    qc.barrier()
    qc.h(range(n))
    qc.measure(range(n), range(n))
    return qc


def classical_query_circuit(s, i):
    n = len(s)
    qc = QuantumCircuit(n + 1, 1, name=f"classical_{s}_bit{i}")
    qc.x(i)
    qc.barrier()
    add_oracle(qc, s)
    qc.barrier()
    qc.measure(n, 0)
    return qc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", help="IBM Quantum API key (only needed the first time)")
    ap.add_argument("--backend", default="ibm_marrakesh",
                    help="backend name (default ibm_marrakesh, same as Project 1)")
    ap.add_argument("--shots", type=int, default=1024)
    args = ap.parse_args()

    if args.token:
        QiskitRuntimeService.save_account(channel="ibm_quantum_platform",
                                          token=args.token, overwrite=True,
                                          set_as_default=True)
    service = QiskitRuntimeService()

    try:
        backend = service.backend(args.backend)
    except Exception:
        backend = service.least_busy(operational=True, simulator=False)
        print(f"{args.backend} not available, using least busy backend {backend.name}")
    print(f"Backend: {backend.name}")

    circuits = [bv_circuit(s) for s in SECRETS]
    circuits += [classical_query_circuit(DEMO_SECRET, i) for i in range(len(DEMO_SECRET))]

    pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
    isa = [pm.run(c) for c in circuits]

    sampler = Sampler(mode=backend)
    job = sampler.run(isa, shots=args.shots)
    print(f"Submitted job {job.job_id()}; waiting for results (queue time varies)...")
    result = job.result()

    out = {
        "backend": backend.name,
        "job_id": job.job_id(),
        "shots": args.shots,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "circuits": {},
    }
    for qc, tqc, pub in zip(circuits, isa, result):
        counts = pub.data.c.get_counts()
        ops = tqc.count_ops()
        out["circuits"][qc.name] = {
            "counts": counts,
            "transpiled_depth": tqc.depth(),
            "two_qubit_gates": int(sum(v for k, v in ops.items() if k in ("cz", "ecr", "cx"))),
        }
        top = max(counts, key=counts.get)
        print(f"{qc.name:22s} most frequent: {top}  ({counts[top]}/{args.shots})")

    with open("bv_hardware_results.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Saved bv_hardware_results.json")


if __name__ == "__main__":
    main()
