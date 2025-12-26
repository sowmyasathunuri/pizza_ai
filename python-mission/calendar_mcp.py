import sys
import json
import uuid


EVENTS = []

class CalendarMCPServer:
    def __init__(self):
        self.tools = [
            {
                "name": "schedule_event",
                "description": "Schedule a new event in the calendar.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "summary": {"type": "string", "description": "Title of the event"},
                        "start_time": {"type": "string", "description": "ISO format start time"},
                        "duration_minutes": {"type": "integer", "description": "Duration in minutes"}
                    },
                    "required": ["summary", "start_time"]
                }
            },
            {
                "name": "list_events",
                "description": "List all scheduled events.",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        ]

    def run(self):
        # Stdio Loop
        for line in sys.stdin:
            try:
                request = json.loads(line)
                self.handle_request(request)
            except Exception as e:
                self.send_error(None, -32603, str(e))

    def handle_request(self, request):
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            self.send_response(req_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "mock-calendar-mcp", "version": "1.0.0"}
            })
            return

        if method == "tools/list":
            self.send_response(req_id, {"tools": self.tools})
            return

        if method == "tools/call":
            self.handle_tool_call(req_id, params)
            return
            
        # Fallback
        if req_id is not None:
             self.send_error(req_id, -32601, "Method not found")

    def handle_tool_call(self, req_id, params):
        name = params.get("name")
        args = params.get("arguments", {})

        if name == "schedule_event":
            summary = args.get("summary")
            start_time = args.get("start_time")
            event_id = f"evt_{uuid.uuid4().hex[:6]}"
            
            event = {"id": event_id, "summary": summary, "start_time": start_time}
            EVENTS.append(event)
            
            result_text = f"Confirmed. Event '{summary}' scheduled for {start_time}. ID: {event_id}"
            self.send_content_response(req_id, result_text)
            
        elif name == "list_events":
            result_text = json.dumps(EVENTS, indent=2)
            self.send_content_response(req_id, result_text)
            
        else:
            self.send_error(req_id, -32601, f"Tool {name} not found")

    def send_content_response(self, req_id, text_content):
        self.send_response(req_id, {
            "content": [{"type": "text", "text": text_content}]
        })

    def send_response(self, req_id, result):
        msg = {"jsonrpc": "2.0", "id": req_id, "result": result}
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()

    def send_error(self, req_id, code, message):
        msg = {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    server = CalendarMCPServer()
    server.run()
