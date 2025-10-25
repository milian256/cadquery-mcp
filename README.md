# CadQuery MCP Server

A Model-Context-Protocol (MCP) server that provides CadQuery 3D modeling capabilities through HTTP and stdio transports.

## Quick Start

### Using Docker (Recommended)

```bash
# Start with local access only
docker-compose up -d

# For internet access via ngrok, set NGROK_AUTHTOKEN in .env
# The ngrok service will start automatically and provide public URL
# Access ngrok dashboard at http://localhost:4040
```

### Direct Python Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Run with stdio transport
python cadquery_fastmcp.py

# Or run with HTTP transport
python cadquery_fastmcp.py --transport http --host localhost --port 8080
```

## Project Structure

```
├── cadquery_fastmcp.py          # Main MCP server
├── http_transport.py             # HTTP transport implementation
├── simple_http_transport.py      # Simplified HTTP transport
├── environment.yml               # Conda environment specification
├── requirements.txt              # Python dependencies
├── docker-compose.yml            # Docker compose with conda + ngrok
├── Dockerfile                    # Conda-based Dockerfile (recommended)
├── docs/                         # Documentation
│   ├── CLAUDE.md                 # Development guidance
│   ├── README.md                 # Detailed documentation
│   ├── README-NGROK.md           # Ngrok setup guide
│   ├── fastmcp.md               # FastMCP documentation
│   ├── llms.md                  # LLM integration notes
│   ├── MCP Python SDK README.md  # MCP SDK documentation
│   ├── ngrok.yml                # Ngrok configuration
│   └── test_mcp.json            # Test configuration
└── scripts/                      # Utility scripts
    ├── cq_editor_bridge.py      # CQ-Editor integration
    └── test_transports.py       # Transport testing
```

## Available Transports

- **STDIO**: Standard input/output for local MCP clients
- **HTTP**: RESTful HTTP API with JSON-RPC messaging
- **SSE**: Server-Sent Events for real-time streaming

## MCP Tools

- Workspace management (create, switch, list workspaces)
- 3D primitives (box, cylinder, sphere)
- Boolean operations (union, subtract, intersect)
- Custom CadQuery script execution
- Export to STL, STEP formats
- CQ-Editor integration

## Docker Image

- **Conda-based**: Uses `Dockerfile` with full CADMCP environment including real CadQuery 2.6.0, VTK, and all dependencies for 3D modeling

## Documentation

See the `docs/` folder for detailed documentation:
- `docs/README.md` - Complete setup and usage guide
- `docs/README-NGROK.md` - Internet access via ngrok
- `docs/CLAUDE.md` - Development instructions

## Environment Variables

- `MCP_TRANSPORT`: Transport type (stdio/http)
- `MCP_HOST`: HTTP server host (default: localhost)
- `MCP_PORT`: HTTP server port (default: 8080)