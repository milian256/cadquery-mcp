# http_transport.py
import json
import asyncio
import uuid
from typing import Dict, List, Optional, Any
from aiohttp import web, WSMsgType
from aiohttp.web import Request, Response, StreamResponse
import logging

logger = logging.getLogger(__name__)

class HTTPMCPTransport:
    """HTTP transport implementation for MCP protocol with SSE support"""

    def __init__(self, mcp_server):
        self.mcp_server = mcp_server
        self.sessions: Dict[str, Dict] = {}
        self.message_queues: Dict[str, asyncio.Queue] = {}
        self.active_streams: Dict[str, StreamResponse] = {}

    async def handle_mcp_request(self, request: Request) -> Response:
        """Handle MCP JSON-RPC requests via HTTP POST"""
        try:
            # Validate Origin header for security
            origin = request.headers.get('Origin', '')
            if not self._validate_origin(origin):
                return web.json_response(
                    {"error": {"code": -32603, "message": "Invalid origin"}},
                    status=403
                )

            # Get session ID from header or create new one
            session_id = request.headers.get('Mcp-Session-Id', str(uuid.uuid4()))

            # Initialize session if not exists
            if session_id not in self.sessions:
                self.sessions[session_id] = {
                    'id': session_id,
                    'created_at': asyncio.get_event_loop().time(),
                    'last_activity': asyncio.get_event_loop().time()
                }
                self.message_queues[session_id] = asyncio.Queue()

            # Update last activity
            self.sessions[session_id]['last_activity'] = asyncio.get_event_loop().time()

            # Parse JSON-RPC request
            try:
                data = await request.json()
            except json.JSONDecodeError:
                return web.json_response(
                    {"error": {"code": -32700, "message": "Parse error"}},
                    status=400
                )

            logger.info(f"Received MCP request: {data}")

            # Check Accept header
            accept_header = request.headers.get('Accept', '')
            accepts_sse = 'text/event-stream' in accept_header
            accepts_json = 'application/json' in accept_header

            if not accepts_sse and not accepts_json:
                return web.json_response(
                    {"error": {"code": -32603, "message": "Accept header must include application/json or text/event-stream"}},
                    status=406
                )

            # Handle different JSON-RPC message types
            if 'id' in data:
                # This is a request that expects a response
                if accepts_sse and self.mcp_server:
                    # Use SSE for streaming response
                    return await self._handle_sse_request(data, session_id, request)
                else:
                    # Return direct JSON response
                    return await self._handle_json_request(data, session_id)
            else:
                # This is a notification, no response expected
                await self._handle_notification(data, session_id)
                return Response(status=202)  # Accepted

        except Exception as e:
            logger.error(f"Error handling MCP request: {e}")
            return web.json_response(
                {"error": {"code": -32603, "message": f"Internal error: {str(e)}"}},
                status=500
            )

    async def handle_mcp_stream(self, request: Request) -> Response:
        """Handle MCP SSE stream requests via HTTP GET"""
        try:
            # Validate Origin header for security
            origin = request.headers.get('Origin', '')
            if not self._validate_origin(origin):
                return Response(status=403, text="Invalid origin")

            # Get or create session ID
            session_id = request.headers.get('Mcp-Session-Id', str(uuid.uuid4()))

            # Initialize session if not exists
            if session_id not in self.sessions:
                self.sessions[session_id] = {
                    'id': session_id,
                    'created_at': asyncio.get_event_loop().time(),
                    'last_activity': asyncio.get_event_loop().time()
                }
                self.message_queues[session_id] = asyncio.Queue()

            # Create SSE stream
            response = StreamResponse()
            response.content_type = 'text/event-stream'
            response.headers['Cache-Control'] = 'no-cache'
            response.headers['Connection'] = 'keep-alive'
            response.headers['Access-Control-Allow-Origin'] = '*'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Mcp-Session-Id, Origin'

            await response.prepare(request)
            self.active_streams[session_id] = response

            logger.info(f"SSE stream opened for session {session_id}")

            try:
                # Send initial connection event
                await self._send_sse_event(response, 'connected', {
                    'session_id': session_id,
                    'server': 'CadQuery MCP Server'
                })

                # Keep stream alive and send messages from queue
                while True:
                    try:
                        # Wait for messages with timeout
                        message = await asyncio.wait_for(
                            self.message_queues[session_id].get(),
                            timeout=30.0
                        )
                        await self._send_sse_event(response, 'message', message)

                    except asyncio.TimeoutError:
                        # Send keep-alive ping
                        await self._send_sse_ping(response)

            except (ConnectionResetError, asyncio.CancelledError):
                logger.info(f"SSE stream closed for session {session_id}")
            finally:
                # Clean up
                if session_id in self.active_streams:
                    del self.active_streams[session_id]

            return response

        except Exception as e:
            logger.error(f"Error creating SSE stream: {e}")
            return Response(status=500, text=f"Internal error: {str(e)}")

    async def handle_options(self, request: Request) -> Response:
        """Handle CORS preflight requests"""
        response = Response()
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Mcp-Session-Id, Origin'
        response.headers['Access-Control-Max-Age'] = '86400'
        return response

    def _validate_origin(self, origin: str) -> bool:
        """Validate Origin header to prevent DNS rebinding attacks"""
        if not origin:
            return True  # Allow requests without Origin header (e.g., curl, non-browser)

        # Allow localhost origins
        allowed_origins = [
            'http://localhost',
            'https://localhost',
            'http://127.0.0.1',
            'https://127.0.0.1'
        ]

        # Allow exact matches or subdomains
        for allowed in allowed_origins:
            if origin == allowed or origin.startswith(allowed + ':'):
                return True

        # For development, you could add more origins here
        logger.warning(f"Origin {origin} not in allowed list")
        return False

    async def _handle_sse_request(self, data: Dict, session_id: str, request: Request) -> Response:
        """Handle request that will be responded to via SSE"""
        response = StreamResponse()
        response.content_type = 'text/event-stream'
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['Connection'] = 'keep-alive'
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Mcp-Session-Id, Origin'

        # Prepare response
        await response.prepare(request)
        self.active_streams[session_id] = response

        try:
            # Process the request through MCP server
            result = await self._process_mcp_request(data, session_id)

            # Send response via SSE
            await self._send_sse_event(response, 'response', result)

            # Keep stream open briefly for any additional messages
            await asyncio.sleep(0.1)

        except Exception as e:
            logger.error(f"Error processing SSE request: {e}")
            error_response = {
                'error': {'code': -32603, 'message': f"Internal error: {str(e)}"},
                'id': data.get('id')
            }
            await self._send_sse_event(response, 'response', error_response)
        finally:
            if session_id in self.active_streams:
                del self.active_streams[session_id]

        return response

    async def _handle_json_request(self, data: Dict, session_id: str) -> Response:
        """Handle request with direct JSON response"""
        try:
            result = await self._process_mcp_request(data, session_id)
            response = web.json_response(result)
            response.headers['Access-Control-Allow-Origin'] = '*'
            return response
        except Exception as e:
            logger.error(f"Error processing JSON request: {e}")
            error_response = {
                'error': {'code': -32603, 'message': f"Internal error: {str(e)}"},
                'id': data.get('id')
            }
            return web.json_response(error_response, headers={
                'Access-Control-Allow-Origin': '*'
            })

    async def _handle_notification(self, data: Dict, session_id: str):
        """Handle notification (no response expected)"""
        try:
            await self._process_mcp_request(data, session_id)
        except Exception as e:
            logger.error(f"Error processing notification: {e}")

    async def _process_mcp_request(self, data: Dict, session_id: str) -> Dict:
        """Process MCP request through the MCP server"""
        method = data.get('method', '')
        params = data.get('params', {})
        request_id = data.get('id')

        try:
            if method == 'tools/list':
                # Get tools from FastMCP server
                tools = []
                try:
                    # Access tools through the FastMCP server
                    if hasattr(self.mcp_server, '_tools') and self.mcp_server._tools:
                        for tool_name, tool_info in self.mcp_server._tools.items():
                            if isinstance(tool_info, dict) and 'function' in tool_info:
                                tool_func = tool_info['function']
                                tools.append({
                                    'name': tool_name,
                                    'description': tool_func.__doc__ or f"Tool: {tool_name}",
                                    'inputSchema': getattr(tool_func, '_input_schema', {
                                        'type': 'object',
                                        'properties': {},
                                        'required': []
                                    })
                                })
                            elif hasattr(tool_info, '__doc__'):
                                tools.append({
                                    'name': tool_name,
                                    'description': tool_info.__doc__ or f"Tool: {tool_name}",
                                    'inputSchema': {
                                        'type': 'object',
                                        'properties': {},
                                        'required': []
                                    }
                                })
                except Exception as e:
                    logger.error(f"Error accessing tools: {e}")

                return {
                    'result': {'tools': tools},
                    'id': request_id
                }

            elif method == 'tools/call':
                tool_name = params.get('name')
                arguments = params.get('arguments', {})

                # Get tool function from FastMCP server
                if tool_name in self.mcp_server._tools:
                    tool_func = self.mcp_server._tools[tool_name]

                    # Create a mock Context for the tool
                    class MockContext:
                        def __init__(self):
                            pass
                        def info(self, message):
                            logger.info(f"Tool info: {message}")
                        def error(self, message):
                            logger.error(f"Tool error: {message}")

                    # Call the tool function
                    if asyncio.iscoroutinefunction(tool_func):
                        result = await tool_func(MockContext(), **arguments)
                    else:
                        result = tool_func(MockContext(), **arguments)

                    return {
                        'result': {
                            'content': [{
                                'type': 'text',
                                'text': json.dumps(result, indent=2)
                            }]
                        },
                        'id': request_id
                    }
                else:
                    return {
                        'error': {'code': -32601, 'message': f"Tool not found: {tool_name}"},
                        'id': request_id
                    }

            elif method == 'resources/list':
                # List available resources
                return {
                    'result': {'resources': [
                        {
                            'uri': 'workspace://current',
                            'name': 'Current Workspace',
                            'description': 'Information about the current CadQuery workspace',
                            'mimeType': 'application/json'
                        }
                    ]},
                    'id': request_id
                }

            elif method == 'resources/read':
                # Read a resource
                uri = params.get('uri', '')
                if uri.startswith('workspace://'):
                    workspace_info = self.mcp_server._resources.get('workspace://current')
                    if workspace_info:
                        return {
                            'result': {
                                'contents': [{
                                    'uri': uri,
                                    'mimeType': 'application/json',
                                    'text': workspace_info()
                                }]
                            },
                            'id': request_id
                        }

                return {
                    'error': {'code': -32602, 'message': f"Resource not found: {uri}"},
                    'id': request_id
                }

            elif method == 'prompts/list':
                # List available prompts
                return {
                    'result': {'prompts': []},
                    'id': request_id
                }

            elif method == 'initialize':
                # Initialize connection
                return {
                    'result': {
                        'protocolVersion': '2025-06-18',
                        'capabilities': {
                            'tools': {
                                'listChanged': True
                            },
                            'resources': {
                                'listChanged': True
                            },
                            'prompts': {
                                'listChanged': True
                            },
                            'logging': {}
                        },
                        'serverInfo': {
                            'name': 'CadQuery MCP Server',
                            'version': '1.0.0'
                        }
                    },
                    'id': request_id
                }

            else:
                return {
                    'error': {'code': -32601, 'message': f"Method not found: {method}"},
                    'id': request_id
                }

        except Exception as e:
            logger.error(f"Error processing MCP request: {e}")
            return {
                'error': {'code': -32603, 'message': f"Internal error: {str(e)}"},
                'id': request_id
            }

    async def _send_sse_event(self, response: StreamResponse, event_type: str, data: Any):
        """Send an event via SSE"""
        event_data = json.dumps(data, ensure_ascii=False)
        message = f"event: {event_type}\ndata: {event_data}\n\n"
        await response.write(message.encode('utf-8'))
        await response.drain()

    async def _send_sse_ping(self, response: StreamResponse):
        """Send a keep-alive ping via SSE"""
        await response.write(b": ping\n\n")
        await response.drain()

async def create_http_app(mcp_server):
    """Create aiohttp application for MCP HTTP transport"""
    transport = HTTPMCPTransport(mcp_server)

    app = web.Application()

    # Main MCP endpoint - handles both POST and GET
    app.router.add_route('POST', '/mcp', transport.handle_mcp_request)
    app.router.add_route('GET', '/mcp', transport.handle_mcp_stream)
    app.router.add_route('OPTIONS', '/mcp', transport.handle_options)

    # Health check endpoint
    async def health_check(request):
        return web.json_response({
            'status': 'healthy',
            'server': 'CadQuery MCP Server',
            'transport': 'HTTP'
        })

    app.router.add_get('/health', health_check)

    # Server info endpoint
    async def server_info(request):
        return web.json_response({
            'name': 'CadQuery MCP Server',
            'version': '1.0.0',
            'transport': 'HTTP with SSE',
            'endpoints': {
                'mcp': '/mcp',
                'health': '/health'
            }
        })

    app.router.add_get('/', server_info)
    app.router.add_get('/info', server_info)

    return app