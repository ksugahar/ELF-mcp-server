# ELF/MAGIC Python Interface Design

- schema: `elf-python-interface-design/v1`
- topic: `overview`
- boundary: Public package scope: API design, schemas, prompt routing, deck-builder contracts, validation gates, and guarded local ctypes execution. The package may call an installed product DLL through a fixed API, but must not bundle product binaries, expose raw solver output, or publish private validation provenance.

## Implementation Policy
- `product_python_is_reference_not_required`: The existing product-side Python implementation is useful as a reference, but the public facade does not have to depend on it or mirror its surface if a clearer API is needed for MCP users.
- `vendor_dll_is_immutable_boundary`: The ELF/MAGIC DLL boundary is owned by the product vendor and is not modified by this project. Public work wraps, discovers, and orchestrates it from the outside.
- `public_api_may_expand_above_product_python`: If the current Python implementation is insufficient as an API collection, the MCP server and public Python facade may add typed schemas, deck builders, validators, routers, and result contracts as public code.

## Layered Architecture
- `elfmagic-python public facade`: A small, typed Python package that turns user intent into stable data models and public input-deck text. It can be published without product binaries and without requiring the product-side Python implementation, because the backend is discovered at runtime on the user's machine.
  artifacts: `MotorSpec / MaterialSpec / WindingSpec / StudySpec dataclasses`, `DeckBundle containing .mai text, .meg text or reference, and metadata`, `ObservableRequest for flux linkage, torque, force, field, loss, and status`, `RunResultParser and RunResultPathParser`, `RunRequest / RunResult JSON-compatible contracts`
- `backend adapter protocol`: A fixed interface for a user-local product installation. The public package discovers supported product roots and calls only allow-listed DLL names and symbols through an isolated Python ctypes worker. Dry-run validation remains available separately.
  artifacts: `discover() returns version/capability metadata without hard-coded paths`, `validate_inputs(bundle) checks .mai/.meg pairing and requested observables`, `run(request) executes only in a user-local environment`, `parse_result(run_directory) returns RunResult with normalized observables`, `parse_result_files(run_directory) scans JSON/CSV/text result files and returns normalized observables only`
- `MCP orchestration`: The MCP server routes natural-language goals to sample-deck families, Python schemas, validation expectations, and a local runner contract. Its guarded product tools execute fixed MOME/FIEL workflows through an isolated Python ctypes worker; open validation work remains separate.
  artifacts: `elf_product_detect() / elf_product_case_check(...) / elf_product_run(...) ctypes workflow`, `elf_python_interface_design(topic)`, `elf_local_simulation_handoff(goal)`, `elf_sample_decks_validation_matrix(quantity)`
- `independent validation bridge`: Use public-safe validation labels and independent open validation targets to decide whether a result is plausible before iterating design changes.
  artifacts: `observable contract checks`, `physics quantity labels`, `AGE validation targets`, `public sample quality labels`

## Motor API Vocabulary
- `MotorSpec`
  required: `motor_type`, `pole_pairs`, `stator_slots`, `rotor_topology`, `airgap_m`, `stack_length_m`, `materials`, `windings`, `studies`
  motor_type_values: `spm`, `ipm`, `pm_assisted_synrm`, `bldc`, `line_start_pm`, `induction`, `deep_bar_induction`, `srm`, `synrm`, `hysteresis`, `wound_field_sync`, `axial_flux_pm`, `linear_pm`, `stepper`, `flux_switching_pm`, `vernier_pm`, `transverse_flux_pm`, `slotless_pm`, `claw_pole`, `commutator_dc`
- `StudySpec`
  values: `static_flux_linkage`, `static_torque_angle`, `back_emf_speed_sweep`, `dq_inductance`, `cogging_torque`, `induction_slip_loss`, `ac_loss_frequency_sweep`, `thermal_loss_export`
- `ObservableRequest`
  values: `flux_linkage`, `back_emf_constant`, `torque`, `torque_ripple`, `cogging_torque`, `ld_lq`, `field_probe`, `loss_proxy`, `convergence_status`
- `RunResultParser`
  required: `case_id`, `status`, `parsed_observables`, `warnings`, `validation_labels`
- `RunResultPathParser`
  required: `source_label`, `files_scanned`, `parsed_results`, `combined_observables`, `warnings`

## Backend Protocol
- purpose: A fixed interface for a user-local product installation. The public package discovers supported product roots and calls only allow-listed DLL names and symbols through an isolated Python ctypes worker. Dry-run validation remains available separately.
- calls: `discover() returns version/capability metadata without hard-coded paths`, `validate_inputs(bundle) checks .mai/.meg pairing and requested observables`, `run(request) executes only in a user-local environment`, `parse_result(run_directory) returns RunResult with normalized observables`, `parse_result_files(run_directory) scans JSON/CSV/text result files and returns normalized observables only`

## Deck Generation Contract
- inputs: `MotorSpec or ApplicationSpec`, `StudySpec`, `ObservableRequest list`, `source public sample deck path`, `parameter overrides`
- outputs: `DeckBundle.mai_text`, `DeckBundle.meg_text or meg_path`, `DeckBundle.metadata`, `DeckBundle.validation_label`
- rule: Deck generation may create or mutate input decks. Product execution and raw result files remain outside the public MCP package.

## MEG Generation Strategies
- `iemesh`: Default route in this repository: write a `.mei` mesh script and compile it with IEmesh/mesh750 (`elf_iemesh_compile`) to `.meg`. The public API records the choice and checks the `.mai/.meg` pair, but does not start GUI sessions or bundle proprietary outputs.
  best for: `3D product-like geometry`, `curved solids described in the IEmesh script language`, `repeatable mesh scripts that stay inside the product tool chain`
- `cubit_to_meg`: Supported route: an external Python that imports Cubit's `cubit` module writes `.meg` through `elf_mcp_server.cubit_to_meg`. The Cubit mesh-export package itself no longer writes `.meg`.
  best for: `first-order Cubit meshes of CAD-driven or curved geometry`, `meshes that already exist as a Cubit session`
- `netgen_2d`: Use a deterministic 2D geometry/mesh pipeline, then emit `.meg` through the public deck-bundle contract.
  best for: `2D motor cross-sections`, `polygonal coils and magnets`, `quick air-gap studies`, `LLM-authored geometry that needs deterministic remeshing`
- `llm_2d_template`: Allow an LLM to draft constrained 2D geometry only inside a typed schema. The generated `.meg` path must pass syntax lint, geometry sanity checks, and independent physics trend checks before being advertised as validated.
  best for: `simple 2D educational decks`, `parametric slot/magnet/coil templates`, `rapid MCP prompt-to-deck prototyping`

## Validation Gates
- `schema_lint` (public): required fields are present, units are explicit, observable names match the parser contract, no product path is embedded
- `deck_contract_lint` (public): .mai and .meg are paired, SOL blocks match requested studies, FLUM/FIEL/FORC/FORT/FIXB requests match requested observables, quality label is carried forward
- `local_product_smoke` (user-local/private): backend is discoverable, dry-run input validation succeeds, solver return status is captured, raw outputs stay local unless explicitly scrubbed
- `independent_physics_cross_check` (public route plus local/private numeric result): AGE target is selected for the motor family, trend checks pass for current, angle, frequency, or slip sweep, deviation is reported as a quality label, not hidden

## Recommended MCP Calls
- `elf_python_interface_design("motor_api")`
- `elf_local_simulation_handoff("IPM torque angle sweep")`
- `elf_sample_decks_validation_matrix(quantity="motor")`

## Vendor Proposal
- `stable runtime discovery`: A Python interface becomes much easier to support if the product can report version, installed modules, license state, and supported entry points through a stable call.
- `thin official DLL boundary, rich open Python facade`: The vendor can keep product implementation and binaries closed while the community-facing Python layer improves ergonomics, typing, MCP routing, and examples.
- `machine-readable run status and result index`: Agents need structured status, generated-file manifests, warnings, and observable names to avoid scraping logs or overclaiming results.
- `small conformance deck set`: A fixed public-safe set of input-only decks plus expected observable names lets Python adapters test compatibility without exposing private benchmark numbers.

## Roadmap
- `P0 design contract` [complete]: public API/layer design in MCP, motor schema and observable vocabulary, backend adapter protocol, validation gate list
- `P1 public facade skeleton` [complete]: standalone dataclasses and JSON schema export, deck bundle builder interface, dry-run lints over public .mai/.meg decks, no product binary dependency
- `P2 user-local backend adapter` [complete/user-local]: runtime discovery without loading arbitrary binary paths, isolated Python ctypes execution with explicit confirmation, bounded result metadata plus normalized-observable parsers, private validation logs outside the public package
- `P3 motor integrated workflow` [available]: SPM/IPM/PMa-SynRM/BLDC/line-start PM/deep-bar IM/flux-switching/Vernier/transverse-flux/slotless/claw-pole/commutator routing, AGE validation target selection, trend labels from local results, MCP prompt-to-runner orchestration
