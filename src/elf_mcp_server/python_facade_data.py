"""Static motor-type, study and design tables of the Python facade."""

from __future__ import annotations

from typing import Any


MOTOR_TYPES = (
    "spm",
    "ipm",
    "pm_assisted_synrm",
    "bldc",
    "line_start_pm",
    "induction",
    "deep_bar_induction",
    "srm",
    "synrm",
    "hysteresis",
    "wound_field_sync",
    "axial_flux_pm",
    "linear_pm",
    "stepper",
    "flux_switching_pm",
    "vernier_pm",
    "transverse_flux_pm",
    "slotless_pm",
    "claw_pole",
    "commutator_dc",
)

PM_MOTOR_TYPES = {
    "spm",
    "ipm",
    "pm_assisted_synrm",
    "bldc",
    "line_start_pm",
    "flux_switching_pm",
    "vernier_pm",
    "transverse_flux_pm",
    "slotless_pm",
    "axial_flux_pm",
    "linear_pm",
    "stepper",
}

RELUCTANCE_MOTOR_TYPES = {
    "ipm",
    "pm_assisted_synrm",
    "synrm",
    "srm",
    "flux_switching_pm",
    "vernier_pm",
}

INDUCTION_MOTOR_TYPES = {
    "induction",
    "deep_bar_induction",
    "line_start_pm",
}

STUDY_TYPES = (
    "static_flux_linkage",
    "static_torque_angle",
    "back_emf_speed_sweep",
    "dq_inductance",
    "force_gap_sweep",
    "cogging_torque",
    "induction_slip_loss",
    "ac_loss_frequency_sweep",
    "thermal_loss_export",
)

OBSERVABLES = (
    "flux_linkage",
    "back_emf_constant",
    "torque",
    "torque_ripple",
    "cogging_torque",
    "ld_lq",
    "field_probe",
    "force",
    "loss_proxy",
    "convergence_status",
)

RUN_MODES = (
    "copy_public_deck_and_run",
    "mutate_public_deck_then_run",
    "generate_new_deck_from_recipe_then_run",
    "dry_run_validate_inputs_only",
)

OBSERVABLE_MARKERS = {
    "flux_linkage": ("SOL FIXA", "FLUM"),
    "back_emf_constant": ("SOL FIXA", "FLUM"),
    "ld_lq": ("SOL FIXA", "FLUM"),
    "field_probe": ("SOL FIEL",),
    "torque": ("SOL FORC|SOL FORT|SOL FIXB|FLUM",),
    "torque_ripple": ("SOL FORC|SOL FORT|SOL FIXB|FLUM",),
    "cogging_torque": ("SOL FORC|SOL FORT|SOL FIXB|FLUM",),
    "force": ("SOL FORC|SOL FORT|SOL FIXB",),
    "loss_proxy": ("OHM2|FREQ|SOL MOMC",),
}

MOTOR_DEFAULT_OBSERVABLES = {
    "spm": ("flux_linkage", "back_emf_constant", "torque", "cogging_torque"),
    "ipm": ("flux_linkage", "torque", "ld_lq", "back_emf_constant"),
    "pm_assisted_synrm": ("flux_linkage", "torque", "ld_lq", "back_emf_constant"),
    "bldc": ("back_emf_constant", "torque", "torque_ripple", "cogging_torque"),
    "line_start_pm": ("flux_linkage", "loss_proxy", "torque", "back_emf_constant"),
    "induction": ("flux_linkage", "loss_proxy", "torque"),
    "deep_bar_induction": ("flux_linkage", "loss_proxy", "torque"),
    "srm": ("flux_linkage", "torque", "ld_lq"),
    "synrm": ("flux_linkage", "torque", "ld_lq"),
    "hysteresis": ("torque", "loss_proxy", "field_probe"),
    "wound_field_sync": ("flux_linkage", "torque", "field_probe"),
    "axial_flux_pm": ("flux_linkage", "back_emf_constant", "torque"),
    "linear_pm": ("force", "flux_linkage", "field_probe"),
    "stepper": ("cogging_torque", "torque", "flux_linkage"),
    "flux_switching_pm": ("flux_linkage", "back_emf_constant", "torque", "torque_ripple"),
    "vernier_pm": ("flux_linkage", "back_emf_constant", "torque", "torque_ripple"),
    "transverse_flux_pm": ("flux_linkage", "back_emf_constant", "torque", "field_probe"),
    "slotless_pm": ("flux_linkage", "back_emf_constant", "torque", "field_probe"),
    "claw_pole": ("flux_linkage", "torque", "field_probe", "loss_proxy"),
    "commutator_dc": ("torque", "loss_proxy", "field_probe", "convergence_status"),
}

MOTOR_DESIGN_VARIABLES: dict[str, tuple[dict[str, Any], ...]] = {
    "spm": (
        {"name": "magnet_arc_fraction", "unit": "1", "default": 0.75, "range": (0.55, 0.90), "affects": ("back_emf_constant", "cogging_torque", "torque_ripple")},
        {"name": "magnet_thickness_m", "unit": "m", "default": 0.003, "range": (0.0015, 0.006), "affects": ("flux_linkage", "back_emf_constant", "magnet_volume")},
        {"name": "airgap_m", "unit": "m", "default": 0.001, "range": (0.0006, 0.0018), "affects": ("torque", "cogging_torque", "manufacturability")},
        {"name": "turns_per_phase", "unit": "turn", "default": 50.0, "range": (20.0, 90.0), "affects": ("back_emf_constant", "copper_loss_proxy")},
        {"name": "skew_fraction", "unit": "slot_pitch", "default": 0.0, "range": (0.0, 1.0), "affects": ("cogging_torque", "torque_ripple", "average_torque")},
    ),
    "ipm": (
        {"name": "magnet_v_angle_deg", "unit": "deg", "default": 120.0, "range": (90.0, 150.0), "affects": ("ld_lq", "reluctance_torque", "bridge_stress_proxy")},
        {"name": "bridge_thickness_m", "unit": "m", "default": 0.0012, "range": (0.0006, 0.0025), "affects": ("leakage_flux", "mechanical_margin_proxy")},
        {"name": "barrier_depth_fraction", "unit": "1", "default": 0.45, "range": (0.25, 0.70), "affects": ("ld_lq", "torque_ripple")},
        {"name": "current_angle_deg", "unit": "deg_e", "default": 35.0, "range": (0.0, 70.0), "affects": ("torque", "mtpa", "field_weakening")},
        {"name": "turns_per_phase", "unit": "turn", "default": 50.0, "range": (20.0, 90.0), "affects": ("flux_linkage", "back_emf_constant")},
    ),
    "pm_assisted_synrm": (
        {"name": "barrier_count", "unit": "count", "default": 3, "range": (1, 5), "affects": ("ld_lq", "reluctance_torque")},
        {"name": "assist_magnet_volume_fraction", "unit": "1", "default": 0.18, "range": (0.02, 0.35), "affects": ("back_emf_constant", "demag_margin", "material_reduction")},
        {"name": "barrier_arc_fraction", "unit": "1", "default": 0.55, "range": (0.25, 0.85), "affects": ("saliency", "torque_ripple")},
        {"name": "current_angle_deg", "unit": "deg_e", "default": 50.0, "range": (0.0, 85.0), "affects": ("mtpa", "field_weakening")},
    ),
    "bldc": (
        {"name": "magnet_arc_fraction", "unit": "1", "default": 0.80, "range": (0.55, 0.95), "affects": ("trapezoidal_back_emf", "cogging_torque")},
        {"name": "commutation_advance_deg", "unit": "deg_e", "default": 0.0, "range": (-20.0, 30.0), "affects": ("six_step_torque", "torque_ripple")},
        {"name": "phase_conduction_deg", "unit": "deg_e", "default": 120.0, "range": (90.0, 150.0), "affects": ("torque", "copper_loss_proxy")},
        {"name": "skew_fraction", "unit": "slot_pitch", "default": 0.0, "range": (0.0, 1.0), "affects": ("cogging_torque", "torque_ripple")},
    ),
    "line_start_pm": (
        {"name": "cage_bar_depth_m", "unit": "m", "default": 0.006, "range": (0.002, 0.014), "affects": ("starting_torque", "rotor_loss_proxy")},
        {"name": "pm_flux_fraction", "unit": "1", "default": 0.45, "range": (0.10, 0.80), "affects": ("pull_in_torque", "back_emf_constant")},
        {"name": "synchronizing_torque_angle_deg", "unit": "deg_e", "default": 25.0, "range": (5.0, 60.0), "affects": ("pull_in_margin", "torque_ripple")},
        {"name": "slip_hz", "unit": "Hz", "default": 5.0, "range": (0.5, 25.0), "affects": ("acceleration", "cage_loss_proxy")},
    ),
    "induction": (
        {"name": "slip_hz", "unit": "Hz", "default": 5.0, "range": (0.5, 20.0), "affects": ("torque", "rotor_loss_proxy")},
        {"name": "rotor_bar_depth_m", "unit": "m", "default": 0.008, "range": (0.003, 0.018), "affects": ("starting_torque", "skin_effect_proxy")},
        {"name": "bar_conductivity_scale", "unit": "1", "default": 1.0, "range": (0.4, 1.4), "affects": ("rotor_loss_proxy", "pullout_torque")},
        {"name": "stator_current_a_peak", "unit": "A", "default": 10.0, "range": (2.0, 30.0), "affects": ("torque", "copper_loss_proxy")},
        {"name": "frequency_hz", "unit": "Hz", "default": 50.0, "range": (10.0, 400.0), "affects": ("skin_effect_proxy", "loss_proxy")},
    ),
    "deep_bar_induction": (
        {"name": "outer_bar_depth_m", "unit": "m", "default": 0.004, "range": (0.0015, 0.010), "affects": ("starting_torque", "skin_effect_proxy")},
        {"name": "inner_bar_depth_m", "unit": "m", "default": 0.012, "range": (0.004, 0.030), "affects": ("rated_efficiency", "rotor_loss_proxy")},
        {"name": "bar_neck_width_fraction", "unit": "1", "default": 0.35, "range": (0.15, 0.70), "affects": ("leakage_reactance", "breakdown_torque")},
        {"name": "slip_hz", "unit": "Hz", "default": 7.5, "range": (0.5, 35.0), "affects": ("torque", "rotor_loss_proxy")},
    ),
    "srm": (
        {"name": "turn_on_deg", "unit": "deg_e", "default": -10.0, "range": (-30.0, 5.0), "affects": ("average_torque", "torque_ripple")},
        {"name": "turn_off_deg", "unit": "deg_e", "default": 25.0, "range": (5.0, 50.0), "affects": ("average_torque", "negative_torque")},
        {"name": "rotor_pole_arc_fraction", "unit": "1", "default": 0.45, "range": (0.25, 0.70), "affects": ("aligned_inductance", "torque_ripple")},
        {"name": "airgap_m", "unit": "m", "default": 0.001, "range": (0.0005, 0.002), "affects": ("aligned_inductance", "force_margin")},
    ),
    "synrm": (
        {"name": "barrier_count", "unit": "count", "default": 3, "range": (1, 5), "affects": ("ld_lq", "torque_ripple")},
        {"name": "barrier_arc_fraction", "unit": "1", "default": 0.55, "range": (0.25, 0.80), "affects": ("ld_lq", "mechanical_margin_proxy")},
        {"name": "current_angle_deg", "unit": "deg_e", "default": 45.0, "range": (10.0, 80.0), "affects": ("reluctance_torque", "mtpa")},
        {"name": "airgap_m", "unit": "m", "default": 0.001, "range": (0.0006, 0.0018), "affects": ("torque", "power_factor_proxy")},
    ),
    "hysteresis": (
        {"name": "frequency_hz", "unit": "Hz", "default": 50.0, "range": (5.0, 400.0), "affects": ("loss_proxy", "synchronous_torque_proxy")},
        {"name": "hysteresis_loss_tangent", "unit": "1", "default": 0.08, "range": (0.01, 0.25), "affects": ("loss_proxy", "torque")},
        {"name": "rotor_shell_thickness_m", "unit": "m", "default": 0.003, "range": (0.001, 0.010), "affects": ("loss_proxy", "thermal_margin_proxy")},
        {"name": "airgap_m", "unit": "m", "default": 0.001, "range": (0.0006, 0.002), "affects": ("field_probe", "torque")},
    ),
    "wound_field_sync": (
        {"name": "field_current_a", "unit": "A", "default": 2.0, "range": (0.0, 12.0), "affects": ("flux_linkage", "voltage_regulation")},
        {"name": "field_turns", "unit": "turn", "default": 80.0, "range": (20.0, 200.0), "affects": ("field_loss_proxy", "thermal")},
        {"name": "salient_pole_arc_fraction", "unit": "1", "default": 0.55, "range": (0.25, 0.85), "affects": ("torque", "airgap_harmonics")},
        {"name": "damper_bar_conductivity_scale", "unit": "1", "default": 1.0, "range": (0.2, 1.5), "affects": ("transient_damping", "loss_proxy")},
    ),
    "axial_flux_pm": (
        {"name": "magnet_arc_fraction", "unit": "1", "default": 0.75, "range": (0.50, 0.95), "affects": ("back_emf_constant", "cogging_torque")},
        {"name": "airgap_m", "unit": "m", "default": 0.0012, "range": (0.0005, 0.003), "affects": ("torque", "manufacturing")},
        {"name": "disc_radius_ratio", "unit": "1", "default": 0.55, "range": (0.25, 0.85), "affects": ("torque_density", "mass")},
        {"name": "magnet_thickness_m", "unit": "m", "default": 0.004, "range": (0.0015, 0.010), "affects": ("flux_linkage", "demag_margin")},
    ),
    "linear_pm": (
        {"name": "pole_pitch_m", "unit": "m", "default": 0.024, "range": (0.006, 0.080), "affects": ("force", "back_emf_constant")},
        {"name": "magnet_height_m", "unit": "m", "default": 0.004, "range": (0.001, 0.012), "affects": ("flux_linkage", "normal_force")},
        {"name": "translator_gap_m", "unit": "m", "default": 0.001, "range": (0.0004, 0.003), "affects": ("force", "manufacturing")},
        {"name": "coil_pitch_fraction", "unit": "1", "default": 0.85, "range": (0.45, 1.0), "affects": ("force_ripple", "copper_loss_proxy")},
    ),
    "stepper": (
        {"name": "tooth_count", "unit": "count", "default": 50, "range": (12, 200), "affects": ("step_angle", "detent_torque")},
        {"name": "pm_flux_scale", "unit": "1", "default": 1.0, "range": (0.3, 1.5), "affects": ("holding_torque", "demag_margin")},
        {"name": "tooth_pitch_fraction", "unit": "1", "default": 0.50, "range": (0.25, 0.75), "affects": ("torque_ripple", "detent")},
        {"name": "phase_current_a_peak", "unit": "A", "default": 2.0, "range": (0.1, 15.0), "affects": ("holding_torque", "copper_loss_proxy")},
    ),
    "flux_switching_pm": (
        {"name": "stator_pm_arc_fraction", "unit": "1", "default": 0.45, "range": (0.20, 0.70), "affects": ("flux_linkage", "torque_ripple")},
        {"name": "rotor_pole_arc_fraction", "unit": "1", "default": 0.50, "range": (0.25, 0.75), "affects": ("switching_flux", "cogging_torque")},
        {"name": "slot_opening_fraction", "unit": "1", "default": 0.22, "range": (0.05, 0.45), "affects": ("leakage_flux", "manufacturability")},
        {"name": "current_advance_deg", "unit": "deg_e", "default": 15.0, "range": (-20.0, 60.0), "affects": ("torque", "mtpa")},
    ),
    "vernier_pm": (
        {"name": "modulation_pole_count", "unit": "count", "default": 18, "range": (6, 72), "affects": ("gear_ratio", "torque_density")},
        {"name": "pm_pole_pair_count", "unit": "count", "default": 10, "range": (2, 40), "affects": ("flux_modulation", "back_emf_constant")},
        {"name": "modulation_tooth_width_fraction", "unit": "1", "default": 0.45, "range": (0.20, 0.75), "affects": ("airgap_harmonics", "torque_ripple")},
        {"name": "magnet_arc_fraction", "unit": "1", "default": 0.75, "range": (0.45, 0.95), "affects": ("torque", "cogging_torque")},
    ),
    "transverse_flux_pm": (
        {"name": "module_count", "unit": "count", "default": 3, "range": (1, 12), "affects": ("torque_density", "3d_flux_path")},
        {"name": "claw_tooth_overlap_fraction", "unit": "1", "default": 0.55, "range": (0.20, 0.85), "affects": ("leakage_flux", "torque")},
        {"name": "magnet_thickness_m", "unit": "m", "default": 0.004, "range": (0.0015, 0.010), "affects": ("flux_linkage", "demag_margin")},
        {"name": "axial_gap_m", "unit": "m", "default": 0.001, "range": (0.0005, 0.003), "affects": ("torque", "manufacturing")},
    ),
    "slotless_pm": (
        {"name": "airgap_m", "unit": "m", "default": 0.002, "range": (0.0008, 0.006), "affects": ("torque", "cogging_torque")},
        {"name": "coil_span_fraction", "unit": "1", "default": 0.80, "range": (0.45, 0.98), "affects": ("winding_factor", "copper_loss_proxy")},
        {"name": "magnet_arc_fraction", "unit": "1", "default": 0.85, "range": (0.55, 0.98), "affects": ("back_emf_constant", "ripple")},
        {"name": "support_tube_thickness_m", "unit": "m", "default": 0.001, "range": (0.0002, 0.003), "affects": ("thermal", "mechanical_gap")},
    ),
    "claw_pole": (
        {"name": "field_current_a", "unit": "A", "default": 2.0, "range": (0.0, 10.0), "affects": ("flux_linkage", "voltage_regulation")},
        {"name": "claw_overlap_fraction", "unit": "1", "default": 0.55, "range": (0.25, 0.85), "affects": ("leakage_flux", "torque_ripple")},
        {"name": "pole_tip_taper_fraction", "unit": "1", "default": 0.25, "range": (0.0, 0.60), "affects": ("airgap_harmonics", "noise")},
        {"name": "rotor_field_turns", "unit": "turn", "default": 80.0, "range": (20.0, 200.0), "affects": ("field_loss_proxy", "thermal")},
    ),
    "commutator_dc": (
        {"name": "brush_advance_deg", "unit": "deg_e", "default": 0.0, "range": (-20.0, 30.0), "affects": ("commutation", "torque_ripple")},
        {"name": "series_field_turns", "unit": "turn", "default": 40.0, "range": (5.0, 120.0), "affects": ("starting_torque", "field_loss_proxy")},
        {"name": "armature_current_a", "unit": "A", "default": 10.0, "range": (0.5, 80.0), "affects": ("torque", "copper_loss_proxy")},
        {"name": "supply_mode_ac_fraction", "unit": "1", "default": 0.0, "range": (0.0, 1.0), "affects": ("universal_motor_loss", "reactive_voltage_drop")},
    ),
}

MOTOR_DESIGN_OBJECTIVES = {
    "torque_density": {
        "primary_observables": ("torque", "flux_linkage"),
        "secondary_observables": ("torque_ripple", "loss_proxy"),
        "acceptance": "positive torque trend with bounded ripple and no convergence warnings",
    },
    "back_emf_target": {
        "primary_observables": ("back_emf_constant", "flux_linkage"),
        "secondary_observables": ("cogging_torque", "torque_ripple"),
        "acceptance": "target back-EMF within tolerance while keeping cogging/ripple labels acceptable",
    },
    "efficiency_map": {
        "primary_observables": ("torque", "loss_proxy"),
        "secondary_observables": ("field_probe", "convergence_status"),
        "acceptance": "loss trend is monotone/plausible over current, speed, frequency, or slip sweeps",
    },
    "ripple_reduction": {
        "primary_observables": ("torque_ripple", "cogging_torque"),
        "secondary_observables": ("torque", "flux_linkage"),
        "acceptance": "ripple decreases without unacceptable average torque loss",
    },
    "material_reduction": {
        "primary_observables": ("torque", "back_emf_constant"),
        "secondary_observables": ("flux_linkage", "field_probe"),
        "acceptance": "magnet or copper reduction keeps target observable above threshold",
    },
}

TARGET_MARKET_PROFILES: dict[str, dict[str, Any]] = {
    "robot_drone": {
        "display": "Robotics / drone drive motor",
        "default_motor_type": "spm",
        "default_rotor_topology": "outer_rotor",
        "spec_fields": [
            "continuous_torque_nm",
            "peak_torque_nm",
            "base_speed_rpm",
            "max_speed_rpm",
            "dc_bus_v",
            "phase_current_limit_a_peak",
            "outer_diameter_mm",
            "stack_length_mm",
            "mass_limit_g",
            "cooling_mode",
            "acoustic_priority",
            "manufacturing_volume",
        ],
        "design_priorities": [
            "torque_density",
            "low_cogging",
            "low_ripple",
            "thermal_margin",
            "manufacturable_magnet_and_slot_geometry",
        ],
        "preferred_topologies": ["outer_rotor_spm", "inner_rotor_spm"],
    },
    "industrial_servo": {
        "display": "Industrial servo motor",
        "default_motor_type": "ipm",
        "default_rotor_topology": "inner_rotor",
        "spec_fields": [
            "rated_torque_nm",
            "peak_torque_nm",
            "rated_speed_rpm",
            "max_speed_rpm",
            "dc_bus_v",
            "encoder_space_mm",
            "thermal_class",
            "torque_ripple_limit_percent",
        ],
        "design_priorities": [
            "torque_density",
            "field_weakening",
            "low_ripple",
            "thermal_margin",
        ],
        "preferred_topologies": ["inner_rotor_ipm", "inner_rotor_spm"],
    },
}

DESIGN_AGENT_DELIVERABLES = [
    {
        "name": "spec_intake",
        "public": True,
        "description": "Normalized user requirements with explicit units and missing-field questions.",
    },
    {
        "name": "motor_spec",
        "public": True,
        "description": "MotorSpec plus design variables, objectives, studies, and requested observables.",
    },
    {
        "name": "geometry_template",
        "public": True,
        "description": "2D radial/slot/magnet template or 3D mesh-generation plan.",
    },
    {
        "name": "deck_bundle",
        "public": True,
        "description": "Public .mai/.meg seed or generated input-deck contract with lint status.",
    },
    {
        "name": "local_run_contract",
        "public": True,
        "description": "RunRequest contract for a user-local product backend.",
    },
    {
        "name": "normalized_result",
        "public": False,
        "description": "RunResult from a local/private backend; raw product outputs stay local.",
    },
    {
        "name": "manufacturing_handoff",
        "public": True,
        "description": "Drawing/BOM/procurement intent: material roles, dimensions, magnet/coil notes, and validation labels.",
    },
]

FEASIBILITY_LANES: list[dict[str, Any]] = [
    {
        "lane": "electromagnetic_performance",
        "question": "Does the motor meet torque, speed, voltage, flux-linkage, and efficiency targets?",
        "observables": ["torque", "back_emf_constant", "flux_linkage", "ld_lq", "loss_proxy"],
        "mcp_support": [
            "motor design plan",
            "sweep matrix",
            "observable contract",
            "local ELF/MAGIC backend contract",
            "independent AGE/MMM validation routing",
        ],
    },
    {
        "lane": "thermal_feasibility",
        "question": "Can losses and duty cycle be cooled in the requested package?",
        "observables": ["loss_proxy", "current_density_proxy", "duty_cycle", "cooling_mode"],
        "mcp_support": [
            "loss-oriented observable contract",
            "efficiency-map objective",
            "required NGSolve thermal validation after RunResult parsing",
        ],
    },
    {
        "lane": "nvh_feasibility",
        "question": "Are cogging, torque ripple, slot/pole harmonics, and magnetic force orders acceptable?",
        "observables": ["cogging_torque", "torque_ripple", "airgap_harmonics", "force_order_proxy"],
        "mcp_support": [
            "ripple-reduction objective",
            "torque-angle sweep",
            "required NGSolve harmonic/structural-acoustic validation after electromagnetic observables are parsed",
        ],
    },
    {
        "lane": "mechanical_stress_feasibility",
        "question": "Can rotor, magnet retention, bridges, sleeve, shaft, and hub survive speed and assembly loads?",
        "observables": ["max_speed_rpm", "rotor_radius", "magnet_retention_proxy", "bridge_stress_proxy"],
        "mcp_support": [
            "spec intake",
            "manufacturing handoff",
            "required NGSolve mechanical stress validation for rotor, bridge, sleeve, and magnet retention risks",
        ],
    },
    {
        "lane": "manufacturing_and_supply",
        "question": "Can materials, magnets, laminations, winding, and tolerances be procured and built in small lots?",
        "observables": ["material_role", "magnet_grade", "lamination_grade", "wire_gauge", "tolerance_stack"],
        "mcp_support": [
            "drawing/BOM/prototype handoff",
            "material variation plan",
            "public validation labels attached to design intent",
        ],
    },
]

MATERIAL_VARIATION_CATALOG: dict[str, tuple[dict[str, Any], ...]] = {
    "magnet": (
        {"name": "br_t", "unit": "T", "default": 1.2, "range": (0.9, 1.45), "affects": ("back_emf_constant", "torque", "demag_margin_proxy")},
        {"name": "recoil_mu_r", "unit": "1", "default": 1.05, "range": (1.02, 1.20), "affects": ("flux_linkage", "field_probe")},
        {"name": "temperature_coefficient_pct_per_k", "unit": "%/K", "default": -0.11, "range": (-0.15, -0.08), "affects": ("thermal_margin", "back_emf_hot")},
    ),
    "electrical_steel": (
        {"name": "bh_knee_flux_density_t", "unit": "T", "default": 1.6, "range": (1.35, 1.9), "affects": ("saturation", "torque", "loss_proxy")},
        {"name": "lamination_stack_factor", "unit": "1", "default": 0.95, "range": (0.88, 0.98), "affects": ("effective_area", "loss_proxy")},
        {"name": "core_loss_scale", "unit": "1", "default": 1.0, "range": (0.5, 2.0), "affects": ("thermal_feasibility", "efficiency_map")},
    ),
    "conductor": (
        {"name": "conductivity_scale", "unit": "1", "default": 1.0, "range": (0.55, 1.05), "affects": ("copper_loss_proxy", "thermal_margin")},
        {"name": "slot_fill_factor", "unit": "1", "default": 0.45, "range": (0.25, 0.65), "affects": ("current_density", "manufacturability")},
        {"name": "turns_per_phase", "unit": "turn", "default": 50.0, "range": (20.0, 90.0), "affects": ("back_emf_constant", "resistance_proxy")},
    ),
}

LICENSE_GOVERNANCE_TOPICS = [
    {
        "topic": "product_license_boundary",
        "rule": (
            "A user-local product license enables local backend execution. "
            "The public MCP package does not grant, sublicense, redistribute, "
            "or emulate that product license."
        ),
    },
    {
        "topic": "mcp_server_rights",
        "rule": (
            "The public MCP server license covers public code, schemas, docs, "
            "and public input-deck contracts only. It does not change the "
            "rights of product binaries, product DLLs, or private run outputs."
        ),
    },
    {
        "topic": "joint_research_governance",
        "rule": (
            "Before a feasibility or prototype business uses a licensed backend, "
            "the parties should agree who may run the backend, who owns generated "
            "design data, which logs stay private, and which scrubbed knowledge "
            "may return to public MCP docs."
        ),
    },
    {
        "topic": "customer_workflow",
        "rule": (
            "End users can provide specifications and receive drawings, decks, "
            "validation labels, and prototype handoff without directly operating "
            "the analysis software."
        ),
    },
]
