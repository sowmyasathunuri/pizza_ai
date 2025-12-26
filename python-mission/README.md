
# Python Mission Pizza

This folder contains the Python implementation of the Mission Pizza project, using **FastAPI**, **MCP (Custom Python Implementation)**, and **Groq** for AI Agents.

## Prerequisites
*   Python 3.8+
*   `pip`
*   A `.env` file in the parent directory with `GROQ_API_KEY`.

## Setup
1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Usage

### 1. Start the Backend API
The agents need the Pizza API to be running to interact with it.
Open a terminal and run:
```bash
python api.py
```
*Port 8000 must be free.*

### 2. Run the Agents
Open a **new terminal** and run the agent simulation:
```bash
python agent_simulation.py
```

## How It Works
1.  **`api.py`**: A `FastAPI` application running on localhost:8000. It serves the pizza menu and handles orders in memory.
2.  **`mcp_server.py`**: An adapter that reads `pizza-api.yaml` and exposes the API endpoints as tools via a JSON-RPC-like protocol over StdIn/StdOut.
3.  **`agent_simulation.py`**:
    *   Loads your `GROQ_API_KEY`.
    *   Starts `mcp_server.py` as a subprocess.
    *   Uses `llama3-70b-8192` to "look at the menu" (via MCP tool list_menu) and "place an order" (via MCP tool place_order).
    *   Demonstrates chaining of thought and tool use.
