Want to design a prototype application for an EDA tool. The context is that this will be used to visualize the design of a chassis. 
The initial deliverables are:
- Sandbox (grid) view with rectangle blocks that can be moved around.
- Blocks are representation of hardware components. 
- Blocks can be connected to each other with wires. (lines that connect the blocks)
- Blocks can have focus, which will raise a table view that will show the properties of the block
- A given design, which is currently just a map of blocks, can be exported to a JSON file with the properties the user defines in the table view. 

Build this with Python (pyside) and enforce typing with Pydantic. 