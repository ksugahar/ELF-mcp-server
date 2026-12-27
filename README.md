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
from elf_mcp_server import ElfClient, doctor

print(doctor())  # Verify ELF_PRODUCT_HOME, 64-bit Python, and MAGIC/ELFIN DLLs

client = ElfClient(solver="MAGIC")
client.compile_iemesh("MODEL MAGIC T\nNB(NAME,MMB,1)\nAA(O,0,0,0)\nAA(BLOCK,1,1,1,4,4,4)\nSPACE\nSTOP\n", work_dir="runs/demo", case_name="demo")
res = client.run_mai("USE  MAGIC  3.50\nPRE\n  FILE  MESH  demo.meg\nEND\nSOL  FIXA\nEND\n", work_dir="runs/demo", case_name="demo")
print(res.ok, res.parse_numeric_table(".flx"))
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
| `elf_run_case` | Solve with the installed product in an isolated worker (explicit confirmation): `mome`, `mome_fiel`, or `torque_sweep`. |
| `elf_read_results` | Normalized observables from a result payload or directory; `.mag` files are summarized per step, quantity and material. |
| `elf_check_contract` | Check run-result metadata against a contract; with no gate it lists all of them. |

The public sample decks are original ELF-runnable inputs: 1360 cases, 2720 input files (`.mai` and `.meg`), searched with `elf_inspect`.
Product binaries and licenses are never bundled; raw result files stay in the local case directory.
`elf_run_case` writes result files into the case directory and needs `confirm_product_execution=True`.

Typical order: `elf_detect`, `elf_inspect`, write the deck (or describe the case neutrally),
`elf_build_mesh`, `elf_check_case`, `elf_run_case`, `elf_read_results`, `elf_check_contract`.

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
The Python `ElfClient` always runs directly.

### Torque versus rotor angle

`workflow="torque_sweep"` solves a MAGIC case once per angle and returns the torque from a
closed stress surface (MCM) in the air gap. The case needs `ORI1` for the moving materials, one
`SOL MOME` step (`TIME 0`) and the MCM surface (outward normals; for a rotor in a stator a
cylinder at mid-gap closed by two discs). The `.mai` is not modified; angles and currents are
set through `SET_MOV1` and `SET_AMP1`, and the force is read with `GET_FORT`.

```text
elf_run_case(
    case_directory="<work-copy>", case_name="<case>", solver="MAGIC",
    workflow="torque_sweep", confirm_product_execution=True, timeout_seconds=1200,
    sweep={
        "rotor_mids": [1, 2, 6],          # materials turned about their ORI1 axis
        "stress_mids": [7, 8, 9],         # MCM surface materials
        "angles_deg": {"start_deg": 0, "stop_deg": 180, "step_deg": 1},   # or an explicit list, max 2000
        "currents": [                     # optional: amp * cos(pole_pairs*angle - phase_deg - offset_deg)
            {"mid": 5,  "amp": 50, "pole_pairs": 4, "phase_deg": 270, "offset_deg": 0},
            {"mid": 10, "amp": 50, "pole_pairs": 4, "phase_deg": 270, "offset_deg": 120},
            {"mid": 11, "amp": 50, "pole_pairs": 4, "phase_deg": 270, "offset_deg": -120},
        ],
    },
)
```

The response carries a summary (mean, maximum, minimum with angles) and the torque list; the
table is also written to `<case>.torque.csv`. Torque is in the model units of the case. On an
8-pole, 12-slot test motor the result matched an independent script that called the same DLL
functions to 5e-7. It has not been compared with a reference solver.

### Neutral case description

`elf_mcp_server.case_ir` defines a small JSON description of a case by physical intent: parts with
a role (iron, magnet, coil, stress surface) and a material, magnet directions, coil phases and turns,
which parts move, the three-phase excitation and a torque sweep. `elf_mcp_server.case_writers`
turns it into `.mei` and `.mai` text and returns the matching `sweep` request for
`elf_run_case(workflow="torque_sweep")`:

```python
from elf_mcp_server.case_ir import load_case
from elf_mcp_server.case_writers import build_case_files, write_case

case = load_case(open("docs/examples/motor_8p12s_spm.case.json", encoding="utf-8").read())
files = build_case_files(case)             # files.mei, files.mai, files.mids, files.sweep
write_case(case, "<work-copy>", "motor")   # compiles the mesh with IEmesh and writes motor.mai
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
      "command": "elf-mcp-server"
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
