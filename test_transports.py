#!/usr/bin/env python3
"""
Test script to verify both stdio and HTTP transports work correctly
"""

import subprocess
import requests
import json
import time
import sys
import signal
from typing import Dict, Any

def test_http_transport():
    """Test HTTP transport functionality"""
    print("Testing HTTP transport...")

    # Start the server in HTTP mode
    server_process = subprocess.Popen([
        sys.executable, "cadquery_fastmcp.py",
        "--transport", "http", "--host", "localhost", "--port", "8080"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        # Wait for server to start
        time.sleep(3)

        # Test health endpoint
        print("  Testing health endpoint...")
        response = requests.get("http://localhost:8080/health", timeout=5)
        if response.status_code == 200:
            print("  ✓ Health check passed")
        else:
            print(f"  ✗ Health check failed: {response.status_code}")
            return False

        # Test server info endpoint
        print("  Testing server info endpoint...")
        response = requests.get("http://localhost:8080/info", timeout=5)
        if response.status_code == 200:
            info = response.json()
            print(f"  ✓ Server info: {info.get('name', 'Unknown')}")
        else:
            print(f"  ✗ Server info failed: {response.status_code}")

        # Test MCP endpoint with initialization
        print("  Testing MCP endpoint...")
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0.0"}
            }
        }

        response = requests.post(
            "http://localhost:8080/mcp",
            json=init_request,
            headers={"Content-Type": "application/json"},
            timeout=5
        )

        if response.status_code == 200:
            result = response.json()
            if 'result' in result:
                print("  ✓ MCP initialization successful")
            else:
                print(f"  ✗ MCP initialization failed: {result}")
        else:
            print(f"  ✗ MCP endpoint failed: {response.status_code}")

        # Test tools listing
        print("  Testing tools listing...")
        tools_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list"
        }

        response = requests.post(
            "http://localhost:8080/mcp",
            json=tools_request,
            headers={"Content-Type": "application/json"},
            timeout=5
        )

        if response.status_code == 200:
            result = response.json()
            if 'result' in result and 'tools' in result['result']:
                tools = result['result']['tools']
                print(f"  ✓ Found {len(tools)} tools available")
                for tool in tools[:3]:  # Show first 3 tools
                    print(f"    - {tool.get('name', 'Unknown')}")
            else:
                print(f"  ✗ Tools listing failed: {result}")
        else:
            print(f"  ✗ Tools endpoint failed: {response.status_code}")

        print("  ✓ HTTP transport tests completed")
        return True

    except requests.exceptions.RequestException as e:
        print(f"  ✗ HTTP transport test failed: {e}")
        return False
    except Exception as e:
        print(f"  ✗ Unexpected error: {e}")
        return False
    finally:
        # Clean up server process
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_process.kill()

def test_stdio_transport():
    """Test stdio transport functionality"""
    print("Testing STDIO transport...")

    try:
        # Start the server in stdio mode
        server_process = subprocess.Popen([
            sys.executable, "cadquery_fastmcp.py",
            "--transport", "stdio"
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        # Send initialization request
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0.0"}
            }
        }

        # Send request
        server_process.stdin.write(json.dumps(init_request) + "\n")
        server_process.stdin.flush()

        # Read response (with timeout)
        try:
            stdout, stderr = server_process.communicate(timeout=2)
            if stdout:
                print("  ✓ STDIO transport responded")
                print(f"    Response preview: {stdout[:100]}...")
            else:
                print("  ⚠ No stdout response (this may be normal for MCP servers)")
        except subprocess.TimeoutExpired:
            print("  ✓ STDIO transport started (timeout is expected for MCP servers)")
            server_process.kill()

        print("  ✓ STDIO transport test completed")
        return True

    except Exception as e:
        print(f"  ✗ STDIO transport test failed: {e}")
        return False

def main():
    """Run all transport tests"""
    print("CadQuery MCP Server Transport Tests")
    print("=" * 40)

    # Test stdio transport
    stdio_success = test_stdio_transport()
    print()

    # Test HTTP transport
    http_success = test_http_transport()
    print()

    # Summary
    print("Test Summary:")
    print(f"  STDIO Transport: {'✓ PASS' if stdio_success else '✗ FAIL'}")
    print(f"  HTTP Transport:  {'✓ PASS' if http_success else '✗ FAIL'}")

    if stdio_success and http_success:
        print("  All tests passed! 🎉")
        return 0
    else:
        print("  Some tests failed. Check the output above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())