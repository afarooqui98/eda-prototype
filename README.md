# EDA Chassis Sandbox (prototype)

A prototype EDA tool to visualize and edit a chassis **Design**: place **Socket**
Blocks on a **Sandbox**, connect them with directed **Wires** (Initiator →
Target), edit **Properties** via a focus panel, and export the Design to JSON.

Built with **PySide6** and typed with **Pydantic**.

## Layout

```
eda/
├── model/        # Pydantic core — no Qt imports
│   ├── schemas/      # Property JSON + generated/ Props modules
│   ├── kinds/        # Block + hand-written Props subclasses
│   ├── generate_props.py  # schema → schemas/generated/*_generated.py
│   ├── design.py     # Design, Wire + structural validation
│   └── defaults.py   # place-time name slugs
├── io/
│   └── export.py     # Design -> JSON
└── ui/           # PySide (depends on model/io, never the reverse)
    └── items/        # per-Kind sandbox BlockItem classes
main.py
tests/            # model + export tests
```

After editing a Kind schema under `eda/model/schemas/`, regenerate Props:

```bash
python -m eda.model.generate_props
```

## Domain

Two Block Kinds, distinguished by role: `InitiatorSocket` and `TargetSocket`.
Each carries a `protocol` enum Property (`AXI` / `AHB` / `APB`); protocol does
not constrain wiring in the prototype. See [`CONTEXT.md`](CONTEXT.md) for the
full glossary.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Test

```bash
pytest
```

## Run (once the UI lands)

```bash
python main.py
```
