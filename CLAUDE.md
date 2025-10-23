# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CadQuery MCP Server is a Model-Code-Parameter (MCP) server that provides a bridge between CadQuery's parametric 3D modeling capabilities and a standardized API. It enables programmatic control of 3D modeling operations through MCP (Model-Code-Parameter) architecture.

## Architecture

The project consists of two main components:

1. **Main MCP Server** (`cadquery_fastmcp.py`):
   - FastMCP-based server exposing CadQuery functionality
   - Manages workspaces for organizing 3D models
   - Provides tools for creating primitive shapes, boolean operations, and file exports
   - Supports both real CadQuery operations and mock mode when CadQuery is unavailable

2. **CQ-Editor Bridge** (`cq_editor_bridge.py`):
   - Integration layer for CQ-Editor visual editing
   - Manages CQ-Editor subprocess lifecycle
   - Handles script synchronization between server and editor

## Development Setup

### Prerequisites
- Python 3.7+
- CadQuery: `pip install cadquery`
- FastMCP: `pip install mcp`

### Running the Server
```bash
python cadquery_fastmcp.py
```

The server runs on stdio transport and can be configured in MCP client settings like this:
```json
{
    "mcpServers": {
        "cadquery": {
            "command": "python",
            "args": ["cadquery_fastmcp.py"]
        }
    }
}
```

## Key MCP Tools

### Workspace Management
- `create_workspace(name)` - Create isolated modeling environments
- `switch_workspace(name)` - Switch between workspaces
- `get_workspace_info()` - Get current workspace details

### 3D Modeling Operations
- `create_box(width, length, height, centered, name)` - Create box primitives
- `create_cylinder(radius, height, centered, name)` - Create cylinder primitives
- `boolean_operation(operation, target, tool, name)` - Union, subtract, intersect operations
- `execute_cq_script(script, name)` - Execute arbitrary CadQuery Python code

### Export and Visualization
- `export_object(name, format, validate)` - Export to STL, STEP, STP formats
- `export_step(name, filepath)` - Specialized STEP export with validation
- `render_current_object(ctx)` - Generate visual representations

### CQ-Editor Integration
- `launch_cq_editor()` - Start CQ-Editor subprocess
- `update_cq_script(script)` - Update editor with new script
- `sync_object_from_editor(name)` - Import models from editor
- `diagnose_cq_editor()` - Troubleshoot CQ-Editor installation

## Code Organization

### Workspace Structure
Each workspace contains:
- `objects`: Dictionary storing named 3D objects with metadata
- `assembly`: CadQuery Assembly object for compound models
- `current_object`: Name of the active object for operations

### Error Handling
The server gracefully handles CadQuery unavailability by running in mock mode, allowing development and testing without full CadQuery installation.

### File Management
- Temporary files stored in system temp directory with `cadquery_mcp_` prefix
- Automatic STL export for all created objects
- STEP export includes validation for file integrity

## Testing and Mock Mode

When CadQuery is not available, the server operates in mock mode:
- Creates placeholder files instead of real 3D models
- Maintains full API compatibility
- Enables development workflow without CAD dependencies

## Important Implementation Details

- All tools return structured dictionaries with `status`, `message`, and relevant data
- Object naming is automatic when not specified (e.g., `box_0`, `cylinder_1`)
- The `get_current_workspace()` function is central to workspace management
- Bridge integration happens after workspace function definition to avoid circular dependencies