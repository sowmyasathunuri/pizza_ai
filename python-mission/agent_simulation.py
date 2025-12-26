
import os
import sys
import json
import subprocess
import asyncio
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
from pathlib import Path

# Load environment variables
script_dir = Path(__file__).resolve().parent
env_path = script_dir.parent / '.env'
load_dotenv(dotenv_path=env_path)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    print("Error: GROQ_API_KEY not found in .env")
    sys.exit(1)

client = Groq(api_key=GROQ_API_KEY)
MODEL = "llama-3.1-8b-instant"

async def run_mcp_session():
    print("🚀 Starting Pizza Agent System (Multi-MCP)...")
    
    # helper to start a server
    def start_server(script_name):
        full_path = script_dir / script_name
        return subprocess.Popen(
            [sys.executable, str(full_path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=sys.stderr,
            text=True,
            cwd=str(script_dir)
        )

    # helper to speak JSON-RPC
    def send_rpc(proc, method, params=None, req_id=1):
        msg = {"jsonrpc": "2.0", "method": method, "id": req_id}
        if params:
            msg["params"] = params
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()

    def read_rpc(proc):
        line = proc.stdout.readline()
        if not line: return None
        return json.loads(line)

    def get_tools(proc):
        send_rpc(proc, "initialize", req_id=1)
        read_rpc(proc) # discard init response
        send_rpc(proc, "tools/list", req_id=2)
        resp = read_rpc(proc)
        tools = resp.get("result", {}).get("tools", [])
        return tools

    def execute_tool(proc, tool_name, args):
        send_rpc(proc, "tools/call", {"name": tool_name, "arguments": args}, req_id=3)
        resp = read_rpc(proc)
        if resp.get("error"):
            return f"Error: {resp['error']['message']}"
        content = resp.get("result", {}).get("content", [{"text": "Success"}])
        return content[0]["text"]

    pizza_proc = None
    cal_proc = None

    try:
        # 1. Start Servers
        print("🔌 Connecting to Pizza MCP Server...")
        pizza_proc = start_server("mcp_server.py")
        pizza_tools = get_tools(pizza_proc)
        print(f"   -> Loaded {len(pizza_tools)} pizza tools.")

        print("🔌 Connecting to Calendar MCP Server...")
        cal_proc = start_server("calendar_mcp.py")
        cal_tools = get_tools(cal_proc)
        print(f"   -> Loaded {len(cal_tools)} calendar tools.")

        # Convert to Groq Tools
        def convert_tools(mcp_tools):
            return [{
                "type": "function",
                "function": {
                    "name": t['name'],
                    "description": t['description'],
                    "parameters": t['inputSchema']
                }
            } for t in mcp_tools]

        groq_pizza_tools = convert_tools(pizza_tools)
        groq_cal_tools = convert_tools(cal_tools)

        # --- Phase 2: Ordering Agent ---
        print("\n🤖 [Ordering Agent] Activated.")
        history = [
            {"role": "system", "content": "You are a Pizza Ordering Agent. Use the provided tools to check the menu and place an order for a Margherita for 'Alice'. Upon success, state the Order ID."}
        ]
        
        # Turn 1: Order
        completion = client.chat.completions.create(
            model=MODEL, messages=history, tools=groq_pizza_tools, tool_choice="auto"
        )
        msg = completion.choices[0].message
        history.append(msg)

        order_details = "Unknown"

        if msg.tool_calls:
            for tc in msg.tool_calls:
                fn = tc.function.name
                args = json.loads(tc.function.arguments)
                print(f"   -> Calling {fn}({args}) on Pizza Server...")
                
                result = execute_tool(pizza_proc, fn, args)
                # print(f"      Result: {result}")
                
                history.append({"role": "tool", "tool_call_id": tc.id, "content": result})
                
                # Check if this was a placed order to capture ID for the next agent
                if fn == "place_order":
                    order_details = result

        # Turn 2: Summarize
        completion2 = client.chat.completions.create(
            model=MODEL, messages=history, tools=groq_pizza_tools
        )
        final_response = completion2.choices[0].message.content
        print(f"   -> Response: {final_response}")

        # --- Phase 3: Scheduling Agent ---
        print("\n🤖 [Scheduling Agent] Activated.")
        print(f"   -> Received hand-off: {order_details}")
        
        schedule_history = [
            {"role": "system", "content": f"You are a Scheduling Agent. context from previous agent: {order_details}. "
                                          "Schedule a 'Pizza Delivery' event based on the estimated time provided in the context. "
                                          "Current time is 12:00 PM. Assume the delivery takes 30 mins."}
        ]

        completion3 = client.chat.completions.create(
            model=MODEL, messages=schedule_history, tools=groq_cal_tools
        )
        msg3 = completion3.choices[0].message
        
        if msg3.tool_calls:
            for tc in msg3.tool_calls:
                fn = tc.function.name
                args = json.loads(tc.function.arguments)
                print(f"   -> Calling {fn}({args}) on Calendar Server...")
                
                result = execute_tool(cal_proc, fn, args)
                print(f"      Result: {result}")

        print("\n✅ Mission Complete: Multi-Agent, Multi-MCP execution successful.")

    finally:
        if pizza_proc: pizza_proc.kill()
        if cal_proc: cal_proc.kill()

if __name__ == "__main__":
    asyncio.run(run_mcp_session())

