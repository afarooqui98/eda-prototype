# Study Guide: Technical Interview with Lata Jindal
**Focus: Chassis EDA Tool Development — SW + GUI**
**Interview: Today, July 23, 1:30 PM**

Context: She's the hiring manager who wants to build an internal chassis EDA tool from scratch. You've already built a prototype demo. This round is about your technical depth on tool development and GUI, backed by your NCore domain knowledge.

---

## 1. Nail down what "chassis" means here (say this early if unsure)

In Arm/SoC terminology, "chassis" (or "system IP" / "chassis IP") refers to the infrastructure layer that ties IP blocks together on a chip: interconnect fabric (NoC/CHI/AXI), system control, power/clock domains, security, debug/trace, and address decode — as opposed to the compute IP itself (CPU, GPU, accelerators). A "chassis EDA tool" almost certainly means: **an internal tool that lets SoC architects define, configure, connect, and generate the chassis-level infrastructure (interconnect topology, address maps, clock/power domains, register maps) for a chip, likely GUI-driven, generating RTL/config/documentation as output.**

This overlaps heavily with what Arteris NCore's own configuration/generation tooling does — lean on that.

**Do:** Frame answers around "a tool like this needs to represent topology, connectivity, and address space as structured data, then generate views (GUI) and outputs (RTL, docs, verification collateral) from that single source of truth."

---

## 2. Core technical areas to review

### A. Domain modeling / data architecture
- How would you represent an SoC's IP blocks, interconnect topology, and address map as a data model? (Think: graph structure — nodes = IP blocks/interconnect components, edges = connections; separate address-map layer)
- Single source of truth principle: GUI, RTL generation, and docs should all derive from one underlying model, not be edited independently (avoids drift)
- Schema design: how do you version a config format as the tool evolves without breaking existing designs?
- Be ready to sketch (verbally or on whiteboard) a simplified schema: IP block → ports → protocol (AXI/AHB/CHI) → connections → address regions

### B. Tool architecture patterns
- Separation of concerns: core engine (data model + validation + generation) vs. GUI (visualization/editing) vs. backend generators (RTL, docs, register maps)
- Plugin/extensibility: new protocols, new IP types, new output formats should be addable without rewriting core
- CLI + GUI duality — many EDA tools need both (batch/scripted flows for CI, interactive GUI for exploration). How would your architecture support both from the same core?
- Validation/rule-checking layer: connectivity legality, address overlap detection, protocol compatibility — where does this live architecturally?
- Extensibility for future rounds' topics (coding, architecture) — be ready to talk about how you'd structure code (modules, interfaces) not just what it does

### C. GUI development specifics
- Framework choice tradeoffs — be ready to justify whatever you used in your demo (web-based: React/Electron vs. desktop: Qt/PyQt vs. notebook-style). Know the tradeoffs of each for an *internal engineering tool* (not consumer product): iteration speed, integration with existing flows, cross-platform needs, licensing
- Visualization of topology: how do you render a graph of IP blocks and interconnect cleanly at scale (tens to hundreds of blocks)? Libraries: D3, Graphviz/dot, Cytoscape.js, or native canvas
- Interaction model: drag-and-drop block placement vs. form-based config vs. hybrid — what did you choose in your demo and why?
- Real-time validation feedback in GUI (e.g., red-lining illegal connections as user edits)
- State management: how does GUI state sync with underlying model (especially if also supporting scripted/CLI edits to the same design)?

### D. Generation / output
- RTL generation approach: templating (Jinja2/Mako) vs. structural code generation vs. using existing IP generators as backend
- Generating collateral beyond RTL: register maps (as CSV/IP-XACT/UVM), documentation, verification testbenches/scoreboards, address map reports
- IP-XACT — worth knowing this is a standard for describing IP metadata/interfaces; likely relevant if she asks about interoperability with other EDA tools

### E. Software engineering practices (this round or later ones)
- Testing strategy for a generator tool: how do you test that generated RTL/config is correct? (golden-file comparison, schema validation, round-trip tests)
- Version control for designs themselves, not just tool code (design configs as versioned artifacts)
- Config-driven vs. hardcoded: how much should be data-driven (protocols, rules) vs. code, to keep the tool maintainable as new protocols/IP types are added

---

## 3. How to use your NCore experience as evidence

Prepare 2-3 concrete stories from Arteris NCore work that map directly onto the above:
- A time you dealt with interconnect topology/connectivity config (even as a user of Arteris tooling) — what worked/didn't work in the existing tool UX
- Pain points you've personally hit with existing chassis/interconnect config tools (manual XML editing, poor error messages, hard-to-visualize topology, slow iteration) — these are gold, since she's building a *new* tool presumably to fix exactly this
- Anything involving address map management, protocol bridging (AXI/AHB/CHI), or register map generation

**Have a clear "here's what's broken with current tools, here's how I'd fix it" narrative ready** — this is likely the strongest thing you can bring given your domain seat.

---

## 4. Be ready to walk through your demo like a design review

Since she's seen it (or will), be ready to explain, not just show:
- What data model you chose and why
- What you'd change/generalize if this were a real production tool (your demo is a prototype — show awareness of its limits)
- What you deliberately left out due to time, and how you'd approach it for real
- Performance/scale considerations (what breaks if this is 500 IP blocks instead of 10?)

---

## 5. Good questions to ask her

- What does the current (pre-tool) chassis design workflow look like at her org — spreadsheets? manual RTL? existing EDA tool?
- Is this meant to eventually integrate with other EDA flows (synthesis, verification) or stand alone?
- Who are the primary users — architects, RTL designers, verification engineers? (Changes GUI priorities a lot)
- Team size/composition for building this — solo tool owner or a team?
- What's the timeline/scope for v1 vs. long-term vision?

---

## 6. Logistics reminder

She mentioned discussing the 4 additional rounds today too (coding, tool architecture, SW dev practices, silicon/interconnect architecture, soft skills) — worth asking briefly at the end what to expect/prep for those, since that's low-cost and shows initiative.