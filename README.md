# Mission Pizza AI Project

This project demonstrates an AI-ready architecture where a frontend communicates with an AI Agent, which in turn orchestrates tools (via MCP) to interact with a legacy backend API.

## Project Structure
- **python-mission/**: Contains the Python backend logic.
  - `api.py`: A simulated "Legacy" Pizza Ordering API (FastAPI).
  - `mcp_server.py`: An MCP (Model Context Protocol) server wrapping the Pizza API.
  - `agent_server.py`: The "Backend for Frontend" that hosts the AI Agent and exposes endpoints for the React frontend.
- **pizza-frontend/**: A Modern React application for the user interface.

## Prerequisites
- **Python 3.10+**
- **Node.js 18+**
- **Groq API Key**: You need an API key from [Groq Console](https://console.groq.com/).

## Initial Setup

1. **Environment Variables**
   Create a `.env` file in the root directory (`AI_Pizza/`) if it doesn't exist, and add your API key:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

2. **Install Backend Dependencies**
   ```bash
   cd python-mission
   pip install -r requirements.txt
   cd ..
   ```

3. **Install Frontend Dependencies**
   ```bash
   cd pizza-frontend
   npm install
   cd ..
   ```

## Running the Project

You will need to open **3 separate terminal windows** to run the full system.

### Terminal 1: Start the Legacy Pizza API
This simulates the existing backend system we are integrating with.
```bash
cd python-mission
python api.py
```
*   **Status**: Should be running on `http://localhost:8000` (Docs at `/docs`)

### Terminal 2: Start the AI Agent Server
This server acts as the bridge between the Frontend and the AI/MCP logic.
```bash
cd python-mission
python agent_server.py
```
*   **Status**: Should be running on `http://localhost:5000`

### Terminal 3: Start the Frontend
The user interface.
```bash
cd pizza-frontend
npm run dev
```
*   **Status**: Should be running on `http://localhost:5173`

## Usage
1.  Open your browser to `http://localhost:5173`.
2.  Use the chat interface to order pizza.
    *   *Example*: "Hi, can you show me the menu?"
    *   *Example*: "I want a pepperoni pizza."
3.  The Agent will use the MCP tools to fetch data from the API (Terminal 1) and respond to you.

## Troubleshooting
- **Port Conflicts**: Ensure ports 8000, 5000, and 5173 are free.
- **API Key**: Ensure `GROQ_API_KEY` is set correctly in the `.env` file.
- **Connection Errors**: If the frontend says "Network error", check if `agent_server.py` (Terminal 2) is running and accessible.
