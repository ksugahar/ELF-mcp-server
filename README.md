# ELF-mcp-server

[![PyPI](https://img.shields.io/pypi/v/ELF-mcp-server.svg)](https://pypi.org/project/ELF-mcp-server/)
[![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-blue.svg)](https://opensource.org/licenses/BSD-3-Clause)
[![Python: 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)

**MCP server for ELF600 electromagnetic field analysis** — file formats, solver options, element types, workflow recipes, ELF-runnable public input decks, and guarded execution of an installed product DLL for the [ELF600](https://www.science-solutions.jp/elf/) BEM-based electromagnetic analysis suite (MAGIC magnetostatic, ELFIN electrostatic, BEAM particle tracking).

Commercial users can execute MAGIC or ELFIN directly from the MCP server. The
server uses an isolated Python worker and `ctypes` with fixed DLL/function
allow-lists. Product DLLs and licenses are never bundled, and raw output files
remain in the user-selected local case directory.

## Python Client Quickstart

```bash
pip install ELF-mcp-server
```

```python
from pathlib import Path
from elf_mcp_server import ElfClient, doctor, suggest_mei_mai_example

print(doctor())  # checks ELF_PRODUCT_HOME, 64-bit Python and the solver DLLs

starter = suggest_mei_mai_example("actuator")      # a coil with an iron plunger, solves as given
res = ElfClient().run_mei_and_mai(
    starter["mei_text"], starter["mai_text"], work_dir="runs/demo", case_name="demo",
    confirm_product_execution=True,                # without this, files are written but nothing is solved
)
print(res.ok, res.error, res.outputs)              # demo.mag holds the magnetization and the field
```

See [docs/python_usage.md](docs/python_usage.md) (or read the guide sections `python_client` and `room_runner` with `elf_inspect`) for parametric sweeps, motor angle/current-phase sweeps, and time-stepping room-runner examples.

---

## Tools

Seven tools, one per step of working with the product. Read the guide first:
`elf_inspect(queries=[{"kind": "guide"}])` returns how to work, the rules that cause silent
errors, and an index of sections.

| Tool | Use |
|---|---|
| `elf_detect` | Is an ELF installation here, which solvers; no DLL is loaded. |
| `elf_inspect` | Read-only lookups, batched: guide sections, public sample decks, help and example summaries, recipes, mesh-route plans, starter decks, validation levels. |
| `elf_build_mesh` | Build `<case>.meg`: from a neutral case description (`case`), from IEmesh script text (`mei_text`), or from nodes and element blocks written directly. |
| `elf_check_case` | Before a run, without executing anything: `.mai`/`.meg` pairing, planned stages, deck lint, demagnetization step contract. |
| `elf_run_case` | Solve with the installed product in an isolated worker (explicit confirmation): `mome`, `mome_fiel`, `torque_sweep` or `static` (force and inductance). |
| `elf_read_results` | Normalized observables from a result payload or directory; `.mag` files are summarized per step, quantity and material. |
| `elf_check_contract` | Check run-result metadata against a contract; with no gate it lists all of them. |

The public sample decks are original ELF-runnable inputs: 1360 cases, 2720 input files (`.mai` and `.meg`), searched with `elf_inspect`.
Product binaries and licenses are never bundled; raw result files stay in the local case directory.
`elf_run_case` writes result files into the case directory and needs `confirm_product_execution=True`.

Typical order: `elf_detect`, `elf_inspect`, write the deck (or describe the case neutrally),
`elf_build_mesh`, `elf_check_case`, `elf_run_case`, `elf_read_results`, `elf_check_contract`.

### Changed in 4.1

The Python helpers and starters now write only cards the product accepts, and each starter was solved
with it. `MaiBuilder` starts with `SOL MOME`; `potential` (ELFIN) replaces `voltage`, and `mesh`,
`sol_step`, `ElfClient.build_mai` and `ElfClient.build_axial_motor_mai` are gone: they wrote cards the
product does not have. A failed mesh compilation keeps the earlier case, repeated material ids in a
sweep are refused, and an angle range never passes `stop_deg`.

### Moving from 3.x

4.0 replaces the 67 tools of 3.x with the seven above, requires Python 3.11 or newer and
`mcp>=2.4.0,<3`. The old names are gone, with no aliases:

| 3.x | 4.0 |
|---|---|
| `elf_product_detect` | `elf_detect` |
| `elf_product_case_check`, `elf_case_check`, `elf_python_deck_lint`, `elf_python_pm_demag_step_lint` | `elf_check_case` |
| `elf_product_run` | `elf_run_case` |
| `elf_iemesh_compile`, `elf_meg_write` | `elf_build_mesh` |
| `elf_python_run_result_parse`, `elf_python_run_result_parse_path` | `elf_read_results` |
| `elf_*_contract_gate`, `elf_contract_gate` | `elf_check_contract` (`gate=...`) |
| `elf_usage`, `elf_overview`, `elf_help_*`, `elf_examples_*`, `elf_sample_decks_*`, `elf_recipe_*`, `elf_python_*`, `elf_wiki_*`, `elf_plan_workflow`, readiness tools | `elf_inspect` (`queries=[{"kind": ...}]`) |

## Installation

```bash
pip install ELF-mcp-server
```

The current PyPI distribution name is `ELF-mcp-server`. The installed console
scripts remain lowercase: `elf-mcp-server` and `elf-mcp-policy-lint`. It requires `mcp>=2.4.0,<3`.

Verify:
```bash
elf-mcp-server --selftest
```

### Local product execution

The runner checks `ELF_PRODUCT_HOME`, then compatible legacy environment
variable names, then the standard Windows installation location. An explicit
`product_home` may also be supplied to the MCP tools. It must be an installation
root; arbitrary DLL paths, native symbols, commands, and Python code are not
accepted.

Recommended call order:

```text
elf_detect()
elf_check_case(case_directory="<work-copy>", case_name="<case>", solver="MAGIC")
elf_run_case(
    case_directory="<work-copy>",
    case_name="<case>",
    solver="MAGIC",
    workflow="mome_fiel",
    confirm_product_execution=True,
)
```

`elf_run_case` writes product result files in the supplied work directory.
Use a work copy when source inputs must remain pristine. The default response
contains status, timing, native call names, and fresh-file metadata only.
Native console text is returned only when `include_native_diagnostics=True` is
explicitly requested for local troubleshooting.

`elf_read_results` reads result files only below the folder named in `ELF_MCP_RUN_ROOT`. Set it in the
server environment before the server starts, to a folder above your work directories; relative
`run_path` values start there. Without it, pass text through `payload` or open the files yourself.

### Runs through a job queue

On a shared machine the solves can go to a job queue instead of starting directly. Set
`ELF_MCP_LAUNCHER` in the server environment to a JSON array: the command that queues another
command. The run command is appended to it. `{cores}` becomes the largest `NCPU` value of the
`.mai`, `{case_name}` the case name:

```json
["<queue program>", "submit", "--cores", "{cores}", "--name", "elf-{case_name}"]
```

The launcher must return after queueing and start the command in the folder it was called from.
`elf_run_case` then answers `status: "submitted"` with a `run_id`. Call it again with the same
`case_directory`, `case_name` and that `run_id` to get `pending` or the finished reply.
`timeout_seconds` counts from the start of the solve, not from submission. A case can have one
queued run at a time; if its job is cancelled, delete `<case>.run.pending.json`. The empty
`<case>.run.lock` and `<case>.run.pending.lock` keep two jobs of one case apart and can stay.
`{cores}` needs `NCPU` of at least 1: the public sample decks use `NCPU 0` (automatic), so set a number
in your copy first. The Python `ElfClient` always runs directly. It refuses a case that another process
is solving.

### Torque versus rotor angle

`workflow="torque_sweep"` solves a MAGIC case once per angle and returns the torque from a
closed stress surface (MCM) in the air gap. The case needs `ORI1` for the moving materials, one
`SOL MOME` step (`TIME 0`) and the MCM surface (outward normals; for a rotor in a stator a
cylinder at mid-gap; `AA(CYLSUR,...)` includes both end discs, so do not add `DISK` ends). The `.mai` is not modified; angles and currents are
set through `SET_MOV1` and `SET_AMP1`, and the force is read with `GET_FORT`.

The numbers below are the material ids of the packaged example motor (next section), which returns this
request ready to use; another deck has its own ids.

```text
elf_run_case(
    case_directory="<work-copy>", case_name="<case>", solver="MAGIC",
    workflow="torque_sweep", confirm_product_execution=True, timeout_seconds=1200,
    sweep={
        "rotor_mids": [1, 2, 3],          # materials turned about their ORI1 axis
        "stress_mids": [9],               # MCM surface materials
        "angles_deg": {"start_deg": 0, "stop_deg": 180, "step_deg": 1},   # or an explicit list, max 2000; never beyond stop_deg
        "currents": [                     # optional: amp * cos(pole_pairs*angle - phase_deg - offset_deg)
            {"mid": 6, "amp": 50, "pole_pairs": 4, "phase_deg": 270, "offset_deg": 0},
            {"mid": 7, "amp": 50, "pole_pairs": 4, "phase_deg": 270, "offset_deg": 120},
            {"mid": 8, "amp": 50, "pole_pairs": 4, "phase_deg": 270, "offset_deg": -120},
        ],
    },
)
```

The response carries a summary (mean, maximum, minimum with angles) and the torque list; the
table is also written to `<case>.torque.csv`. Torque is in the model units of the case. On an
8-pole, 12-slot test motor the result matched an independent script that called the same DLL
functions to 5e-7. It has not been compared with a reference solver.

### Force and inductance

`workflow="static"` solves a MAGIC case at one position and returns what `evaluate` asks for. The
actuator starter (`elf_inspect`, kind `starter`) returns this request ready to use:

```text
elf_run_case(
    case_directory="<work-copy>", case_name="<case>", workflow="static", confirm_product_execution=True,
    evaluate={
        "stress_mids": [4],                       # closed MCM surface in the air around the body
        "inductance": [{"mid": 2, "amp": 5.0}],   # one entry per coil: material id and test current
        # optional: "currents": [{"mid": 2, "amp": 3.0}], "flux_linkage": [{"mid": 2}]
    },
)
```

The reply holds `static.force` (N, and N m about the origin) and `static.inductance` (matrix in H with
the mutual terms; the flux of magnets is subtracted). `currents` also biases the coils that are not listed
under `inductance`. For a coil whose section is divided into equal parallel elements add `"sections": n`; a
wrong number is refused. `elf_check_case` takes the same `evaluate` and checks it without running. `surface_check` warns when the surface is open,
counted twice or facing inward. With nonlinear iron the inductance holds for the test current given.
Move the surface a little away from the body and compare: a force that changes needs a finer mesh.

### Neutral case description

`elf_mcp_server.case_ir` defines a small JSON description of a case by physical intent: parts with
a role (iron, magnet, coil, stress surface) and a material, magnet directions, coil phases and turns,
which parts move, the three-phase excitation and a torque sweep. `elf_mcp_server.case_writers`
turns it into `.mei` and `.mai` text and returns the matching `sweep` request for
`elf_run_case(workflow="torque_sweep")`:

```python
from elf_mcp_server.case_ir import example_case   # load_case(text) reads your own JSON
from elf_mcp_server.case_writers import build_case_files, write_case

case = example_case()                      # the packaged 8-pole 12-slot motor
files = build_case_files(case)             # files.mei, files.mai, files.mids, files.sweep
write_case(case, "runs/motor", "motor")    # compiles the mesh with IEmesh and writes motor.mai
```

The module uses the standard library only and imports no other MCP package, so ELF-mcp stays a
stand-alone distribution. The example 8-pole 12-slot motor built this way gave the same torque as
the hand-written `.mei`/`.mai` pair at eight rotor angles (largest difference 5e-7). Coil sections
are written with `COI1 ... 8 8`; `1 1` changed the torque by up to 0.75 %.

---

## Usage

### Claude Code

```bash
claude mcp add elf "C:/Program Files/Python312/Scripts/elf-mcp-server.exe"
```

(Adjust path for your Python install. On Linux/macOS, the script is typically `~/.local/bin/elf-mcp-server` or similar.)

### Cursor / Other MCP clients

Add to your MCP config:
```json
{
  "mcpServers": {
    "elf": {
      "command": "elf-mcp-server",
      "env": {
        "ELF_PRODUCT_HOME": "C:/path/to/ELF",
        "ELF_MCP_RUN_ROOT": "C:/path/to/your/runs"
      }
    }
  }
}
```

### Self-test

```bash
elf-mcp-server --selftest
```
Lists the tools and runs read-only lookups; no product is loaded.

---

## What is ELF600?

ELF600 is a commercial BEM (Boundary Element Method) electromagnetic analysis suite distributed by Science Solutions International Laboratory ([https://www.science-solutions.jp/elf/](https://www.science-solutions.jp/elf/)).

| Module | Purpose |
|--------|---------|
| **MAGIC** | Magnetostatic field (static, transient, AC). Eddy current via MAB/MAT/MBB. |
| **ELFIN** | Electrostatic field analysis (D-E curves) |
| **BEAM** | Charged particle beam tracking |

Workflow:
```
.mei (mesh script) --> IEmesh --> .meg (compiled mesh)
.mai (analysis) + .meg --> MAGIC/ELFIN/BEAM --> .mag/.mao results
```

---

## Why this server?

LLM coding agents authoring ELF input files (`.mai`/`.mei`) need access to:
- The ~60k character ELF reference manual content,
- Element naming conventions (T/K/R symmetry × element family),
- SOL block recipes (MOME / MOMC / FIEL / FORC / NONL),
- Frequency-sweep AC analysis structure,
- Common error code interpretation,

without polluting context with the entire vendor PDF. This MCP server returns just the relevant topical chunk on demand.

---

## License

BSD-3-Clause. See [LICENSE](./LICENSE) and
[THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

ELF600 itself is a commercial product of Science Solutions International Laboratory and is not redistributed by this package.

---

## Author

Kengo Sugahara, Kindai University ([ksugahar@ele.kindai.ac.jp](mailto:ksugahar@ele.kindai.ac.jp))
