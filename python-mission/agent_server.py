import os
import sys
import json
import subprocess
import asyncio
from typing import List, Optional, Dict, Any
from pathlib import Path
from fastapi import FastAPI, HTTPException
import uvicorn
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
# Get the absolute path of the script's directory (python-mission)
script_dir = Path(__file__).resolve().parent
# The .env file is in the parent directory (AI_Pizza)
env_path = script_dir.parent / '.env'
load_dotenv(dotenv_path=env_path)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
print(f"Loading .env from: {env_path}")
if env_path.exists():
    print(f".env file exists.")
else:
    print(f".env file DOES NOT exist.")

if not GROQ_API_KEY:
    print(f"Error: GROQ_API_KEY not found in .env (checked path: {env_path})")
else:
    print(f"GROQ_API_KEY loaded: {GROQ_API_KEY[:4]}...")

client = Groq(api_key=GROQ_API_KEY)
MODEL = "llama-3.3-70b-versatile" # Using a capable model


app = FastAPI()


# Allow CORS for React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, specify domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"

class ChatResponse(BaseModel):
    response: str
    tool_calls: List[Dict[str, Any]] = []

class Agent:
    def __init__(self):
        self.process = None
        self.tools = []
        self.history = [
            {"role": "system", "content": "You are a specialized Pizza Ordering Agent for Mission Pizza. "
                                          "You are friendly, professional, and efficient. "
                                          "You can check the menu and place orders using the provided tools. "
                                          "When placing an order, confirm the details with the user first unless they are explicit. "
                                          "If you place an order successfully, give them the order ID and ETA."}
        ]
        self._start_mcp_server()
        self._load_tools()

    def _start_mcp_server(self):
        print("Starting MCP Server subprocess...")
        # Assumes mcp_server.py is in the same directory
        mcp_script = Path(__file__).parent / "mcp_server.py"
        cwd = Path(__file__).parent # Run in valid directory
        
        self.process = subprocess.Popen(
            [sys.executable, str(mcp_script)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=sys.stderr,
            text=True,
            encoding='utf-8',
            cwd=str(cwd)
        )
        self._send_jsonrpc("initialize", req_id=1)
        resp = self._read_response()
        print("MCP Init:", resp)

    def _send_jsonrpc(self, method, params=None, req_id=1):
        msg = {"jsonrpc": "2.0", "method": method, "id": req_id}
        if params:
            msg["params"] = params
        try:
            self.process.stdin.write(json.dumps(msg) + "\n")
            self.process.stdin.flush()
        except Exception as e:
            print(f"Error writing to MCP: {e}")

            raise e

    def _read_response(self):
        line = self.process.stdout.readline()
        if not line:

            return None
        return json.loads(line)

    def _load_tools(self):
        self._send_jsonrpc("tools/list", req_id=2)
        resp = self._read_response()
        mcp_tools = resp.get("result", {}).get("tools", [])
        
        self.tools = []
        for t in mcp_tools:
            self.tools.append({
                "type": "function",
                "function": {
                    "name": t['name'],
                    "description": t['description'],
                    "parameters": t['inputSchema']
                }
            })
        print(f"Loaded {len(self.tools)} tools.")

    def chat(self, user_message: str):
        self.history.append({"role": "user", "content": user_message})
        
        response_text = ""
        tool_calls_log = []
        
        # Agent Loop
        MAX_TURNS = 5
        for _ in range(MAX_TURNS):
            completion = client.chat.completions.create(
                model=MODEL,
                messages=self.history,
                tools=self.tools,
                tool_choice="auto"
            )
            
            msg = completion.choices[0].message
            self.history.append(msg)
            
            if msg.content:
                response_text = msg.content

            if msg.tool_calls:
                for tc in msg.tool_calls:
                    fn_name = tc.function.name
                    args = json.loads(tc.function.arguments)
                    tool_calls_log.append({"name": fn_name, "args": args})
                    
                    # Execute
                    print(f"Calling tool: {fn_name}")
                    self._send_jsonrpc("tools/call", {"name": fn_name, "arguments": args}, req_id=3)
                    mcp_resp = self._read_response()
                    print(f"DEBUG MCP RAW RESPONSE: {mcp_resp}")
                    
                    if not mcp_resp:
                        content = "Error: No response from MCP"
                    else:
                        content = mcp_resp.get("result", {}).get("content", [{"text": "Error"}])[0]["text"]
                    
                    self.history.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": content
                    })
            else:
                # No more tools, just text response
                break
        
        return response_text, tool_calls_log

# Singleton Agent
# We need to make sure we don't init this on import if this is run by uvicorn workers, 
# but for this script we usually run it as main or global.
# There is a risk of multiple workers (if using multiple workers) having separate agents/processes.
# For this demo, we use 1 worker.

agent = Agent()

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    try:
        print(f"Received chat message: {req.message}")
        resp_text, tools = agent.chat(req.message)
        print(f"Chat response: {resp_text[:50]}...")
        return {"response": resp_text, "tools_used": tools}
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error processing chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)
