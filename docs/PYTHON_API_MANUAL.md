# ELF/MAGIC Python Facade API Manual

- schema: `elf-python-api-manual/v1`
- topic: `all`

## Policy
- Product-side Python is reference material, not a required dependency.
- The vendor DLL boundary is immutable product territory.
- Gates and plans are called only through elf_case_check("<case_id>", {...}); elf_case_list() lists the case IDs. The former per-case tool names are no longer registered.
- The public facade may add typed schemas, deck builders, validators, routers, and result contracts.
- The public MCP server may execute an installed product DLL through its fixed Python ctypes workflow; it never bundles DLLs or publishes raw product-run outputs.

## Objects
- `MotorSpec`: Describe a motor before choosing a deck or run backend.
  fields: `motor_type`, `pole_pairs`, `stator_slots`, `rotor_topology`, `airgap_m`, `stack_length_m`, `materials`, `windings`, `studies`
  LLM rule: Fill this from the user's prompt first; do not start with a raw .mai edit.
- `DeckBundle`: Carry selected or generated .mai/.meg input data plus public quality labels.
  fields: `case_id`, `mai_text`, `meg_text`, `source_public_deck_paths`, `validation_label`, `requested_observables`
  LLM rule: Always pair .mai and .meg before proposing a local run.
- `RunRequest`: Contract sent to a user-local backend that can access the installed product.
  fields: `goal`, `run_mode`, `deck`, `requested_observables`, `timeout_seconds`, `keep_outputs`, `privacy_policy`
  LLM rule: Set requested_observables explicitly; they drive parsing and validation.
- `RunResult`: Normalized result returned by a local/private backend.
  fields: `case_id`, `status`, `generated_files`, `parsed_observables`, `warnings`, `validation_labels`
  LLM rule: Report status and warnings before interpreting physics.
- `RunResultParser`: Normalize local RunResult JSON or key-value text into parsed observables.
  fields: `case_id`, `status`, `parsed_observables`, `warnings`, `validation_labels`
  LLM rule: Never rank or validate raw text directly; normalize it first.
- `RunResultPathParser`: Scan user-local result files or directories and normalize observables without returning raw output text.
  fields: `source_label`, `files_scanned`, `parsed_results`, `combined_observables`, `warnings`
  LLM rule: Use for completed local runs; only file basenames and normalized values may leave the parser.

## LLM Call Order
1. `elf_python_api_manual("quickstart")`
   reason: Load API policy, object names, and the preferred call order.
4. `elf_python_api_schema("<motor_type>")`
   reason: Get the MotorSpec template and enum vocabulary.
8. `elf_case_check("meg_generation_plan", {"goal": "<geometry goal>", "dimension": "2d|3d|auto"})`
   reason: Choose Cubit, Netgen 2D, or constrained LLM 2D template path.
9. `elf_python_2d_motor_template("<motor_type>")`
   reason: Only for simple 2D drafting before deterministic remeshing.
10. `elf_python_deck_lint(mai_path="<public .mai>", requested_observables="flux_linkage,torque")`
   reason: Verify SOL/output markers before handing off to a local runner.
28. `elf_python_run_contract("<goal>", motor_type="<motor_type>", source_public_deck_path="<public .mai>")`
   reason: Prepare a backend-neutral RunRequest contract.
28a. `elf_product_detect()`
   reason: Discover the supported installed product DLL without loading it or accepting an arbitrary binary path.
28b. `elf_product_case_check(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel")`
   reason: Validate the local .mai/.meg pair, fixed DLL mapping, workflow, and writable work directory before native execution.
28c. `elf_product_run(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel", confirm_product_execution=True)`
   reason: Execute the allow-listed product API through the isolated Python ctypes worker after explicit confirmation.
29. `elf_python_motor_observable_contract(motor_type="<motor_type>", study="<study>")`
   reason: Tell the parser and LLM which output markers, keys, and validation checks apply.
30. `elf_python_run_result_parse(payload="<local RunResult JSON or key-value text>", requested_observables="torque,loss_proxy")`
   reason: Normalize local/private results into public-safe parsed observables.
30a. `elf_python_run_result_parse_path(run_path="<local run directory>", requested_observables="torque,loss_proxy")`
   reason: Normalize completed local result files while withholding raw paths and raw output text.
38. `elf_sample_decks_validation_matrix(quantity="motor")`
   reason: Attach public validation labels and independent check expectations.

## Deck Lint Rules
- MAGIC motor decks should contain USE MAGIC, PRE, primary SOL MOME or MOMC, and DMEG.
- Flux linkage, back-EMF, and Ld/Lq requests should map to SOL FIXA plus FLUM.
- Field probes should map to SOL FIEL.
- Force or torque should map to FORC, FORT, FIXB, or a documented FLUM/co-energy route.
- AC or eddy-current loss proxies should map to OHM2, FREQ, or SOL MOMC markers.

## MEG Generation Rules
- Use IEmesh as the standard ELF route: compile a .mei script with elf_iemesh_compile.
- Cubit mesh export is supported via cubit_to_meg for existing first-order Cubit meshes.
- Use Netgen 2D for deterministic motor cross-sections and polygonal regions.
- Use constrained LLM 2D templates only as drafts before deterministic remeshing.
- A .meg path is not publish-quality until geometry lint, .mai/.meg pairing, observable lint, and physics checks pass.

## Local Backend Rules
- The public server can discover, validate, and execute a supported installed product DLL through its fixed isolated Python ctypes worker.
- Call elf_product_detect, then elf_product_case_check on a work copy, then elf_product_run with confirm_product_execution=True.
- Arbitrary DLL paths, native symbols, shell commands, and Python code are not accepted by the product runner.
- Raw outputs and numeric product-run references remain local/private unless explicitly scrubbed.
- The default MCP response reports bounded status and fresh-file metadata; native diagnostics require an explicit local troubleshooting option.

## Validation Rules
- Choose the observable before editing deck parameters.
- Choose design variables and sweep rows before preparing run contracts.
- Run deck lint before local execution.
- Use MMM quick checks for first-order sign and scale.
- Use AGE or numeric invariant checks for independent validation routing.
- Do not claim absolute agreement from a proxy-energy label.

## Examples
### SPM back-EMF sweep
- `elf_python_api_schema("spm")`
- `elf_case_check("meg_generation_plan", {"goal": "2D SPM motor cross-section", "dimension": "2d"})`
- `elf_python_deck_lint(mai_path="application/motor/pm_cosine_pickup_72/pm001/pm001.mai", requested_observables="flux_linkage,back_emf_constant")`
- `elf_python_run_contract("SPM motor back EMF sweep", motor_type="spm", source_public_deck_path="application/motor/pm_cosine_pickup_72/pm001/pm001.mai")`
- `elf_product_detect()`
- `elf_product_case_check(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel")`
- `elf_product_run(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel", confirm_product_execution=True)`
- `elf_python_run_result_parse(payload="torque_nm=0.82\nloss_w=12.5\nefficiency=0.91", case_id="cand_a")`
- `elf_python_run_result_parse_path(run_path="<local run directory>", requested_observables="torque,loss_proxy")`
- `elf_python_motor_observable_contract(motor_type="spm", study="back_emf_speed_sweep")`
### IPM torque-angle and Ld/Lq
- `elf_python_api_schema("ipm")`
- `elf_python_deck_lint(mai_path="application/motor/ipm_interior_pm_10/ipm001/ipm001.mai", requested_observables="flux_linkage,torque,ld_lq")`
- `elf_python_run_contract("IPM torque angle and Ld Lq", motor_type="ipm")`
- `elf_python_motor_observable_contract(motor_type="ipm", study="dq_inductance")`
### SynRM reluctance torque and dq axes
- `elf_python_motor_observable_contract(motor_type="synrm", study="dq_inductance")`
### Induction motor slip and efficiency map
- `elf_python_motor_observable_contract(motor_type="induction", study="induction_slip_loss")`
### Advanced motor model coverage
- `elf_python_2d_motor_template("<advanced_motor_type>")`
### 3D WPT or shielded application mesh
- `elf_case_check("meg_generation_plan", {"goal": "3D WPT shielded coils", "dimension": "3d"})`
- `elf_local_simulation_handoff("WPT shielded coupling")`
- `elf_sample_decks_validation_matrix(quantity="wpt")`
