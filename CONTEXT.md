# EDA Chassis Sandbox

Domain language for a prototype EDA tool that visualizes and edits chassis Designs.

## Language

**Design**:
The working artifact the user edits — a map of Blocks and Wires that represents a chassis layout.
_Avoid_: Chassis (for the file/session object), Layout, Board, Schematic

**Chassis**:
The physical assembly being designed; not the editable session artifact.
_Avoid_: Design (when meaning the physical thing)

**Block**:
A placed instance of a Socket in a Design — a rectangle on the sandbox with position, identity, and property values.
_Avoid_: Component (ambiguous between type and instance), Node, Module

**Socket**:
The hardware element a Block represents: a connection point that speaks a Protocol and acts in one role (Initiator or Target). The prototype has exactly two Block Kinds, both Sockets.
_Avoid_: Port, Pin (reserved for a finer-grained concept that is out of scope), Endpoint

**Block Kind**:
A named class of Block that defines which Properties that kind has. For the prototype there are exactly two dummy kinds — `InitiatorSocket` and `TargetSocket` — distinguished by role, not by protocol.
_Avoid_: Block type, Component class, Template (unless we later mean a reusable layout)

**Protocol**:
The interface standard a Socket speaks, carried as an enum Property (`AXI`, `AHB`, `APB`) shared by both Kinds. In the prototype, Protocol does not constrain wiring (wires are protocol-agnostic).
_Avoid_: Bus, Interface (too generic)

**Initiator**:
A Block role fixed by Block Kind: that Kind may start Wires. A Kind is either Initiator or Target, never both. An Initiator may connect to many Targets (not 1:1).
_Avoid_: Source, Master, Driver (unless hardware language later demands it)

**Target**:
A Block role fixed by Block Kind: that Kind may receive Wires. A Kind is either Initiator or Target, never both. A Target may accept Wires from many Initiators (not 1:1).
_Avoid_: Sink, Slave, Destination

**Wire**:
A directed connection from an Initiator Block to a Target Block in a Design. Drawn as a line between the two Blocks. Not a multi-endpoint net in the prototype.
_Avoid_: Net, Link, Edge (unless speaking graph-theoretically), Connection (too vague)

**Selection**:
The set of zero or more Blocks currently selected in the Sandbox (rubber-band and/or modifier-click). Wires are not part of Selection in the current product scope.
_Avoid_: Focus (reserved for the single-Block primary case), Highlight (visual only)

**Focus**:
The primary Block when Selection contains exactly one Block. Focusing a Block shows an editable property table for that Block (schema from its Block Kind). With empty or multi-Block Selection, there is no Focus — the property table is blank or shows a non-editable “N selected” summary (no bulk property edit). Clearing Selection (e.g. clicking empty sandbox) clears Focus. Wires are not focusable in the prototype.
_Avoid_: Selection (the set), Highlight (visual only)

**Sandbox**:
The canvas view of a Design where Blocks are placed and Wires drawn. A dotted grid backdrop may be drawn; its pitch is the snap grid when Snap is on. Grid size is not a user-edited Design property.
_Avoid_: Board, Workspace, Scene

**Snap**:
Optional Sandbox placement mode: when on, Block top-left positions quantize to the Sandbox grid pitch (same constant as the backdrop). Applies while dragging, on palette place, and after align/distribute. When off, placement is free (continuous coordinates). Arrow-nudge uses one grid step when Snap is on, otherwise 1px. Snap toggle is not part of undo History.
_Avoid_: Align (separate Selection layout commands), Grid (visual backdrop only)

**History**:
The undo/redo stack of Design-mutating edits in the Sandbox session (`QUndoStack` in the UI layer). Covers place/wire/delete, completed moves, property field commits, and Connect Network as atomic steps. Does not include pan/zoom, Selection-only changes, Wire Mode, Snap toggle, or export. Import clears History.
_Avoid_: Versioning (file/schema versions), Git history

**Property**:
A named scalar field defined by a Block Kind. Allowed value types for the prototype: string, enum, bool, number. Each Block holds values for its Kind's Properties; the Focus table edits them; Design export includes them.
_Avoid_: Attribute, Field, Parameter (unless hardware docs force it)
