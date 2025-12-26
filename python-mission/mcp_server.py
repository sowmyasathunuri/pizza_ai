
import sys
import json
import yaml
import asyncio
import argparse
import requests
from typing import Dict, Any, List, Optional

# Protocol Definitions
LIST_TOOLS_REQUEST = "users/listTools" 

JSONRPC_VERSION = "2.0"

class MCPStdioServer:
    def __init__(self, spec_path: str, backend_url: str):
        self.spec_path = spec_path
        self.backend_url = backend_url
        self.tools = []
        self._load_spec()

    def _load_spec(self):
        with open(self.spec_path, 'r', encoding='utf-8') as f:
            spec = yaml.safe_load(f)
        
        # Transform OpenAPI paths to MCP Tools
        for path, methods in spec.get('paths', {}).items():
            for method, op in methods.items():
                if method not in ['get', 'post', 'put', 'delete']:
                    continue
                
                tool_name = op.get('operationId')
                if not tool_name:
                    continue
                
                # Build Input Schema
                input_schema = {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
                
                # Parameters
                params = op.get('parameters', [])
                for p in params:
                    p_name = p['name']
                    p_req = p.get('required', False)
                    p_schema = p.get('schema', {"type": "string"})
                    input_schema['properties'][p_name] = p_schema
                    if p_req:
                        input_schema['required'].append(p_name)
                        
                # Body (simplify: assume application/json)
                if 'requestBody' in op:
                    content = op['requestBody'].get('content', {}).get('application/json', {})
                    schema = content.get('schema', {})
                    if schema.get('type') == 'object':
                        for prop, prop_schema in schema.get('properties', {}).items():
                            input_schema['properties'][prop] = prop_schema
                        if 'required' in schema:
                            input_schema['required'].extend(schema['required'])

                self.tools.append({
                    "name": tool_name,
                    "description": op.get('description', ''),
                    "inputSchema": input_schema,
                    # Metadata for execution
                    "__method": method.upper(),
                    "__path": path
                })

    def run(self):
        # Determine valid tools list for initial handshake if needed
        # We listen for lines on stdin
        for line in sys.stdin:
            try:
                request = json.loads(line)
                self.handle_request(request)
            except json.JSONDecodeError:
                continue
            except Exception as e:
                self.send_error(None, -32603, str(e))

    def handle_request(self, request: Dict[str, Any]):
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            self.send_response(req_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "python-pizza-bckend",
                    "version": "1.0.0"
                }
            })
            return

        if method == "tools/list":
            # Sanitize tools to remove internal metadata
            public_tools = []
            for t in self.tools:
                pt = t.copy()
                del pt["__method"]
                del pt["__path"]
                public_tools.append(pt)
            
            self.send_response(req_id, {
                "tools": public_tools
            })
            return

        if method == "tools/call":
            name = params.get("name")
            args = params.get("arguments") or {}
            
            tool = next((t for t in self.tools if t["name"] == name), None)
            if not tool:
                self.send_error(req_id, -32601, f"Tool {name} not found")
                return
            
            # Execute HTTP Request
            try:
                result = self._execute_tool(tool, args)
                self.send_response(req_id, {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(result) # Keep it simple, return JSON string
                        }
                    ]
                })
            except Exception as e:
                self.send_response(req_id, {
                    "isError": True,
                    "content": [{"type": "text", "text": str(e)}]
                })
            return

        # Notifications or unsupported
        # If it's not a notification (has id), send error
        if req_id is not None:
             self.send_error(req_id, -32601, "Method not found")

    def _execute_tool(self, tool: Dict, args: Dict) -> Any:
        method = tool["__method"]
        path = tool["__path"]
        
        # Replace path parameters
        # Simple extraction: if path has {param}, look in args
        url = self.backend_url + path
        for key, value in args.items():
            if f"{{{key}}}" in url:
                url = url.replace(f"{{{key}}}", str(value))
        
        # Prepare body/query
        # For simplicity in this mission:
        # GET -> args are query params (excluding path params)
        # POST -> args are body (excluding path params)
        
        request_kws = {}
        if method == "GET":
            # Filter args that were net used in path
            # This is a naive implementation, robust one would check schema
            query_params = {k:v for k,v in args.items() if str(v) not in url} 
            if query_params:
                request_kws["params"] = query_params
        elif method == "POST":
            # Assume all remaining args are body
             # Naive implementation
            body = {k:v for k,v in args.items() if str(v) not in url}
            request_kws["json"] = body
            
        # Logging
        sys.stderr.write(f"[MCP] {method} {url}\n")
        sys.stderr.flush()

        try:
            response = requests.request(method, url, **request_kws)
            try:
                return response.json()
            except:
                return response.text
        except requests.exceptions.ConnectionError:
            err_msg = f"Error: Could not connect to Pizza API at {url}. Is the backend running?"
            sys.stderr.write(err_msg + "\n")
            return {"error": err_msg}
        except Exception as e:
            return {"error": str(e)}

    def send_response(self, req_id, result):
        msg = {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": result
        }
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()

    def send_error(self, req_id, code, message):
        msg = {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": code,
                "message": message
            }
        }
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", default="pizza-api.yaml")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    
    server = MCPStdioServer(args.spec, args.url)
    server.run()
