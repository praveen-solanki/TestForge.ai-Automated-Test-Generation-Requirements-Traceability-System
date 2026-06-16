import { useState, useEffect } from 'react';
import axios from 'axios';
import { useProject } from '../ProjectContext';

export default function Reports() {
  const { activeProject } = useProject();
  const [tab, setTab] = useState('ghosts');
  const [ghosts, setGhosts] = useState([]);
  const [drift, setDrift] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        if(tab === 'ghosts') {
          const res = await axios.get('/api/ghosts?limit=100');
          setGhosts(res.data.ghosts);
        } else if (tab === 'drift') {
          const res = await axios.get('/api/drift');
          setDrift(res.data.drifted);
        }
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [tab, activeProject?.project_name]);

  const genTest = async (reqId: string) => {
    alert(`Generating test for ${reqId} is not yet integrated in UI, but backend supports it!`);
  };

  return (
    <div className="bg-card border border-border rounded-lg h-full flex flex-col overflow-hidden">
      <div className="flex border-b border-border bg-bg">
        <button onClick={()=>setTab('ghosts')} className={`px-6 py-3 font-semibold ${tab==='ghosts' ? 'text-primary border-b-2 border-primary' : 'text-gray-400 hover:text-white'}`}>Ghost Nodes</button>
        <button onClick={()=>setTab('drift')} className={`px-6 py-3 font-semibold ${tab==='drift' ? 'text-primary border-b-2 border-primary' : 'text-gray-400 hover:text-white'}`}>Drift Detection</button>
      </div>
      
      <div className="flex-1 overflow-y-auto p-6">
        {loading ? <div className="text-gray-500">Loading...</div> : (
          tab === 'ghosts' ? (
            <div>
              <h2 className="text-xl font-semibold mb-4 text-red">{ghosts.length} Unimplemented Requirements</h2>
              <table className="w-full text-sm text-left">
                <thead className="bg-bg text-gray-400">
                  <tr>
                    <th className="p-3 rounded-tl-lg">ID</th>
                    <th className="p-3">Priority</th>
                    <th className="p-3">Description</th>
                    <th className="p-3 rounded-tr-lg">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {ghosts.map((g: any, i) => (
                    <tr key={i} className="border-b border-border hover:bg-bg/50 transition-colors">
                      <td className="p-3 font-mono text-purple">{g.id}</td>
                      <td className="p-3"><span className={`px-2 py-1 rounded text-xs ${g.priority==='High'||g.priority==='Critical' ? 'bg-red/20 text-red' : 'bg-gray-800 text-gray-300'}`}>{g.priority}</span></td>
                      <td className="p-3">{g.description}</td>
                      <td className="p-3">
                        <button onClick={()=>genTest(g.id)} className="text-primary hover:underline text-xs whitespace-nowrap">Gen Test</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div>
              <h2 className="text-xl font-semibold mb-4 text-yellow">{drift.length} Drifted Links</h2>
              {drift.length === 0 ? <p className="text-gray-500">No drift detected.</p> : (
                <table className="w-full text-sm text-left">
                  <thead className="bg-bg text-gray-400">
                    <tr><th className="p-3">Function</th><th className="p-3">Requirement</th><th className="p-3">Delta</th><th className="p-3">Severity</th></tr>
                  </thead>
                  <tbody>
                    {drift.map((d: any, i) => (
                      <tr key={i} className="border-b border-border hover:bg-bg/50">
                        <td className="p-3 text-blue">{d.function_name}</td>
                        <td className="p-3 text-purple">{d.requirement_id}</td>
                        <td className="p-3 font-mono text-yellow">{d.drift_delta.toFixed(2)}</td>
                        <td className="p-3">{d.severity}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )
        )}
      </div>
    </div>
  );
}
