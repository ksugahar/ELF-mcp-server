"""Design, sweep, loss, efficiency-map and MEG-generation plans."""

from __future__ import annotations

from math import pi
from typing import Any, Mapping, Sequence

from .search_terms import in_english
from .python_facade_base import (
    _infer_motor_type,
)
from .python_facade_data import (
    INDUCTION_MOTOR_TYPES,
    MOTOR_DEFAULT_OBSERVABLES,
    MOTOR_DESIGN_OBJECTIVES,
    MOTOR_DESIGN_VARIABLES,
)
from .python_facade_results import (
    _safe_float,
    parse_run_result_payload,
)


def build_meg_generation_plan(
    goal: str,
    dimension: str = "auto",
    geometry_complexity: str = "auto",
) -> dict[str, Any]:
    """Plan a public-safe .meg generation path without running a mesher."""
    goal_l = in_english(goal).lower()
    dim = dimension.strip().lower() or "auto"
    complexity = geometry_complexity.strip().lower() or "auto"
    wants_3d = dim in {"3d", "solid"} or any(
        token in goal_l for token in (
            "3d",
            "axial",
            "transverse flux",
            "tfpm",
            "claw pole",
            "lundell",
            "mri",
            "wpt",
            "shield",
            "end winding",
        )
    )
    wants_simple_2d = dim in {"2d", "planar", "cross_section"} or any(
        token in goal_l for token in (
            "2d",
            "cross-section",
            "cross section",
            "spm",
            "ipm",
            "bldc",
            "srm",
            "synrm",
            "vernier",
            "slotless",
            "line-start",
            "line start",
            "deep-bar",
            "deep bar",
            "flux-switching",
            "flux switching",
            "commutator",
        )
    )
    if complexity == "high" or wants_3d:
        primary = "iemesh"
        alternatives = (["cubit_to_meg", "external_2d_mesher", "llm_2d_template"] if wants_simple_2d
                        else ["cubit_to_meg", "external_2d_mesher"])
    elif wants_simple_2d and complexity in {"low", "template", "simple"}:
        primary = "llm_2d_template"
        alternatives = ["external_2d_mesher", "iemesh", "cubit_to_meg"]
    elif wants_simple_2d:
        primary = "external_2d_mesher"
        alternatives = ["llm_2d_template", "iemesh", "cubit_to_meg"]
    else:
        primary = "external_2d_mesher"
        alternatives = ["iemesh", "cubit_to_meg", "llm_2d_template"]

    strategy_details = {
        "iemesh": {
            "strength": "the product's own mesh-script route; the default for 3D and complex geometry in this repository",
            "minimum_contract": [
                ".mei mesh script (IEmesh / mesh750.exe, `elf_build_mesh`)",
                "material and region labels",
                "element-family labels mapped to ELF/MAGIC",
                "compiled .meg plus paired .mai lint",
            ],
        },
        "cubit_to_meg": {
            "strength": "supported route for existing first-order Cubit meshes of CAD-driven or curved geometry",
            "minimum_contract": [
                "Cubit mesh (external Python that imports cubit)",
                "block ids mapped to ELF labels (elf_mcp_server.cubit_to_meg)",
                "SPACE nodesets for evaluation nodes",
                ".meg written by cubit_to_meg plus paired .mai lint",
            ],
        },
        "external_2d_mesher": {
            "strength": "deterministic 2D meshing for motor cross-sections and polygonal templates",
            "minimum_contract": [
                "2D region polygons",
                "air-gap and symmetry labels",
                "coil/magnet/core material regions",
                ".meg export plus observable lint",
            ],
        },
        "llm_2d_template": {
            "strength": "fast MCP prompt-to-geometry drafting for constrained 2D cases",
            "minimum_contract": [
                "typed 2D template schema",
                "bounded dimensions and units",
                "region overlap/gap checks",
                "deterministic remesh with a 2D mesher before validation claim",
            ],
        },
    }
    return {
        "schema_version": "elf-python-meg-generation-plan/v1",
        "goal": goal,
        "dimension": dim,
        "geometry_complexity": complexity,
        "primary_strategy": primary,
        "alternative_strategies": alternatives,
        "strategies": strategy_details,
        "validation_gates": [
            "geometry_schema_lint",
            "region_label_lint",
            "mai_meg_pair_lint",
            "observable_contract_lint",
            "mmm_sign_scale_check_for_motor_2d",
            "age_or_numeric_invariant_cross_check_before_public_validation_claim",
        ],
        "public_boundary": (
            "This plan selects a .meg generation path only. It does not run a "
            "mesher, execute ELF/MAGIC, or publish solver outputs."
        ),
    }
