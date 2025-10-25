# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CadQuery MCP Server is a Model-Code-Parameter (MCP) server that provides a bridge between CadQuery's parametric 3D modeling capabilities and a standardized API. It enables programmatic control of 3D modeling operations through MCP (Model-Code-Parameter) architecture.

## Architecture

The project consists of three main components:

1. **Main MCP Server** (`cadquery_fastmcp.py`):
   - FastMCP-based server exposing CadQuery functionality
   - Manages workspaces for organizing 3D models
   - Provides tools for creating primitive shapes, boolean operations, and file exports
   - Supports both stdio and HTTP transports
   - Supports both real CadQuery operations and mock mode when CadQuery is unavailable

2. **HTTP Transport Module** (`http_transport.py`):
   - Implements MCP Streamable HTTP transport with Server-Sent Events (SSE)
   - Handles JSON-RPC message processing over HTTP
   - Provides CORS support for browser-based clients
   - Includes security features like Origin validation
   - Maintains session management for HTTP connections

3. **CQ-Editor Bridge** (`cq_editor_bridge.py`):
   - Integration layer for CQ-Editor visual editing
   - Manages CQ-Editor subprocess lifecycle
   - Handles script synchronization between server and editor

## Development Setup

### Prerequisites
- Python 3.7+
- CadQuery: `pip install cadquery`
- FastMCP: `pip install mcp`
- aiohttp: `pip install aiohttp` (for HTTP transport)

### Running the Server

#### STDIO Transport (Original)
```bash
python cadquery_fastmcp.py
# or explicitly
python cadquery_fastmcp.py --transport stdio
```

#### HTTP Transport (New)
```bash
python cadquery_fastmcp.py --transport http --host localhost --port 8080
```

#### Environment Variables
```bash
# Set transport via environment variables
export MCP_TRANSPORT=http
export MCP_HOST=localhost
export MCP_PORT=8080
python cadquery_fastmcp.py

# For Docker deployment
export MCP_TRANSPORT=http
export MCP_HOST=0.0.0.0
export MCP_PORT=8080
```

### Client Configuration

#### STDIO Transport
```json
{
    "mcpServers": {
        "cadquery": {
            "command": "python",
            "args": ["cadquery_fastmcp.py", "--transport", "stdio"]
        }
    }
}
```

#### HTTP Transport
For HTTP clients, connect to:
- MCP Endpoint: `http://localhost:8080/mcp`
- Health Check: `http://localhost:8080/health`
- Server Info: `http://localhost:8080/info`

The HTTP transport supports both JSON responses and Server-Sent Events (SSE) for streaming.

### Docker Deployment

#### Build and Run
```bash
# Build the Docker image
docker build -t cadquery-mcp .

# Run the container
docker run -p 8080:8080 cadquery-mcp

# Or use docker-compose
docker-compose up
```

#### Docker Compose with Custom Settings
```bash
# Create a custom docker-compose.override.yml
version: '3.8'
services:
  cadquery-mcp:
    environment:
      - MCP_HOST=0.0.0.0
      - MCP_PORT=8080
      - MCP_TRANSPORT=http
    ports:
      - "8080:8080"
```

#### Production Deployment
```bash
# Run with production profile (includes nginx)
docker-compose --profile production up
```

## Internet Access with ngrok

### Quick Start
```bash
# Run the setup script (Windows PowerShell)
.\setup-ngrok.ps1

# Or run the setup script (Linux/Mac)
chmod +x setup-ngrok.sh
./setup-ngrok.sh
```

### Manual Setup

1. **Get ngrok Authtoken**:
   - Visit https://dashboard.ngrok.com/get-started/your-authtoken
   - Copy your authtoken

2. **Create .env file**:
   ```bash
   # .env
   NGROK_AUTHTOKEN=your_actual_authtoken_here
   NGROK_DOMAIN=your-domain.ngrok.io  # Optional, requires paid plan
   ```

3. **Start with ngrok**:
   ```bash
   # Method 1: Docker with ngrok (recommended)
   docker-compose -f docker-compose.ngrok.yml --profile ngrok up -d

   # Method 2: Custom domain (paid plan)
   docker-compose -f docker-compose.ngrok.yml --profile ngrok-sidecar up -d
   ```

4. **Access your server**:
   - **ngrok URL**: `https://random-words.ngrok.io/mcp`
   - **ngrok Dashboard**: `http://localhost:4040`
   - **Local URL**: `http://localhost:8080`

### Client Configuration
Once ngrok is running, configure your MCP client with:
```json
{
    "mcpServers": {
        "cadquery": {
            "url": "https://your-ngrok-url.ngrok.io/mcp",
            "transport": "http"
        }
    }
}
```

### ngrok Features
- **Free Plan**: Random URLs, 1 tunnel, 40 connections/minute
- **Paid Plan**: Static domains, unlimited tunnels, more connections
- **Security**: HTTPS/TLS encryption built-in
- **Monitoring**: Web dashboard at `localhost:4040`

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