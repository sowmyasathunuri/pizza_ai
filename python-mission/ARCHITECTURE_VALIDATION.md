# Mission Pizza: MCP Architecture Validation

This document outlines how the **Mission Pizza** project fulfills the requirements of the "Make Pizza AI-Ready" challenge, specifically focusing on the implementation of the **Model Context Protocol (MCP)**.

## 1. OpenAPI to MCP Automation

### Requirement
> *"Create a system that ingests an OpenAPI spec and automatically produces an MCP server."*

### Implementation
**File:** `python-mission/mcp_server.py`

*   **Ingestion:** The system dynamically loads the `pizza-api.yaml` file at startup. It does not use hardcoded tools; it learns them from the file.
    ```python
    # mcp_server.py
    def _load_spec(self):
        with open(self.spec_path, 'r') as f:
            spec = yaml.safe_load(f)
    ```
*   **Automation:** The `MCPStdioServer` class automatically iterates through every path (e.g., `/menu`, `/orders`) defined in the YAML and converts them into executable functions.

## 2. Tool Definitions & Structured Context

### Requirement
> *"Tool definitions, Structured context, Endpoint-to-tool mapping."*

### Implementation
**File:** `python-mission/mcp_server.py`

The system maps API endpoints to MCP Tools using the `operationId` field from the OpenAPI spec.

*   **Endpoint-to-Tool Mapping:**
    *   **OpenAPI:** `/menu` (GET) -> `operationId: list_menu`
    *   **MCP Tool:** `list_menu`
*   **Structured Context (Schema generation):**
    The code parses `parameters` and `requestBody` from the YAML to build a strict JSON Schema for the tool. This ensures the AI Agent knows exactly what arguments (like `customer_name` or `items`) are required.
    ```python
    # mcp_server.py
    self.tools.append({
        "name": tool_name,          # e.g., "place_order"
        "inputSchema": input_schema, # Derived from OpenAPI parameters
        "__method": method.upper(),  # Stores logic for execution
        "__path": path
    })
    ```

## 3. Running the MCP Server (The "Gateway")

### Requirement
> *"Run at least one generated MCP server. The pizza API is your proof-of-concept."*

### Implementation
**Architecture:** Standard Input/Output (Stdio)

The `mcp_server.py` script acts as a standalone server. It does not just run functions; it listens for **JSON-RPC 2.0** messages over the command line (stdin/stdout). This is the standard way local MCP servers communicate.
*   **The Proof of Concept:** We use `pizza-api.yaml` as the source, proving the system can handle real-world API definitions.

## 4. Agent Interaction via MCP (No Direct REST)

### Requirement
> *"Have agents interact with the MCP server. Not REST directly. Only via MCP tools."*

### Implementation
**File:** `python-mission/agent_simulation.py`

This is the most critical part of the architecture. The **Agent** (the AI brain) is completely decoupled from the **Backend** (the Pizza API).

1.  **Isolation:** The Agent script (`agent_simulation.py`) **does not** import `requests` or `api.py`. It has zero knowledge of how to make an HTTP call.
2.  **Discovery:** The Agent asks the MCP Server: *"What tools do you have?"* (`tools/list`).
3.  **Execution via Protocol:**
    *   **Agent Decision:** "I want to place an order."
    *   **Action:** The Agent sends a text message to the MCP Server:
        ```json
        {
          "jsonrpc": "2.0",
          "method": "tools/call",
          "params": { "name": "place_order", "arguments": { ... } }
        }
        ```
    *   **Result:** The MCP Server receives this, performs the actual REST call to the backend, and returns the result text to the Agent.

### Summary Diagram
```
[ AI Agent ]  <-- JSON-RPC Messages -->  [ MCP Server ]  <-- HTTP requests -->  [ Pizza API ]
(Thinking)       (Protocol Layer)        (Translation)       (Backend)
```

This strictly adheres to the requirement: the Agent interacts **only via MCP tools**, never directly with REST.
