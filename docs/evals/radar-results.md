# Research radar run (P2-13)

Run 2026-10-26 15:51 UTC with `qwen3.5:4b` on a throwaway database, by `backend/scripts/radar_eval.py`: the ideas in `docs/evals/research_form.json`, their research forms, then one nightly radar run against the real arXiv and Semantic Scholar.

## Summary

- **Queries searched:** 24 (`nightly` run), up to 5 papers per query from each source, since 30 days back.
- **Papers:** 120 found, 109 kept as suggestions (new: 109); Semantic Scholar: rate_limited; arXiv failures: 0.
- **Searching took** 83 s (≥ 72 s for arXiv alone at 3 s apart).
- **Judged:** 40 paper–idea pairs, 15 related; **7 matches** (at most 1 per idea).
- **Judge time per idea:** median 83 s, max 85 s.

## Matches

- **Battery that heals itself** ← Microphase Separation and Ionic Aggregation in Oppositely Charged End-Functionalized Polymer Blends (2026, arxiv)
  - Matches your idea: Examines ion-correlation effects in charged polymer blends, relevant to the physics of your healing binder.
  - https://arxiv.org/abs/2610.24361
- **Fusion with magnets that bend** ← A New Degree of Freedom in Stellarator Coil Design (2026, arxiv)
  - Matches your idea: Introduces reversed toroidal field coils to decouple coil constraints and enable more compact stellarator designs.
  - https://arxiv.org/abs/2610.14396
- **Gravity waves from tiny black holes** ← Primordial black holes (2026, arxiv)
  - Matches your idea: Reviews primordial black hole formation models and observational testing methods relevant to your idea.
  - https://arxiv.org/abs/2610.10750
- **Hall thruster cubesat** ← Contributions of the breathing waveform and residual fluctuations to power and higher-order spectra in a Hall-thruster plume (2026, arxiv)
  - Matches your idea: Analyzes power and spectral fluctuations in Hall-thruster plumes, relevant to discharge stability.
  - https://arxiv.org/abs/2610.11348
- **Sail plus ion drive** ← Robust Halo Orbit Stationkeeping Under Missed Thrust Events and Maneuver Execution Errors (2026, arxiv)
  - Matches your idea: Models stationkeeping under thrust errors, directly addressing your idea's need for reliable orbital maintenance.
  - https://arxiv.org/abs/2610.12906
- **Quantum sensors for navigation** ← A Photonic Integrated Light Generation, Control, and Delivery Engine for Creating Cold Atoms (2026, arxiv)
  - Matches your idea: Demonstrates photonic integration to create cold atoms on a chip for miniaturized sensors.
  - https://arxiv.org/abs/2610.17918
- **Search my own notes** ← Concepts Complement Dense Semantics: Learning Compact Sparse Spaces for Text-Image Retrieval (2026, arxiv)
  - Matches your idea: Proposes a compact sparse learning framework to complement dense semantic matching with lexical evidence.
  - https://arxiv.org/abs/2609.32671

## Every judged pair

| Idea | Paper | Sim. | Judge | Score | Reason |
| --- | --- | --- | --- | --- | --- |
| Moon dust as shielding | Surface regolith model of near-Earth asteroid (3200) Phaethon | 0.75 | no, weak |  | Models asteroid regolith composition and structure, which is relevant but not lunar. |
| Moon dust as shielding | Models of spectral bumps of primary cosmic rays and multi-messenger tests | 0.73 | no, weak |  | Analyzes primary cosmic ray spectra without addressing shielding or attenuation. |
| Moon dust as shielding | Do Earth-Trained Humanoid Controllers Walk on the Moon? Gravity, Terrain, and Soil Transfer | 0.72 | no, weak |  | Studies humanoid locomotion on lunar terrain, not radiation shielding properties. |
| Moon dust as shielding | MARE: An Open-Source Lunar Rover Simulator with Shadow Ground Truth for Perception and Autonomy | 0.70 | no, weak |  | Simulates rover perception and navigation, offering no data on regolith radiation attenuation. |
| Moon dust as shielding | Design and implementation of thermal control strategy for micro-size lunar exploration rover hakuto | 0.70 | no, some |  | Measures thermal effects of lunar regolith conduction, which is distinct from radiation shielding. |
| Search my own notes | **Concepts Complement Dense Semantics: Learning Compact Sparse Spaces for Text-Image Retrieval** | 0.79 | related, strong | 0.99 | Proposes a compact sparse learning framework to complement dense semantic matching with lexical evidence. |
| Search my own notes | Towards Semi-Automatically Comparing Keyword-Based and Semantic Search Accuracy | 0.78 | related, strong | 0.98 | Introduces a quantitative framework to compare keyword-based and semantic search accuracy directly. |
| Search my own notes | Tool-calling retrieval versus vector RAG for a small Greek--English knowledge base: accuracy and robustness to how users type Greek | 0.77 | related, strong | 0.96 | Compares tool-calling retrieval against vector RAG on a small, frequently edited knowledge base. |
| Search my own notes | Evidence-Gated Bilingual RAG for Reliable Consumer Banking Search | 0.75 | related, strong | 0.94 | Presents an evidence-gated hybrid dense-lexical retrieval framework for reliable search accuracy. |
| Search my own notes | Beyond Semantic Similarity: Performance and Costs of Agentic Retrieval for Complex Tasks | 0.75 | no, weak |  | Investigates agentic retrieval combining LLM reasoning with corpus exploration for complex tasks. |
| Quantum sensors for navigation | Moving quantum sensors | 0.77 | no, weak |  | Investigates quantum motion advantages for field detection rather than inertial navigation. |
| Quantum sensors for navigation | **A Photonic Integrated Light Generation, Control, and Delivery Engine for Creating Cold Atoms** | 0.75 | related, strong | 0.94 | Demonstrates photonic integration to create cold atoms on a chip for miniaturized sensors. |
| Quantum sensors for navigation | Single-step SU(3) Hahn Echo in a Qutrit Atom Interferometer | 0.71 | related, strong | 0.89 | Extends coherence time in atom interferometers using SU(3) gates, critical for navigation. |
| Quantum sensors for navigation | Tread: A Visuo-Inertial Framework for Terrain and Locomotion Context-Aware Gait-Phase and Speed Estimation in Wearable Robotics | 0.70 | no, weak |  | Uses wearable IMUs and cameras for gait estimation, not autonomous inertial navigation. |
| Quantum sensors for navigation | XoNav: An Exoskeleton as a Personalized Haptic Interface for Assisted Navigation | 0.69 | no, weak |  | Provides haptic navigation cues for humans, lacking the quantum sensor technology needed. |
| Sail plus ion drive | SAIL: Scientific Agentic Intelligence via a Science-Aware Loop | 0.72 | no, weak |  | Describes an AI research model unrelated to solar sails or ion thrusters. |
| Sail plus ion drive | **Robust Halo Orbit Stationkeeping Under Missed Thrust Events and Maneuver Execution Errors** | 0.69 | related, strong | 0.87 | Models stationkeeping under thrust errors, directly addressing your idea's need for reliable orbital maintenance. |
| Sail plus ion drive | Successfully Reproducing Solar Orbiter Polar Field Observations with a Surface Flux Transport Model | 0.69 | no, weak |  | Studies solar magnetic fields and flux transport models, not the propulsion mechanics of your hybrid system. |
| Sail plus ion drive | Radiation pressure powers quasar broad absorption line winds but fails to drive galaxy feedback | 0.68 | no, some |  | Analyzes radiation pressure in galactic quasars, which differs from solar sail light pressure dynamics. |
| Sail plus ion drive | SAIL: A Learnable Generalisation of Spatial Autocorrelation over Graph-Structured Data | 0.66 | no, weak |  | Introduces a spatial autocorrelation AI model with no connection to spacecraft propulsion or orbital mechanics. |
| Hall thruster cubesat | Liquid xenon positron target flow optimizations | 0.69 | no, weak |  | Studies liquid xenon flow for positron targets, not krypton propellant for Hall thrusters. |
| Hall thruster cubesat | **Contributions of the breathing waveform and residual fluctuations to power and higher-order spectra in a Hall-thruster plume** | 0.67 | related, strong | 0.84 | Analyzes power and spectral fluctuations in Hall-thruster plumes, relevant to discharge stability. |
| Hall thruster cubesat | Coupled Thermochemical Ablation and Rarefied Particle Erosion during Mars Entry | 0.67 | no, weak |  | Examines particle erosion during Mars entry, loosely related to channel wall erosion mechanisms. |
| Hall thruster cubesat | Enhancement of the Topological Hall Effect through Engineering the Skyrmion Size and Shape | 0.66 | no, weak |  | Investigates the topological Hall effect in magnetic skyrmions, unrelated to plasma propulsion. |
| Hall thruster cubesat | Bichargon Hall Effect | 0.64 | no, weak |  | Predicts a bosonic charge Hall effect in insulators, unrelated to electrothermal thrusters. |
| Gravity waves from tiny black holes | **Primordial black holes** | 0.81 | related, strong | 1.01 | Reviews primordial black hole formation models and observational testing methods relevant to your idea. |
| Gravity waves from tiny black holes | Primordial black holes and scalar-induced gravitational waves in the supersymmetric 331 model from SU(6) | 0.80 | related, strong | 1.00 | Calculates scalar-induced gravitational waves from primordial black holes in a specific supersymmetric model. |
| Gravity waves from tiny black holes | Galaxy merger-driven signatures in massive black hole pair hosts across cosmic time | 0.74 | no, weak |  | Studies massive black hole mergers driven by galaxy interactions, not tiny primordial black holes. |
| Gravity waves from tiny black holes | Geometrothermodynamics of Black Hole Shadows: A Review | 0.72 | no, weak |  | Reviews black hole shadows and thermodynamics, which does not address gravitational wave detection. |
| Gravity waves from tiny black holes | Conservative Orbital Resonance Networks as Local Environmental Diagnostics for Extreme Mass Ratio Inspirals | 0.68 | no, weak |  | Analyzes orbital resonances for extreme mass ratio inspirals, unrelated to primordial black hole mergers. |
| Fusion with magnets that bend | **A New Degree of Freedom in Stellarator Coil Design** | 0.81 | related, strong | 1.02 | Introduces reversed toroidal field coils to decouple coil constraints and enable more compact stellarator designs. |
| Fusion with magnets that bend | Stellarators Linking Axisymmetric Mirrors Part 1: Coil Design, MHD Equilibrium, and Physics Metrics | 0.78 | related, some | 0.73 | Studies a hybrid stellarator-mirror concept using optimized poloidally omnigenous configurations for rotational transform. |
| Fusion with magnets that bend | Controlling writhe in stellarator optimization | 0.76 | related, strong | 0.94 | Presents a method to target plasma boundary writhe during stellarator optimization without relying on MHD equilibrium solves. |
| Fusion with magnets that bend | Quantum computing for plasma physics in magnetic-confinement fusion | 0.70 | no, weak |  | Reviews quantum computing applications for plasma simulations but notes current limitations in realistic fusion modeling. |
| Fusion with magnets that bend | High-Efficiency and Large Supercurrent Rectification with Superconducting Coil | 0.69 | no, weak |  | Demonstrates superconducting diodes for rectification which is unrelated to stellarator magnetic confinement physics. |
| Battery that heals itself | Influence of Electrode Thickness and Electrolyte Composition on SEI Formation and Cycle Stability in Binder-Free Hard Carbon Anodes for Na-Ion Batteries | 0.74 | no, weak |  | Studies binder-free sodium-ion anodes, which is a different chemistry from your lithium-ion self-healing concept. |
| Battery that heals itself | Visualizing surface-reaction-driven chloride migration and cascading failure in sulfide solid electrolytes | 0.73 | no, weak |  | Analyzes solid electrolyte degradation mechanisms rather than polymer binder self-healing in electrodes. |
| Battery that heals itself | **Microphase Separation and Ionic Aggregation in Oppositely Charged End-Functionalized Polymer Blends** | 0.70 | related, some | 0.66 | Examines ion-correlation effects in charged polymer blends, relevant to the physics of your healing binder. |
| Battery that heals itself | Space Charge Layer and Facile Halide Rearrangement Enable Fast Lithium-Ion Transport at Halide Solid Electrolyte Interfaces | 0.70 | no, weak |  | Investigates halide solid electrolyte interfaces and ion transport, not electrode binder mechanics. |
| Battery that heals itself | Effect of Added Salts on the Interfacial Dynamics of Monovalent Metal Ions and Model Water-Soluble Polymers | 0.69 | related, some | 0.65 | Discusses salt effects on polymer hydration dynamics, which relates to how your binder interacts with the electrolyte. |
