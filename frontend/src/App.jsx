import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { Search, Loader, FileText, Activity, Zap, BookOpen } from 'lucide-react';

function App() {
  const [query, setQuery] = useState('');
  const [mode, setMode] = useState('quick'); // 'quick' or 'research'
  const [logs, setLogs] = useState([]);
  const [report, setReport] = useState(null);
  const [isResearching, setIsResearching] = useState(false);
  const ws = useRef(null);

  useEffect(() => {
    // Establish WebSocket connection
    ws.current = new WebSocket(`ws://${window.location.host}/ws`);

    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'log') {
        setLogs(prev => [...prev, { ...data, timestamp: new Date() }]);
      } else if (data.type === 'status') {
        setLogs(prev => [...prev, { ...data, timestamp: new Date(), isStatus: true }]);
      } else if (data.type === 'result') {
        setReport(data.report);
        setIsResearching(false);
      }
    };

    return () => {
      ws.current.close();
    };
  }, []);

  const handleResearch = async () => {
    if (!query.trim()) return;
    setIsResearching(true);
    setLogs([]);
    setReport(null);

    try {
      await fetch('/api/research', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query, mode }),
      });
    } catch (error) {
      console.error('Error starting research:', error);
      setIsResearching(false);
    }
  };

  return (
    <div className="min-h-screen p-8 max-w-5xl mx-auto">
      <header className="mb-10 text-center">
        <h1 className="text-4xl font-bold mb-2 text-indigo-900">Research Agent</h1>
        <p className="text-gray-600">Your AI-powered research assistant</p>
      </header>

      {/* Search Input */}
      <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
        <div className="flex flex-col gap-4">
          <div className="flex gap-4">
            <input
              type="text"
              className="flex-1 border border-gray-300 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              placeholder="What would you like to research today?"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleResearch()}
              disabled={isResearching}
            />
            <button
              className={`bg-indigo-600 text-white px-6 py-3 rounded-lg font-semibold flex items-center gap-2 hover:bg-indigo-700 transition-colors ${isResearching ? 'opacity-50 cursor-not-allowed' : ''}`}
              onClick={handleResearch}
              disabled={isResearching}
            >
              {isResearching ? <Loader className="animate-spin" /> : <Search />}
              Research
            </button>
          </div>
          
          {/* Mode Selection */}
          <div className="flex gap-4 justify-center">
            <button
              onClick={() => setMode('quick')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg border transition-all ${mode === 'quick' ? 'bg-indigo-50 border-indigo-500 text-indigo-700 ring-1 ring-indigo-500' : 'border-gray-200 text-gray-600 hover:bg-gray-50'}`}
            >
              <Zap size={18} />
              <div className="text-left">
                <div className="font-semibold text-sm">Quick Mode</div>
                <div className="text-xs opacity-75">Fast answers (&lt;5s)</div>
              </div>
            </button>
            <button
              onClick={() => setMode('research')}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg border transition-all ${mode === 'research' ? 'bg-indigo-50 border-indigo-500 text-indigo-700 ring-1 ring-indigo-500' : 'border-gray-200 text-gray-600 hover:bg-gray-50'}`}
            >
              <BookOpen size={18} />
              <div className="text-left">
                <div className="font-semibold text-sm">Research Mode</div>
                <div className="text-xs opacity-75">Deep dive (30s+)</div>
              </div>
            </button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {/* Logs / Progress Panel */}
        <div className="md:col-span-1 space-y-4">
          <div className="bg-white rounded-xl shadow p-4 h-[600px] flex flex-col">
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2 border-b pb-2">
              <Activity className="text-indigo-500" />
              Live Activity
            </h2>
            <div className="flex-1 overflow-y-auto space-y-3 pr-2 custom-scrollbar">
              {logs.length === 0 && !isResearching && (
                <div className="text-gray-400 text-center mt-10 text-sm">
                  Waiting for task...
                </div>
              )}
              {logs.map((log, idx) => (
                <div key={idx} className={`text-sm p-2 rounded ${log.isStatus ? 'bg-blue-50 text-blue-800 border border-blue-100' : 'text-gray-700 bg-gray-50'}`}>
                  <span className="text-xs text-gray-400 block mb-1">
                    {new Date(log.timestamp).toLocaleTimeString()}
                  </span>
                  {log.message}
                </div>
              ))}
              {isResearching && logs.length > 0 && (
                <div className="flex justify-center py-2">
                  <span className="relative flex h-3 w-3">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-3 w-3 bg-indigo-500"></span>
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Results Panel */}
        <div className="md:col-span-2">
          <div className="bg-white rounded-xl shadow p-8 min-h-[600px]">
            <h2 className="text-xl font-semibold mb-6 flex items-center gap-2 border-b pb-2">
              <FileText className="text-green-600" />
              Research Report
            </h2>
            
            {report ? (
              <article className="prose prose-indigo max-w-none">
                <ReactMarkdown>{report}</ReactMarkdown>
              </article>
            ) : (
              <div className="flex flex-col items-center justify-center h-[400px] text-gray-400">
                {isResearching ? (
                  <>
                    <Loader className="w-12 h-12 animate-spin mb-4 text-indigo-300" />
                    <p>Synthesizing information...</p>
                  </>
                ) : (
                  <p>Submit a query to generate a report.</p>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default App
