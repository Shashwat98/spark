# Research form eval (P2-12)

Run 2026-10-26 15:05 UTC with `qwen3.5:4b` on a throwaway database, by `backend/scripts/research_form_eval.py` over `docs/evals/research_form.json` (8 casual ideas).

## Summary

- **Forms written:** 8 of 8, all valid (Pydantic).
- **Expected terms used:** 32 of 32.
- **Queries that found papers on arXiv:** 24 of 24 (top 3 by relevance; judge the titles below by eye).
- **Time per form:** median 37 s, max 47 s.

## Each idea

### Sail plus ion drive

- **Core question:** Can hybrid propulsion systems combining solar sails with electric ion thrusters optimize mission efficiency in high-radiation environments?
- **Terms:** solar sailing, ion propulsion, station-keeping, radiation pressure, propellant-free maneuvering, low-thrust trajectory, heliospheric environment, electrodynamic tether, photon pressure, orbital maintenance, solar array deployment, specific impulse, delta-v budget, propellant efficiency, interplanetary transfer
- **Subfields:** solar sailing, ion propulsion, orbital mechanics, spacecraft attitude control, heliospheric physics
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `hybrid solar sail ion thruster`
    - Solar Sail: Materials and Space Environmental Effects
    - SEP environment in the inner heliosphere from Solar Orbiter and Parker Solar Probe
    - Corotating Shock Waves and the Solar-Wind Source of Energetic Ion Abundances: Power Laws in A/Q
  - `propellant-free station keeping Sun`
    - SOLIS: reconciling disk-integrated and disk-resolved spectra from the Sun
    - On Ratio Monotonicity of a New Kind of Numbers Conjectured by Z.-W. Sun
    - Proof of a Conjecture of Z.-W. Sun on Trigonometric Series
  - `radiation pressure ion drive synergy`
    - Measurements of Radiation Pressure owing to the Grating Momentum
    - The use of LEDs as a light source for fluorescence pressure measurements
    - High pressure research using muons at the Paul Scherrer Institute

### Hall thruster cubesat

- **Core question:** Can krypton propellant enable efficient small-scale Hall thruster operation within the limited power budget of a 3U CubeSat?
- **Terms:** krypton propellant, xenon substitution, Hall thruster efficiency, channel wall erosion, specific impulse, power specific thrust, 3U CubeSat, 20 W power budget, ionization efficiency, discharge voltage, propellant cost, miniaturized thruster, plasma channel stability, mass flux, thruster scaling laws
- **Subfields:** electric propulsion, CubeSat technology, propulsion systems, spacecraft power management, ion thrusters
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `krypton Hall thruster efficiency small scale`
    - Plasma Diagnostic and Performance of a Permanent Magnet Hall Thruster
    - Giant topological and planar Hall effect in Cr$_{1/3}$NbS$_{2}$
    - Electrospray Thruster Plume Impingement on CubeSat Solar Arrays: A Particle-Tracking Study
  - `channel erosion krypton vs xenon CubeSat`
    - Removing krypton from xenon by cryogenic distillation to the ppq level
    - The XENON Dark Matter Experiment
    - Detection of krypton in xenon for dark matter applications
  - `low power budget ion thruster scaling`
    - Plasma Diagnostic and Performance of a Permanent Magnet Hall Thruster
    - Electrospray Thruster Plume Impingement on CubeSat Solar Arrays: A Particle-Tracking Study
    - Superstructures at low spin - high spin transitions

### Search my own notes

- **Core question:** How can hybrid retrieval methods combining dense vector similarity and keyword matching improve the accuracy of retrieving specific passages from personal knowledge bases for small language model inference?
- **Terms:** hybrid search, dense embeddings, sparse coding, retrieval-augmented generation, knowledge base, vector similarity, keyword matching, context window, citation tracking, personalized indexing, semantic search, exact match, small language model, fact memorization, passage retrieval
- **Subfields:** retrieval-augmented generation, information retrieval, natural language processing, knowledge graphs, personalized search engines
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `hybrid dense sparse retrieval personal knowledge base`
    - Query Expansion Should Be Coordinated: Dense Expands, Sparse Anchors
    - RALI@iKAT 2026: Retrieval-aware User Profile Denoising via Personalized Conversational Dense Retrieval
    - Blended RAG: Improving RAG (Retriever-Augmented Generation) Accuracy with Semantic Search and Hybrid Query-Based Retrievers
  - `keyword embedding fusion small language model RAG`
    - Fusion Embedding: A Unified Embedding Space for Text, Image, Video, and Audio
    - RAG System for Supporting Japanese Litigation Procedures: Faithful Response Generation Complying with Legal Norms
    - Attention-based End-to-End Models for Small-Footprint Keyword Spotting
  - `citation-aware passage retrieval from local notes`
    - Privacy-Preserving Important Passage Retrieval
    - Improving Passage Retrieval with Zero-Shot Question Generation
    - On Single and Multiple Representations in Dense Passage Retrieval

### Moon dust as shielding

- **Core question:** What is the optimal thickness of lunar regolith required to attenuate cosmic rays and solar particle events while accounting for secondary particle production?
- **Terms:** lunar regolith, radiation shielding, cosmic ray attenuation, solar particle events, secondary particle production, hadronic cascade, neutron flux, gamma radiation, proton flux, effective atomic number, mass thickness, spacecraft shielding, habitation module, radiation dose equivalent, Monte Carlo simulation
- **Subfields:** planetary science, astrophysics, space exploration engineering, radiation protection, astrobiology
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `lunar regolith radiation shielding thickness`
    - Moon's Radiation Environment and Expected Performance of Solar Cells during Future Lunar Missions
    - Science from the Moon: The NASA/NLSI Lunar University Network for Astrophysics Research (LUNAR)
    - Rheological Lunar Regolith Simulants
  - `cosmic ray attenuation regolith Monte Carlo`
    - A Multilevel Monte Carlo Asymptotic-Preserving Particle Method for Kinetic Equations in the Diffusion Limit
    - Metropolis Methods for Quantum Monte Carlo Simulations
    - Acceleration and Interaction of Ultra High Energy Cosmic Rays
  - `secondary particle production lunar habitat`
    - Science from the Moon: The NASA/NLSI Lunar University Network for Astrophysics Research (LUNAR)
    - State of the Art Report for Smart Habitat for Older Persons -- Working Group 3 -- Healthcare
    - Variable Emissivity Modeling for Sustainable Lunar Surface Habitats

### Gravity waves from tiny black holes

- **Core question:** Can tabletop detectors observe gravitational wave signals generated by mergers of primordial black holes?
- **Terms:** primordial black holes, gravitational waves, high-frequency detection, tabletop interferometer, micro-black hole mergers, strain sensitivity, quantum gravity, cosmological dark matter, LIGO-Virgo-KAGRA, resonant mass detectors, stochastic background, event horizon, spacetime curvature, dark sector physics, astrophysical compact objects
- **Subfields:** gravitational wave astronomy, primordial black holes, high-frequency gravitational waves, quantum gravity phenomenology, cosmological dark matter
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `tabletop detector high frequency gravitational waves`
    - Moriond 07 proceedings:"Extension of the frequency-range of interferometers for the "magnetic" components of gravitational waves?"
    - First search for gravitational wave bursts with a network of detectors
    - Electromagnetic Generators and Detectors of Gravitational Waves
  - `primordial black hole merger signal detection`
    - Black Holes' Dark Dress: On the merger rate of a subdominant population of primordial black holes
    - Formation of primordial black hole binaries and their merger rates
    - Primordial Black Holes
  - `micro black hole gravitational wave background`
    - The first decade of gravitational-wave measurements of black hole spins
    - Primordial Black Holes
    - Gravitational wave hints black hole remnants as dark matter

### Battery that heals itself

- **Core question:** Can a self-healing polymer binder prevent electrode cracking and extend cycle life in lithium-ion batteries?
- **Terms:** self-healing polymer, electrode delamination, solid electrolyte interphase, lithium-ion battery, crack propagation, mechanical integrity, cathode material, anode interface, volume expansion, reversible fracture, electrolyte stability, cycle life, solid-state electrolyte, binder matrix, stress relaxation
- **Subfields:** lithium-ion battery materials, polymer chemistry, energy storage systems, electrode engineering, self-healing materials
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `self-healing polymer binder lithium battery`
    - Data-driven stochastic 3D modeling of the nanoporous binder-conductive additive phase in battery cathodes
    - A Self Healing Model Based on Polymer-Mediated Chromophore Correlations
    - Comprehensive Analysis of Thermal Dissipation in Lithium-Ion Battery Packs
  - `crack healing electrode delamination cycling`
    - In situ characterization of delamination and crack growth of a CGO-LSM multi-layer ceramic sample investigated by X-ray tomographic microscopy
    - Block structured adaptive mesh refinement and strong form elasticity approach to phase field fracture with applications to delamination, crack branching and crack deflection
    - An interface crack in 1d piezoelectric quasicrystal under antiplane mechanical loading and electric field
  - `reversible fracture solid electrolyte interphase`
    - A four parameter model for the solid-electrolyte interphase to predict battery aging during operation
    - Damage mechanisms in the dynamic fracture of nominally brittle polymers
    - Toward Unified Interphase Engineering: The Solid-Electrolyte Interphase in Batteries and Supercapacitors

### Quantum sensors for navigation

- **Core question:** How can miniaturized atom interferometers enable autonomous inertial navigation in environments where GPS signals are unavailable or jammed?
- **Terms:** atom interferometry, inertial navigation system, cold atom sensors, gravitational redshift, Sagnac effect, quantum metrology, microfabrication, vacuum chamber, laser cooling, optical lattice, gyroscopic stability, accelerometer drift, autonomous navigation, jamming resistance, quantum sensing
- **Subfields:** quantum metrology, inertial navigation systems, atom interferometry, underwater robotics, autonomous flight control
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `miniaturized atom interferometer sensors`
    - Polarimetric Light-Pulse Atom Interferometer: Two-Level Scheme
    - Mobile and remote inertial sensing with atom interferometers
    - Laser absorption spectroscopy to probe the superposition principle in atomic translational motion
  - `GPS-denied inertial navigation quantum`
    - Dual Quaternion-Based Unscented Kalman Filter with Visual Inertial Odometry for Navigation in GPS-Denied Environments
    - Quaternion-based Unscented Kalman Filter for 6-DoF Vision-based Inertial Navigation in GPS-denied Regions
    - A Simple Observer for Gyro and Accelerometer Biases in Land Navigation Systems
  - `cold atom gyroscopes submarine navigation`
    - Polarimetric Light-Pulse Atom Interferometer: Two-Level Scheme
    - Realization of cold atom gyroscope in space
    - Laser absorption spectroscopy to probe the superposition principle in atomic translational motion

### Fusion with magnets that bend

- **Core question:** How can high-temperature superconducting tapes reduce the cost and complexity of stellarator magnetic coil construction?
- **Terms:** stellarator, high-temperature superconductors, magnetic confinement, plasma current drive, toroidal field coils, neodymium magnets, disruption mitigation, superconducting tape, heliotron, spheromak, magnetostatic equilibrium, coil winding cost, plasma stability, non-inductive confinement, cryogenic engineering
- **Subfields:** stellarator physics, nuclear fusion energy, superconducting magnet technology, plasma confinement, fusion reactor design
- **Expected terms used:** 4 of 4
- **Queries and arXiv's top 3:**
  - `high-temperature superconductor stellarator coils`
    - Strain Optimization for ReBCO High-Temperature Superconducting Stellarator Coils in SIMSOPT
    - Observability of surface currents in p-wave superconductors
    - Strong-Coupling Theory of High Temperature Superconductivity
  - `cost reduction neodymium magnets fusion`
    - SGDFuse: SAM-Guided Diffusion Model for High-Fidelity Infrared and Visible Image Fusion
    - Challenges and opportunities for AI to help deliver fusion energy
    - Retrospective of the ARPA-E ALPHA fusion program
  - `non-inductive plasma confinement research`
    - Immersed boundary methods for numerical simulation of confined fluid and plasma turbulence in complex geometries: a review
    - Electron gas oscillations in plasma. Theory and applications
    - Extended temporal coarse-graining in a stratified and confined plasma under thermal fluctuations

