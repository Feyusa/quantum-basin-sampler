import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.linalg import expm

from qbasin.analysis.plateaus import exact_plateaus
from qbasin.core.graphs import signed_instance
from qbasin.core.ising import SignedIsing
from qbasin.experiments.signed import _metrics, run_campaign
from qbasin.landscape import IsingLandscape
from qbasin.simulation.statevector import apply_hamiltonian, evolve


class SignedPipelineTests(unittest.TestCase):
    def test_legacy_model_identity(self):
        from qbasin.embedding import SignedIsing as Legacy

        self.assertIs(Legacy, SignedIsing)

    def test_graph_disorder_and_limits(self):
        spec = {"kind": "square", "rows": 2, "cols": 3, "positive_probability": 0.5}
        a, edges = signed_instance(spec, disorder_seed=2)
        b, _ = signed_instance(spec, disorder_seed=2)
        np.testing.assert_array_equal(a.J, b.J)
        self.assertEqual(len(edges), 7)
        self.assertEqual(set(a.J.ravel()), {-1.0, 0.0, 1.0})
        for p, sign in [(0, -1), (1, 1)]:
            m, _ = signed_instance(dict(spec, positive_probability=p), disorder_seed=2)
            self.assertTrue(all(m.J[i, j] == sign for i, j in edges))
        with self.assertRaises(ValueError):
            signed_instance(
                {"kind": "explicit", "n_spins": 3, "edges": [[0, 1]]}, disorder_seed=0
            )

    def test_frustrated_triangle_single_plateau(self):
        J = np.ones((3, 3)) - np.eye(3)
        landscape, c = SignedIsing(J, np.zeros(3)).occupation_model()
        part = exact_plateaus(landscape, constant=c)
        self.assertEqual(len(part.minimum_components), 1)
        self.assertEqual(len(set(part.strict_labels)), 6)
        self.assertEqual(len(set(part.labels)), 1)
        self.assertTrue(np.all(part.energies[part.labels] == -1))
        metrics = _metrics({"000": 1, "111": 1}, part, -1, 3)
        self.assertEqual(metrics["low_energy_plateau_coverage"], 1)

    def test_ferromagnetic_pair_separate_plateaus(self):
        l, c = SignedIsing(np.array([[0, -1], [-1, 0]]), np.zeros(2)).occupation_model()
        p = exact_plateaus(l, constant=c)
        self.assertEqual(len(p.minimum_components), 2)
        self.assertNotEqual(p.labels[0], p.labels[3])
        self.assertEqual(p.labels[1], p.labels[2])

    def test_flat_component_with_exit_not_minimum(self):
        # n0+n1-2*n0*n1 + 0*n2: two flat minima, upper flat components exit.
        V = np.zeros((3, 3))
        V[0, 1] = V[1, 0] = -2
        l = IsingLandscape(V, np.array([-1, -1, 0]), ("a", "b", "c"))
        p = exact_plateaus(l)
        self.assertEqual(len(p.minimum_components), 2)
        self.assertTrue(np.all(p.energies[p.labels] == 0))
        self.assertEqual(p.labels[0], p.labels[1])

    def test_all_state_energies_and_flip_costs(self):
        m, _ = signed_instance(
            {"kind": "triangular", "rows": 2, "cols": 3}, disorder_seed=42
        )
        l, c = m.occupation_model()
        energies = l.all_energies() + c
        for state, E in enumerate(energies):
            x = l.occupations(format(state, "06b"))
            self.assertAlmostEqual(E, m.energy(2 * x - 1))
            for i, cost in enumerate(l.flip_costs(x)):
                self.assertAlmostEqual(cost, energies[state ^ (1 << (5 - i))] - E)

    def test_hamiltonian_action_and_convergence(self):
        m, _ = signed_instance({"kind": "chain", "n_spins": 3}, disorder_seed=2)
        l, c = m.occupation_model()
        E = l.all_energies() + c
        size = len(E)
        H = np.diag(E).astype(complex)
        for i in range(size):
            for bit in range(3):
                H[i, i ^ (1 << bit)] -= 0.7
        v = np.random.default_rng(2).normal(size=size) + 1j * np.random.default_rng(
            3
        ).normal(size=size)
        np.testing.assert_allclose(apply_hamiltonian(v, E, 0.7, 1), H @ v)
        expected = expm(-1j * 0.6 * H) @ np.full(size, 1 / np.sqrt(size))
        errors = []
        for steps in [10, 20, 40]:
            psi = evolve(
                E, duration=0.6, steps=steps, a_start=0.7, a_end=0.7, b_start=1, b_end=1
            )
            errors.append(np.linalg.norm(psi - expected))
            self.assertAlmostEqual(np.linalg.norm(psi), 1)
        self.assertLess(errors[1], errors[0] / 3)
        self.assertLess(errors[2], errors[1] / 3)

    def test_pure_diagonal_and_driver_limits(self):
        E = np.array([-1, 1, 1, -1.0])
        psi = evolve(E, duration=0.5, steps=10, a_start=0, a_end=0, b_start=1, b_end=1)
        np.testing.assert_allclose(psi, np.exp(-0.5j * E) / 2, atol=1e-12)
        psi = evolve(E, duration=0.5, steps=10, a_start=2, a_end=2, b_start=0, b_end=0)
        np.testing.assert_allclose(psi, np.exp(2j) * np.ones(4) / 2, atol=1e-12)

    def test_campaign_resume_and_provenance(self):
        config = {
            "graph": {"kind": "chain", "n_spins": 3},
            "disorder_seeds": [1, 2],
            "shots": 32,
            "discovery_budgets": [8, 32],
            "quantum": {"duration": 0.2, "steps": 8, "a_start": 2},
            "classical": [{"name": "uniform_random"}],
        }
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / "config.json"
            path.write_text(json.dumps(config))
            out = root / "out"
            run_campaign(path, out)
            result = (out / "tasks/1/quantum.json").read_text()
            run_campaign(path, out)
            self.assertEqual(result, (out / "tasks/1/quantum.json").read_text())
            self.assertTrue((out / "paired_effects.csv").exists())
            payload = json.loads(result)
            self.assertEqual(sum(payload["raw_counts"].values()), 32)
            self.assertAlmostEqual(
                sum(payload["metadata"]["exact_basin_probabilities"].values()), 1
            )
            config["seed"] = 99
            path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):
                run_campaign(path, out)

    def test_guards(self):
        with self.assertRaises(ValueError):
            evolve(np.ones(8), duration=1, steps=1, a_start=1, max_memory_mib=0.0001)
        with self.assertRaises(ValueError):
            SignedIsing(np.eye(2), np.array(1))


if __name__ == "__main__":
    unittest.main()
