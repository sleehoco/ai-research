import os
import json
import asyncio
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import httpx
from duckduckgo_search import DDGS
from openai import AsyncOpenAI

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Models ---

class ResearchRequest(BaseModel):
    query: str
    mode: str = "quick"  # "quick" or "research"

class ResearchResponse(BaseModel):
    status: str
    report: Optional[str] = None

# --- Connection Manager for WebSockets ---

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        for connection in self.active_connections:
            await connection.send_json(message)

manager = ConnectionManager()

# --- Tools ---

class SearchTool:
    def search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        raise NotImplementedError

class DuckDuckGoSearchTool(SearchTool):
    def search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
                return results
        except Exception as e:
            print(f"DDG Search error: {e}")
            return []

class KagiSearchTool(SearchTool):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://kagi.com/api/v0/search"

    def search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        try:
            headers = {"Authorization": f"Bot {self.api_key}"}
            params = {"q": query, "limit": max_results}
            with httpx.Client() as client:
                response = client.get(self.base_url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                # Kagi response format: {'data': [{'t': 1, 'rank': 1, 'url': '...', 'title': '...', 'snippet': '...'}, ...]}
                results = []
                for item in data.get("data", []):
                    # Filter for regular search results (t=1 usually)
                    if item.get("t") == 1: 
                        results.append({
                            "title": item.get("title", ""),
                            "href": item.get("url", ""),
                            "body": item.get("snippet", "")
                        })
                return results[:max_results]
        except Exception as e:
            print(f"Kagi Search error: {e}")
            return []

# --- LLM Service ---

class LLMService:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = None
        if self.api_key and self.api_key != "your_api_key_here":
            self.client = AsyncOpenAI(api_key=self.api_key)

    async def analyze_query(self, query: str, mode: str) -> List[str]:
        if not self.client:
            # Fallback mock logic if no API key
            count = 5 if mode == "research" else 2
            return [f"{query} aspect {i+1}" for i in range(count)]
        
        system_prompt = (
            "You are a senior research lead. Break down the user query into sub-questions for a "
            f"{'comprehensive, deep-dive' if mode == 'research' else 'brief, quick'} research report. "
            f"Generate {'4-6' if mode == 'research' else '2-3'} distinct search queries."
        )

        try:
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query}
                ]
            )
            content = response.choices[0].message.content or ""
            # Simple parsing assume lines or numbered list
            lines = [line.strip() for line in content.split('\n') if line.strip() and '?' in line]
            target_count = 5 if mode == "research" else 2
            return lines[:target_count] if lines else [f"{query} details"]
        except Exception as e:
            print(f"LLM Error: {e}")
            return [f"{query} overview"]

    async def synthesize_report(self, query: str, findings: List[Dict], mode: str) -> str:
        if not self.client:
            report = f"# Research Report ({mode.title()} Mode): {query}\n\n"
            report += "## Findings\n\n"
            for item in findings:
                report += f"### {item['topic']}\n"
                for res in item['results'][:2]:
                    report += f"- **{res['title']}**: {res['body']}\n"
                report += "\n"
            report += "\n*Generated by Mock LLM (No API Key provided)*"
            return report

        context = ""
        for item in findings:
            context += f"Topic: {item['topic']}\n"
            for res in item['results']:
                context += f"Source: {res['title']} - {res['body']}\n"
            context += "\n"

        system_prompt = (
            f"You are a research assistant writing a {'detailed, exhaustive' if mode == 'research' else 'concise'} report. "
            "Synthesize the provided findings into a coherent narrative. "
            "Use Markdown formatting. Cite sources where possible."
        )

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o", # Assuming gpt-4o or similar is available/desired
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Query: {query}\n\nFindings:\n{context}"}
                ]
            )
            return response.choices[0].message.content or "No content generated."
        except Exception as e:
            return f"Error synthesizing report: {e}"

# --- Orchestrator ---

class ResearchOrchestrator:
    def __init__(self):
        kagi_key = os.getenv("KAGI_API_KEY")
        if kagi_key and kagi_key != "your_kagi_key_here":
            print("Using Kagi Search")
            self.search_tool = KagiSearchTool(kagi_key)
        else:
            print("Using DuckDuckGo Search")
            self.search_tool = DuckDuckGoSearchTool()
            
        self.llm_service = LLMService()

    async def conduct_research(self, query: str, mode: str):
        await manager.broadcast({"type": "status", "message": f"Starting research on: {query} ({mode} mode)"})
        
        # 1. Plan
        await manager.broadcast({"type": "log", "message": f"Lead Agent: Analyzing query and planning subtasks for {mode} research..."})
        sub_questions = await self.llm_service.analyze_query(query, mode)
        await manager.broadcast({"type": "log", "message": f"Lead Agent: Identified sub-questions: {sub_questions}"})

        # 2. Execute Sub-agents (Parallel Search)
        tasks = []
        for q in sub_questions:
            tasks.append(self.research_subtopic(q))
        
        results = await asyncio.gather(*tasks)
        
        # 3. Synthesize
        await manager.broadcast({"type": "status", "message": "Synthesizing final report..."})
        findings = [{"topic": q, "results": r} for q, r in zip(sub_questions, results)]
        
        report = await self.llm_service.synthesize_report(query, findings, mode)
        
        await manager.broadcast({"type": "result", "report": report})
        await manager.broadcast({"type": "status", "message": "Research complete."})

    async def research_subtopic(self, sub_query: str) -> List[Dict]:
        await manager.broadcast({"type": "log", "message": f"Subagent: Searching for '{sub_query}'..."})
        # Simulate thinking time
        await asyncio.sleep(1) 
        results = self.search_tool.search(sub_query)
        await manager.broadcast({"type": "log", "message": f"Subagent: Found {len(results)} results for '{sub_query}'."})
        return results

orchestrator = ResearchOrchestrator()

# --- API Routes ---

@app.post("/api/research")
async def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(orchestrator.conduct_research, request.query, request.mode)
    return {"status": "Research started", "query": request.query, "mode": request.mode}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
