# simple_http_transport.py
import json
import asyncio
import logging
from typing import Dict, Any
from aiohttp import web
from aiohttp.web import Request, Response

logger = logging.getLogger(__name__)

class SimpleHTTPMCPTransport:
    """Simplified HTTP transport for MCP protocol optimized for OpenAI client"""

    def __init__(self, mcp_server):
        self.mcp_server = mcp_server

    async def handle_mcp_request(self, request: Request) -> Response:
        """Handle MCP JSON-RPC requests via HTTP POST"""
        try:
            # Log request details for debugging
            logger.info(f"Received {request.method} {request.path}")
            logger.info(f"Headers: {dict(request.headers)}")

            # Parse JSON-RPC request
            try:
                data = await request.json()
                logger.info(f"Received MCP request: {data}")
            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error: {e}")
                return web.json_response(
                    {"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": None},
                    status=400
                )

            # Process the MCP request
            result = await self._process_mcp_request(data)

            # Return JSON response
            response = web.json_response(result)
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Origin, Accept'

            logger.info(f"Returning response: {result}")
            return response

        except Exception as e:
            logger.error(f"Error handling MCP request: {e}")
            return web.json_response(
                {"jsonrpc": "2.0", "error": {"code": -32603, "message": f"Internal error: {str(e)}"}, "id": data.get('id') if 'data' in locals() else None},
                status=500
            )

    async def handle_options(self, request: Request) -> Response:
        """Handle CORS preflight requests"""
        response = Response()
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Origin, Accept'
        response.headers['Access-Control-Max-Age'] = '86400'
        return response

    async def _process_mcp_request(self, data: Dict) -> Dict:
        """Process MCP request"""
        method = data.get('method', '')
        params = data.get('params', {})
        request_id = data.get('id')

        logger.info(f"Processing method: {method}")

        try:
            if method == 'tools/list':
                # List available tools from the MCP server
                tools = []
                try:
                    # Get tools from FastMCP server
                    if hasattr(self.mcp_server, 'list_tools'):
                        tools_list = await self.mcp_server.list_tools()
                        for tool in tools_list:
                            tools.append({
                                'name': tool.name,
                                'description': tool.description,
                                'inputSchema': tool.inputSchema
                            })
                    else:
                        # Fallback: try to access tools directly
                        if hasattr(self.mcp_server, '_tools'):
                            for tool_name, tool_info in self.mcp_server._tools.items():
                                if hasattr(tool_info, '__dict__'):
                                    tool_func = getattr(tool_info, 'function', tool_info)
                                    tools.append({
                                        'name': tool_name,
                                        'description': getattr(tool_func, '__doc__', f"Tool: {tool_name}") or f"Tool: {tool_name}",
                                        'inputSchema': getattr(tool_func, '_input_schema', {
                                            'type': 'object',
                                            'properties': {},
                                            'required': []
                                        })
                                    })
                except Exception as e:
                    logger.error(f"Error accessing tools: {e}")

                logger.info(f"Returning {len(tools)} tools")
                return {
                    'jsonrpc': '2.0',
                    'result': {'tools': tools},
                    'id': request_id
                }

            elif method == 'tools/call':
                tool_name = params.get('name')
                arguments = params.get('arguments', {})

                logger.info(f"Calling tool: {tool_name} with args: {arguments}")

                try:
                    # Call the tool through FastMCP
                    if hasattr(self.mcp_server, 'call_tool'):
                        result = await self.mcp_server.call_tool(tool_name, arguments)
                        # Convert result to expected format
                        if hasattr(result, 'content'):
                            content = result.content
                        else:
                            content = [{'type': 'text', 'text': str(result)}]
                    else:
                        # Fallback: direct tool call
                        tool_func = None
                        if hasattr(self.mcp_server, '_tools') and tool_name in self.mcp_server._tools:
                            tool_info = self.mcp_server._tools[tool_name]
                            tool_func = getattr(tool_info, 'function', tool_info)

                        if tool_func:
                            # Create a mock context
                            class MockContext:
                                def info(self, message): logger.info(f"Tool info: {message}")
                                def error(self, message): logger.error(f"Tool error: {message}")

                            if asyncio.iscoroutinefunction(tool_func):
                                result = await tool_func(MockContext(), **arguments)
                            else:
                                result = tool_func(MockContext(), **arguments)

                            content = [{'type': 'text', 'text': json.dumps(result, indent=2)}]
                        else:
                            raise Exception(f"Tool not found: {tool_name}")

                    return {
                        'jsonrpc': '2.0',
                        'result': {'content': content},
                        'id': request_id
                    }

                except Exception as e:
                    logger.error(f"Error calling tool {tool_name}: {e}")
                    return {
                        'jsonrpc': '2.0',
                        'error': {'code': -32602, 'message': f"Tool execution error: {str(e)}"},
                        'id': request_id
                    }

            elif method == 'resources/list':
                # List available resources
                return {
                    'jsonrpc': '2.0',
                    'result': {'resources': []},
                    'id': request_id
                }

            elif method == 'resources/read':
                # Read a resource (not implemented in this simple version)
                return {
                    'jsonrpc': '2.0',
                    'error': {'code': -32601, 'message': 'Resources not implemented'},
                    'id': request_id
                }

            elif method == 'prompts/list':
                # List available prompts
                return {
                    'jsonrpc': '2.0',
                    'result': {'prompts': []},
                    'id': request_id
                }

            elif method == 'initialize':
                # Initialize connection
                logger.info(f"Initializing with protocol version: {params.get('protocolVersion', 'unknown')}")

                return {
                    'jsonrpc': '2.0',
                    'result': {
                        'protocolVersion': '2025-06-18',
                        'capabilities': {
                            'tools': {
                                'listChanged': True
                            },
                            'resources': {},
                            'prompts': {}
                        },
                        'serverInfo': {
                            'name': 'CadQuery MCP Server',
                            'version': '1.0.0'
                        }
                    },
                    'id': request_id
                }

            else:
                logger.warning(f"Unknown method: {method}")
                return {
                    'jsonrpc': '2.0',
                    'error': {'code': -32601, 'message': f"Method not found: {method}"},
                    'id': request_id
                }

        except Exception as e:
            logger.error(f"Error processing MCP request: {e}")
            return {
                'jsonrpc': '2.0',
                'error': {'code': -32603, 'message': f"Internal error: {str(e)}"},
                'id': request_id
            }

async def create_simple_http_app(mcp_server):
    """Create simplified aiohttp application for MCP HTTP transport"""
    transport = SimpleHTTPMCPTransport(mcp_server)

    app = web.Application()

    # Main MCP endpoint
    app.router.add_route('POST', '/mcp', transport.handle_mcp_request)
    app.router.add_route('OPTIONS', '/mcp', transport.handle_options)

    # Health check endpoint
    async def health_check(request):
        return web.json_response({
            'status': 'healthy',
            'server': 'CadQuery MCP Server',
            'transport': 'Simple HTTP'
        })

    app.router.add_get('/health', health_check)
    app.router.add_get('/', health_check)

    return app