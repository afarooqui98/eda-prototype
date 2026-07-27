# Interview prep: prototype design Q&A

**Focus:** Chassis EDA tool development — SW + GUI  
**Basis:** `study_guide.md` + this repo’s prototype (facts only; fill in your own NCore stories)

---

## How to answer (framing)

Lead with the thesis, then map the demo onto it:

> One structured Design is the source of truth. GUI, export, and (later) generators all read/write that model — not parallel copies.

Then walk the demo as a **design review**: what the model is, what the UI does, what you deliberately left out, what you’d harden for production.

Use this order when she probes:

1. **Domain terms** (Design / Block / Wire / Kind / Focus) — glossary in `CONTEXT.md`
2. **Architecture** — `model` (Pydantic, no Qt) → `io` → `ui` (and `topology` as a pure builder)
3. **What’s real vs stub** — be explicit; that reads as maturity, not weakness
4. **NCore stories** — *you* fill these; the prototype is the “how I’d fix UX / drift” vehicle

---

## What the prototype actually is

| Layer | What exists |
|--------|-------------|
| **Core** | `Design` = blocks + wires; Pydantic validation (unique ids, wire endpoints exist, allowed directed pairs, no duplicate pairs) |
| **Kinds** | `InitiatorSocket`, `TargetSocket`, plus later `Switch` for star topology |
| **Props** | JSON schemas → generated Props; panel driven by `uservisible` / `usersettable` |
| **UI** | Palette \| Sandbox \| Properties \| Wire Mode \| Connect Network \| Import/Export JSON |
| **Topology** | Star: layout sockets, insert Switch, wire Init→Switch→Target |

Interaction model: free placement, click-Initiator-then-Target (or Connect Network for star), single Focus, scalar properties only.

That is a **topology + config editor**, not a full chassis EDA tool yet.

---

## Python / PySide vs Electron / React

**Justify what you shipped (don’t apologize):** stack came from `START.md` — Python + PySide + Pydantic for a typed Design and a desktop sandbox.

### Why Python/PySide fits an *internal* chassis tool

| Strength | Interview line |
|----------|----------------|
| **Same language as generators** | Core model, validation, Jinja/RTL gen, CLI, and GUI can share one Python package. No dual schema in TS + Python. |
| **Typed model first** | Pydantic is the contract; UI is a view. Matches “single source of truth.” |
| **EDA culture** | Internal flows are often Python (scripts, CI, IP generators). CLI + GUI from the same core is natural. |
| **Desktop canvas** | `QGraphicsScene` is enough for tens of blocks; dockable panels match “engineering tool,” not consumer SPA. |
| **Licensing / deploy** | Internal desktop app; no Electron bundle politics for v1. |

### Where Electron/React wins

| Strength | When it matters |
|----------|-----------------|
| **Web viz ecosystem** | Cytoscape.js / React Flow / D3 for large graphs, zoom/filter, nicer interaction at 100s of nodes |
| **Hiring / iteration** | More frontend talent; faster polish on forms and layout |
| **Remote / browser** | If architects must use it without installing a desktop app |
| **Design systems** | Shared company UI if everything else is web |

### Honest tradeoff (say this)

- **Prototype / v1 with Python generators:** Python core + thin GUI (PySide *or* web UI talking to a Python service) is the right cut. You already separated `eda/model` from `eda/ui`.
- **Production GUI at scale:** often **headless Python engine + React canvas** (or PySide kept for power users, web for browsing). Don’t defend “PySide forever”; defend **model ownership in Python** and GUI as a replaceable front.
- **Electron cost for EDA:** two runtimes, packaging, and a second type system unless the Design lives behind an API — fine if the org is web-first; wasteful if the value is generators + validation.

**One sentence if she pushes:**

> I chose PySide to prove the domain model and editing loop quickly; for production I’d keep the Pydantic Design as the API and evaluate React for topology viz once scale and multi-user needs are clear.

---

## Missing / thin vs a real chassis tool

Call these out as deliberate prototype gaps (map already lists many as out of scope).

### 1. Versioning (very thin)

**Have:** `schema_version: int = 1` on `Design`.

**Missing:**

- Migration path (`1 → 2` transforms)
- Semver vs monotonic int policy
- Compatibility matrix (which tool versions open which files)
- Kind/property catalog versioning separate from Design file version
- Design identity (uuid, owner, timestamps) — only `name`
- VCS story for designs (diffable JSON is a start; no merge/conflict story)

**What to say you’d do:** keep `schema_version`; add named migrations; never mutate old files in place without a bump; treat Kind schemas as versioned catalogs too.

### 2. Actual SoC / chassis model (mostly stubs)

**Have (toy):**

- Socket roles + protocol enum (AXI/AHB/APB) — **protocol does not constrain wires**
- Width / enabled / `base_address` as scalars — **no address-map layer**
- Switch as a hub with `links` — **not a real NoC/crossbar model**
- Graph = directed edges between blocks — **no ports, pins, or multi-drop nets**

**Missing for “real” chassis EDA:**

| Concern | Gap |
|---------|-----|
| **Ports / interfaces** | Block-level wires only; no port instances, widths per port, clock/reset |
| **Address map** | No regions, overlaps, decode tree, memory map report |
| **Clock / power / security domains** | Absent |
| **Protocol rules** | No match checks, bridges, width conversion |
| **Interconnect semantics** | Switch ≠ CHI/AXI fabric with routing/QoS |
| **IP catalog** | Dummy kinds only; no real IP metadata / IP-XACT |
| **Generation** | JSON only — no RTL, docs, UVM, register maps |
| **Validation depth** | Structural only; no electrical/connectivity rule engine |
| **CLI / batch** | GUI-centric; core is importable but no first-class CLI |
| **Scale** | Straight lines, free placement; 500 blocks would need layout, filtering, virtualized scene |
| **Edit hygiene** | No undo/redo, multi-select, auto-route (called out in map) |
| **Docs drift** | `CONTEXT.md` still says “exactly two kinds”; code has `Switch` + import — show you know the prototype outgrew the first glossary |

### 3. “Model specification” quality

What’s good to claim:

- Discriminated union on `kind`
- Schema-driven Props generation
- Design-level structural validators
- Clear UI ↔ model boundary

What’s incomplete as a *spec*:

- No formal schema for the whole Design file (JSON Schema / OpenAPI) beyond “Pydantic can dump it”
- Wire rules evolved (original: Init→Target only; now Init↔Switch↔Target) — document as topology extension
- Property semantics underspecified (`base_address` is a string with no format; widths default `0`)
- Switch `links` is denormalized wire-id list — rebuildable from `wires`; not a deep topology model
- No plugin interface for new kinds/protocols/generators — only a pattern (add schema + kind + item)

---

## Verbal schema sketch (whiteboard)

Keep it close to the code, then say what you’d add:

```
Design { schema_version, name, blocks[], wires[] }
Block  { id, kind, x, y, properties, [links for Switch] }
Wire   { id, initiator → target }   // directed; allowed pairs by kind

// Production extension (not in prototype):
IPInstance { id, catalog_ref, ports[] }
Port { id, direction, protocol, width }
Connection { from: port_ref, to: port_ref }
AddressMap { regions[] → target/port + base/size }
ClockDomain / PowerDomain { members[] }
```

Emphasize: GUI edits the same objects generators would consume.

---

## Demo walkthrough script (short)

1. **Palette** places typed Blocks; Kind fixes Initiator vs Target role.
2. **Wire Mode** enforces directed legality in the model, not only in the UI.
3. **Properties** are schema-backed scalars; Focus is single-block.
4. **Connect Network** is a topology *operator* on the Design (star via Switch), not hand-drawn spaghetti.
5. **Export/Import** round-trips JSON through Pydantic — seed of CLI/CI.
6. **Gaps:** no address map, no RTL gen, no protocol checking, versioning is a field not a strategy — next layers if this became production.

---

## Questions to ask her

1. Current pre-tool workflow (spreadsheets / XML / vendor tool)?
2. Primary users (architects vs RTL vs verification)?
3. Must v1 emit RTL or is topology+address-map config enough?
4. Integrate with existing EDA flows or stand alone?
5. Team size / timeline for v1 vs long-term?
6. What to expect/prep for the other rounds (coding, tool architecture, SW practices, silicon/interconnect, soft skills)?

---

## What only you should add

Prep **2–3 NCore stories** that map to:

- Topology/config pain (manual edit, bad errors, hard to see connectivity)
- Address map or protocol bridging pain
- Drift between GUI / docs / generated RTL

Narrative: *existing tools hurt here → this prototype’s model+validation+topology operator is the direction of the fix.*

---

## Bottom line

The demo proves **graph Design + typed properties + separated core/UI + JSON as artifact**. It does **not** yet prove chassis completeness (address maps, domains, generation, real IP, versioning strategy). Defending Python is defending **shared core with generators**; Electron/React is a **GUI/scale** choice you can defer without abandoning the architecture.
