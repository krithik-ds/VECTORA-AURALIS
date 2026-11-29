"""
Vectora — Cross-Clip Bayesian Aggregator (ARCHITECTURE.md Section 9)
Converts noisy, individual fly-by acoustic events over an entire night/session
into a confident trap-level surveillance report:
1. Trap Species Composition Estimation (Posterior mean)
2. Vector Presence Probability (Bayesian evidence accumulation / OR over events)
3. Automated Public Health Action Alert (Triggered if p_vector_present > tau)
"""

import numpy as np
import pandas as pd


class TrapSessionAggregator:
    def __init__(self, tau_alert=0.85):
        """
        tau_alert: probability threshold to trigger a vector containment / fogging alert
        """
        self.tau_alert = tau_alert
        self.events = []

    def add_event(self, timestamp, species_probs, sex_probs, vector_prob, raw_snr_db=None):
        """
        species_probs: array of probabilities across classes
        sex_probs: [p_female, p_male, p_none]
        vector_prob: float (probability that this event is a biting vector)
        """
        self.events.append({
            "timestamp": timestamp,
            "species_probs": np.array(species_probs),
            "sex_probs": np.array(sex_probs),
            "p_vector": float(vector_prob),
            "snr_db": raw_snr_db
        })

    def compute_session_report(self, species_names):
        if len(self.events) == 0:
            return {"status": "NO_EVENTS", "total_passes": 0}

        n_events = len(self.events)
        all_sp = np.stack([e["species_probs"] for e in self.events])
        all_sex = np.stack([e["sex_probs"] for e in self.events])
        all_p_vec = np.array([e["p_vector"] for e in self.events])

        # 1. Trap Composition: Mean posterior distribution across all fly-by passes
        composition = np.mean(all_sp, axis=0)
        sex_composition = np.mean(all_sex, axis=0)

        # 2. Vector Presence Probability over session:
        # P(At least one vector present) = 1 - Product(1 - P(vector_i))
        # Computed in log-space for numerical stability: 1 - exp(sum(log(1 - p_i)))
        clipped_p = np.clip(all_p_vec, 1e-6, 1.0 - 1e-6)
        log_no_vector = np.sum(np.log(1.0 - clipped_p))
        p_vector_present = 1.0 - np.exp(log_no_vector)

        # 3. High-Confidence Vector Count (Events where p_vector > 0.5)
        vector_count = int(np.sum(all_p_vec > 0.5))
        female_count = int(np.sum(all_sex[:, 0] > 0.5))

        # 4. Action Alert Decision
        trigger_alert = p_vector_present >= self.tau_alert and vector_count >= 2

        report = {
            "total_flyby_events": n_events,
            "female_mosquito_passes": female_count,
            "confirmed_vector_passes": vector_count,
            "p_vector_present_in_trap": float(p_vector_present),
            "alert_triggered": bool(trigger_alert),
            "action_recommendation": (
                "🚨 ACTION REQUIRED: Deploy targeted larval treatment / local fogging."
                if trigger_alert else
                "🟢 CLEAR: Routine surveillance, no immediate intervention needed."
            ),
            "species_composition": {
                name: float(prob) for name, prob in zip(species_names, composition)
            },
            "sex_composition": {
                "Female (Biting)": float(sex_composition[0]),
                "Male (Harmless)": float(sex_composition[1]),
                "Ambient / Noise": float(sex_composition[2])
            }
        }
        return report


def demo_aggregation():
    print("=" * 65)
    print("🦟 VECTORA TRAP-LEVEL BAYESIAN AGGREGATOR DEMO")
    print("=" * 65)

    species_names = ["Aedes aegypti", "Aedes albopictus", "Culex / Anopheles", "Other / Noise"]
    agg = TrapSessionAggregator(tau_alert=0.85)

    # Simulate an overnight session: 10 ambient passes + 3 Aedes aegypti female passes
    np.random.seed(42)
    print("Simulating 12 overnight fly-by events inside the trap...")

    # 9 background noise / non-target passes
    for i in range(9):
        sp_probs = [0.05, 0.05, 0.10, 0.80]
        agg.add_event(
            timestamp=f"22:{10+i:02d}:00",
            species_probs=sp_probs,
            sex_probs=[0.05, 0.05, 0.90],
            vector_prob=0.04
        )

    # 3 Aedes aegypti female passes
    for i in range(3):
        sp_probs = [0.82, 0.12, 0.04, 0.02]
        agg.add_event(
            timestamp=f"02:{15+i*10:02d}:00",
            species_probs=sp_probs,
            sex_probs=[0.94, 0.04, 0.02],
            vector_prob=0.88
        )

    report = agg.compute_session_report(species_names)

    print(f"\n[Session Summary]")
    print(f"Total Fly-by Events Detected : {report['total_flyby_events']}")
    print(f"Biting Female Passes         : {report['female_mosquito_passes']}")
    print(f"Confirmed Vector Passes      : {report['confirmed_vector_passes']}")
    print(f"P(Vector Present in Trap)    : {report['p_vector_present_in_trap']*100:.2f}%")
    print(f"\nPublic Health Status:")
    print(f" -> {report['action_recommendation']}")

    print("\nTrap Species Composition:")
    for sp, pct in report['species_composition'].items():
        print(f"  • {sp:<25}: {pct*100:5.1f}%")

    print("\nTrap Sex Composition:")
    for sex, pct in report['sex_composition'].items():
        print(f"  • {sex:<25}: {pct*100:5.1f}%")
    print("=" * 65)


if __name__ == "__main__":
    demo_aggregation()
