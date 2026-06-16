import { useState, useEffect } from 'react';
import axios from 'axios';
import { useProject } from '../ProjectContext';

export default function QueryAgent() {
  const { activeProject } = useProject();
  const [messages, setMessages] = useState<{role: 'user'|'agent', content: string, cypher?: string, raw?: any}[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setMessages([]);
  }, [activeProject?.project_name]);

  const sendMessage = async (q: string) => {
    if(!q.trim()) return;
    const newMsg = {role: 'user' as const, content: q};
    setMessages(prev => [...prev, newMsg]);
    setInput('');
    setLoading(true);

    try {
      const history = messages.map(m => m.content); // simple flat history 
      const context = [];
      for(let i=0; i<history.length; i+=2){
        if(history[i+1]) context.push([history[i], history[i+1]]);
      }

      const res = await axios.post('/api/query', { question: q, context });
      setMessages(prev => [...prev, {
        role: 'agent',
        content: res.data.error || res.data.answer,
        cypher: res.data.cypher_query,
        raw: res.data.raw_results
      }]);
    } catch (e: any) {
      setMessages(prev => [...prev, { role: 'agent', content: e.message }]);
    } finally {
      setLoading(false);
    }
  };

  const suggestions = [
    "Which requirements have no implementing code?",
    "What breaks if I change parse_pipeline?",
    "Show me all untested requirements",
    "How many requirements are covered overall?",
    "Which functions implement authentication?"
  ];

  return (
    <div className="flex flex-col h-full bg-card rounded-lg border border-border">
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-gray-500">
            <h2 className="text-xl mb-4">UKG Query Agent</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {suggestions.map(s => (
                <button key={s} onClick={() => sendMessage(s)} className="p-3 bg-bg hover:bg-border rounded text-sm text-left">
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[70%] p-4 rounded-lg ${m.role === 'user' ? 'bg-primary text-white' : 'bg-bg border border-border'}`}>
              <div className="whitespace-pre-wrap">{m.content}</div>
              {m.cypher && (
                <details className="mt-4 pt-2 border-t border-border">
                  <summary className="text-xs text-gray-400 cursor-pointer hover:text-white">View Cypher Query</summary>
                  <pre className="text-xs bg-black p-2 mt-2 rounded overflow-x-auto text-blue">{m.cypher}</pre>
                </details>
              )}
            </div>
          </div>
        ))}
        {loading && <div className="text-gray-500">Agent is thinking...</div>}
      </div>
      
      <div className="p-4 border-t border-border">
        <form onSubmit={e => { e.preventDefault(); sendMessage(input); }} className="flex gap-2">
          <input 
            type="text" 
            value={input} 
            onChange={e => setInput(e.target.value)} 
            placeholder="Ask a question about the codebase..."
            className="flex-1 bg-bg border border-border rounded px-4 py-2 text-white focus:outline-none focus:border-primary"
            disabled={loading}
          />
          <button type="submit" disabled={loading} className="px-6 py-2 bg-primary hover:bg-primary/80 rounded text-white disabled:opacity-50">
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
