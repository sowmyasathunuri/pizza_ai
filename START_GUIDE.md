# Mission Pizza AI System - Startup Guide

## Prerequisites
- Node.js (v18+)
- Python (v3.10+)
- Groq API Key in `.env`

## 1. Start the Pizza API (Backend)
This is the legacy system we are wrapping.
```bash
cd python-mission
python api.py
```
*Runs on port 8000.*

## 2. Start the AI Agent Server (BFF)
This server hosts the AI agent and connects the Frontend to the MCP server.
```bash
cd python-mission
python agent_server.py
```
*Runs on port 5000.*

## 3. Start the Frontend
The React Chat Interface.
```bash
cd pizza-frontend
npm run dev
```
*Runs on port 5173.*

## Usage
Open http://localhost:5173 to chat with the Pizza Agent.
Try saying: "I want to order a Margherita pizza."
