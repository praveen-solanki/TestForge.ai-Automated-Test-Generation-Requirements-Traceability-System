import { useState } from 'react';
import axios from 'axios';

export default function ImpactAnalysis() {
  const { activeProject } = useProject();
  const [fnName, setFnName] = useState('');
  const [hops, setHops] = useState(3);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<any>(null);

  useEffect(() => {
    setResults(null);
    setFnName('');
  }, [activeProject?.project_name]);

  const analyze = async () => {
    setLoading(true);
    try {
      const res = await axios.post('/api/impact', { function_name: fnName, max_hops: hops });
      setResults(res.data);
    } catch (e) {
      alert("Error analyzing impact. Check if function exists.");
    } finally {
      setLoading(false);
    }
  };

  const getRiskColor = (risk: string) => {
    if(risk === 'Critical') return 'bg-red text-white';
    if(risk === 'High') return 'bg-orange text-white';
    if(risk === 'Medium') return 'bg-yellow text-black';
    return 'bg-green text-white';
  };

  return (
    <div className="space-y-6">
      <div className="bg-card p-6 border border-border rounded-lg shadow-sm">
        <h2 className="text-lg font-semibold mb-4">Spec-Aware Impact Analysis</h2>
        <div className="flex gap-4 items-end">
          <div className="flex-1">
            <label className="block text-sm text-gray-400 mb-1">Function Name</label>
            <input 
              type="text" 
              value={fnName} 
              onChange={e => setFnName(e.target.value)} 
              placeholder="e.g. parse_pipeline"
              className="w-full bg-bg border border-border rounded px-4 py-2 text-white focus:border-primary focus:outline-none"
            />
          </div>
          <div className="w-32">
            <label className="block text-sm text-gray-400 mb-1">Max Hops: {hops}</label>
            <input 
              type="range" min="1" max="5" 
              value={hops} onChange={e => setHops(parseInt(e.target.value))}
              className="w-full"
            />
          </div>
          <button onClick={analyze} disabled={!fnName || loading} className="px-6 py-2 bg-primary hover:bg-primary/80 text-white rounded disabled:opacity-50">
            {loading ? 'Analyzing...' : 'Analyze Impact'}
          </button>
        </div>
      </div>

      {results && (
        <div className="space-y-6">
          <div className={`p-4 rounded-lg font-bold text-center ${getRiskColor(results.risk_level)}`}>
            {results.risk_level.toUpperCase()} RISK — {results.affected_requirements.length} Requirements Affected
          </div>

          <div className="grid grid-cols-2 gap-6">
            <div className="bg-card p-4 border border-border rounded-lg">
              <h3 className="font-semibold mb-4">Affected Functions</h3>
              <div className="overflow-y-auto max-h-96">
                <table className="w-full text-sm text-left">
                  <thead className="text-gray-400">
                    <tr><th className="pb-2">Name</th><th className="pb-2">Hops</th></tr>
                  </thead>
                  <tbody>
                    {results.affected_functions.map((f:any, i:number) => (
                      <tr key={i} className="border-t border-border">
                        <td className="py-2 text-blue">{f.name}</td>
                        <td className="py-2">{f.hops}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-card p-4 border border-border rounded-lg">
              <h3 className="font-semibold mb-4">Affected Requirements</h3>
              <div className="overflow-y-auto max-h-96">
                <table className="w-full text-sm text-left">
                  <thead className="text-gray-400">
                    <tr><th className="pb-2">ID</th><th className="pb-2">Description</th></tr>
                  </thead>
                  <tbody>
                    {results.affected_requirements.map((r:any, i:number) => (
                      <tr key={i} className="border-t border-border">
                        <td className="py-2 text-purple whitespace-nowrap align-top">{r.id}</td>
                        <td className="py-2 pl-2 text-gray-300">{r.description}</td>
                      </tr>
                    ))}
                    {results.affected_requirements.length === 0 && (
                      <tr><td colSpan={2} className="py-4 text-center text-gray-500">No requirements impacted</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
