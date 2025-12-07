# AI Research Agent

This is a comprehensive web application that functions as an AI-powered research assistant.

## Features
- **Multi-step Research:** Breaks down queries into sub-tasks.
- **Parallel Execution:** Searches for multiple sub-topics simultaneously.
- **Real-time Updates:** Watch the agent's thought process via the live activity log.
- **Report Synthesis:** Generates a markdown report of findings.

## Setup

### Prerequisites
- Python 3.10+
- Node.js 18+

### 1. Backend
Navigate to `backend/` and install dependencies:
```bash
cd backend
pip install -r requirements.txt
```

**Configuration:**
Create a `.env` file in `backend/`:
```env
OPENAI_API_KEY=sk-... (your key here)
```
*Note: If no API key is provided, the agent runs in "Mock Mode", simulating the research process with dummy logic for demonstration.*

Run the server:
```bash
python main.py
```
(Runs on http://localhost:8000)

### 2. Frontend
Navigate to `frontend/` and install dependencies:
```bash
cd frontend
npm install
```

Run the development server:
```bash
npm run dev
```
(Runs on http://localhost:5173)

## Usage
1. Open the frontend URL.
2. Enter a research topic (e.g., "The future of solid state batteries").
3. Watch the logs as the agent plans, searches, and synthesizes.
4. Read the final report.
