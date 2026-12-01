# ECE 5332 Quantum Computing - Projects

Projects from ECE 5332 Quantum Computing at Texas Tech University (Fall 2026). They cover circuits built in IBM Quantum Composer and an implementation of the Bernstein-Vazirani algorithm in Qiskit, with results from simulation, a hardware noise model and a real IBM quantum computer (ibm_marrakesh, a 156-qubit Heron r2).

| Folder | Project | Tools |
|---|---|---|
| [`project1-composer-labs`](project1-composer-labs) | Bell states, building gates from other gates, Ramsey phase estimation | IBM Quantum Composer (OpenQASM 3), ibm_marrakesh |
| [`project2-bernstein-vazirani`](project2-bernstein-vazirani) | Bernstein-Vazirani algorithm: ideal, classical and noisy runs | Qiskit 2.6, Qiskit Aer, qiskit-ibm-runtime |

---

## Project 2: Bernstein-Vazirani algorithm in Qiskit

The Bernstein-Vazirani algorithm finds a hidden n-bit string `s` from an oracle that computes `f(x) = s·x mod 2`. It needs **one oracle query**, while any classical method needs **n**.

<p align="center">
  <img src="project2-bernstein-vazirani/figures/circuit_bv_1011.png" width="70%" alt="Bernstein-Vazirani circuit for s = 1011">
</p>

**What the code does**
- Builds Bernstein-Vazirani circuits for secrets of 3, 4, 6 and 8 bits (`101`, `1011`, `110101`, `10110101`).
- Runs them on the ideal Aer simulator. Each secret is returned on all 1,024 shots.
- Checks the algorithm exactly with statevectors for **all 510 secrets** of length 1 to 8. Every one succeeds with probability 1.
- Runs a classical baseline that queries the same oracle one bit at a time. It needs n queries, against 1 for the quantum version.
- Simulates the circuits with the **ibm_marrakesh noise model** (`FakeMarrakesh`):

| Secret length n | Success rate (noisy) | Two-qubit gates after routing | Transpiled depth |
|---|---|---|---|
| 3 | 98.6% | 2 | 15 |
| 4 | 97.5% | 3 | 16 |
| 6 | 95.6% | 7 | 28 |
| 8 | 93.8% | 11 | 40 |

Success drops as n grows because of readout error and the extra gates added to route the circuit on the processor. The secret is still the most frequent result every time.

<p align="center">
  <img src="project2-bernstein-vazirani/figures/success_vs_n.png" width="48%" alt="Success rate vs secret length">
  <img src="project2-bernstein-vazirani/figures/queries_vs_n.png" width="48%" alt="Quantum vs classical query count">
</p>

**Files**

| File | Purpose |
|---|---|
| `bv_core.py` | Circuit builders: oracle, BV circuit, classical query circuits |
| `bv_project2.py` | Ideal simulation, exhaustive check, classical comparison and noisy simulation; writes `results/sim_results.json` |
| `make_figures.py` | Circuit diagrams and plots in `figures/` |
| `run_bv_hardware.py` | Sends the circuits to a real IBM quantum computer |
| `report/` | Full technical report (PDF) |

**Running it**

```sh
cd project2-bernstein-vazirani
pip install -r requirements.txt
python bv_project2.py      # under a minute; no IBM account needed
python make_figures.py     # regenerates figures/
```

To run on real hardware, you need an IBM Quantum account with an API key from [quantum.cloud.ibm.com](https://quantum.cloud.ibm.com):

```sh
python run_bv_hardware.py --token YOUR_API_KEY   # the key is saved after the first run
python run_bv_hardware.py --backend ibm_fez      # optional: choose a backend
```

Qiskit prints bit strings right to left (q[0] is the rightmost bit), so the oracle is wired with `reversed(s)`. That way the measured string reads exactly as the secret.

---

## Project 1: Quantum Composer labs

A lab report on circuits built and simulated in IBM Quantum Composer. Selected circuits were also run on ibm_marrakesh (1,024 shots each).

- **Bell states:** all four Bell states, derived on paper, simulated and run on hardware. Between 96.0% and 96.7% of hardware shots landed on the allowed outcomes. The rest came from readout and two-qubit gate error, with a bias toward 0 caused by T1 relaxation.
- **Building gates from other gates:** controlled-Z from H and CNOT, controlled-Y from S†, S and CNOT, plus a circuit identity. Each construction is checked against Composer's built-in gate with a test input that also catches relative-phase errors.
- **Ramsey X and Ramsey Y:** an unknown phase is recovered from measurement probabilities. Ramsey X gives cos φ and Ramsey Y gives sin φ. Together they pin down φ = 3π/4, which matches three T gates.

See [`project1-composer-labs/Project1_Quantum_Composer_Labs.pdf`](project1-composer-labs/Project1_Quantum_Composer_Labs.pdf) for the derivations, Composer screenshots and hardware histograms.

---

## Author

Nicholas Soliz - Computer Engineering, Texas Tech University
