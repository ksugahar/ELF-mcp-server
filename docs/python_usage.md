# Using Product ELF/MAGIC from Python

`elf_mcp_server` provides a high-level Python client (`ElfClient`, `ElfRunResult`, `doctor`) on top of the isolated `ctypes` bridge (`product_runner.py`) so you can drive a user-local ELF600 / MAGIC / ELFIN installation directly from Python scripts.

> **Note:** `elf_mcp_server` does not bundle product DLLs or licenses. You must have a licensed ELF600/MAGIC/ELFIN installation on your machine and point `ELF_PRODUCT_HOME` (or `ELF600_HOME` / `ELF_HOME`) to the directory containing `bin/`.

## 1. Check your environment (`doctor`)

```python
from elf_mcp_server import doctor

report = doctor()
print("OK:", report["ok"])
print("Python bits:", report["python_bits"])
if not report["ok"]:
    for issue in report["issues"]:
        print("Issue:", issue)
```

If `ELF_PRODUCT_HOME` is not set in your environment, you can pass it explicitly:

```python
report = doctor("<path-to-product-installation>")
```

## 2. Run an existing `.mai` / `.meg` case

Use `confirm_product_execution=True` to explicitly authorize local solver execution.

```python
from elf_mcp_server import ElfClient

client = ElfClient(solver="MAGIC", timeout_s=300)
res = client.run_case(work_dir="cases/c_magnet", case_name="c_magnet", confirm_product_execution=True)

if res.ok:
    print(f"Finished in {res.elapsed_s:.2f}s, outputs: {res.outputs}")
    text = res.read_output(".mao")    # the solver's listing; .mag holds the results
else:
    print("Run failed:", res.error)
```

## 3. Mesh script and deck from Python (`run_mei_and_mai`)

`suggest_mei_mai_example` returns small pairs that solve as given (a coil with an iron core, disk
electrodes, a motor). `MaiBuilder` writes the same kind of deck. The solver finds `<case>.meg` by the
case name, so no card names the mesh.

```python
from elf_mcp_server import ElfClient, MaiBuilder, suggest_mei_mai_example

mei_text = suggest_mei_mai_example("actuator")["mei_text"]    # material 1: iron, 2: coil, 3: field plane
mai_text = MaiBuilder().material(1, mu_r=1000).current(2, 5.0, turns=100).sol("FIEL").output("DMEG").build()

client = ElfClient(solver="MAGIC")
res = client.run_mei_and_mai(mei_text, mai_text, "runs/demo01", "demo01", confirm_product_execution=True)
print("ok:", res.ok, res.error, "outputs:", res.outputs)
```

The runner solves `SOL MOME` and evaluates `SOL FIEL`; other output blocks of a deck (`FIXA`, `FORT`, ...)
are left to the ELF product. Torque and flux linkage come from the torque sweep in section 5.
With a mesh that already exists, use `client.run_mai(mai_text, work_dir, case_name, meg_path=...)`.

## 4. Parametric sweep (`sweep`)

`sweep` fills `{name}` fields of a deck template and copies one mesh into each case folder.

```python
from elf_mcp_server import ElfClient, MaiBuilder

template = MaiBuilder().material(1, mu_r=1000).pre_raw("COI1  2  0  100  8  8  A").pre_raw(
    "AMP1  2  0  {current}").sol("FIEL").output("DMEG").build()

results = ElfClient(solver="MAGIC").sweep(
    template,
    [{"current": 2.5}, {"current": 5.0}],
    base_dir="runs/current_sweep",
    meg_path="runs/demo01/demo01.meg",
    confirm_product_execution=True,
)
for item in results:
    print(item["case_name"], item["params"], "ok =", item["result"].ok)
```

Both `run_mai` and `sweep` write the .mai and copy a supplied .meg even when confirmation is false. Only solver execution requires confirmation.

The sweep provides `{case_name}` from `case_prefix`. Omit `case_name` from each parameter mapping. Use doubled braces
(`{{` and `}}`) for literal braces in the template.

## 5. Torque, flux linkage and induced voltage against rotor angle

```python
from elf_mcp_server.case_ir import example_case
from elf_mcp_server.case_writers import write_case
from elf_mcp_server.product_runner import run_product_case

built = write_case(example_case(), "runs/motor", "motor")      # mesh, deck and the matching sweep request
if not built["ok"]:
    raise SystemExit(built["compile"]["error"])
sweep = {
    **built["sweep"],
    "angles_deg": {"start_deg": 0, "stop_deg": 6, "step_deg": 3},
    "flux_linkage": [{"mid": built["mids"]["coil_a"][0]}],
    "speed_rpm": 3000,
}
reply = run_product_case("runs/motor", "motor", workflow="torque_sweep", sweep=sweep, confirm_product_execution=True)
if not reply["ok"]:
    raise SystemExit(f"{reply['status']}: {reply.get('stage')}")
print(reply["torque_sweep"]["torque"])
print(reply["torque_sweep"]["flux_linkage"], reply["torque_sweep"]["induced_voltage"])
```

## Troubleshooting

- **64-bit Python required**: Product DLLs (`magh1600.dll`, `elfh1300.dll`) require 64-bit Python.
- **`ELF product home not found`**: Set `ELF_PRODUCT_HOME` to the folder containing `bin/` or pass `product_home=...` to `ElfClient(...)` / `doctor(...)`.
- **Timeout**: Increase `timeout_s` in `ElfClient(..., timeout_s=1800)` or `run_case(..., timeout_s=1800)`.
