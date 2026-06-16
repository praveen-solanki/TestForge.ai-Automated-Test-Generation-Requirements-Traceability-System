import { useState, useEffect } from 'react';
import axios from 'axios';
// @ts-ignore
import ForceGraph3D from 'react-force-graph-3d';
import { useProject } from '../ProjectContext';

export default function GraphExplorer() {
  const { activeProject } = useProject();
  const [data, setData] = useState({ nodes: [], links: [] });
  const [loading, setLoading] = useState(true);
  const [selectedNode, setSelectedNode] = useState<any>(null);
  
  const [filters, setFilters] = useState({
    Requirement: true,
    Function: true,
    Entity: true,
    Chunk: false,
    Section: false,
    TestCase: true,
    ghostOnly: false
  });
  const [limit, setLimit] = useState(500);

  const fetchGraph = async () => {
    setLoading(true);
    try {
      const activeTypes = Object.keys(filters).filter(k => k !== 'ghostOnly' && (filters as any)[k]).join(',');
      const res = await axios.get('/api/graph', {
        params: {
          node_types: activeTypes,
          limit,
          filter_ghost: filters.ghostOnly
        }
      });
      
      const formattedData = {
        nodes: res.data.nodes.map((n: any) => ({
          id: n.id,
          name: n.name,
          val: n.label === 'Document' ? 20 : 5,
          color: getNodeColor(n.label, n.is_ghost),
          ...n
        })),
        links: res.data.edges.map((e: any) => ({
          source: e.source,
          target: e.target,
          type: e.type,
          color: getLinkColor(e.type)
        }))
      };
      
      setData(formattedData as any);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGraph();
  }, [activeProject]);

  const getNodeColor = (label: string, isGhost: boolean) => {
    if (isGhost) return '#ef4444';
    const colors: Record<string, string> = {
      Document: '#6b7280',
      Section: '#f97316',
      Chunk: '#94a3b8',
      Entity: '#06b6d4',
      Requirement: '#a855f7',
      Function: '#3b82f6',
      TestCase: '#22c55e'
    };
    return colors[label] || '#4b5563';
  };

  const getLinkColor = (type: string) => {
    const colors: Record<string, string> = {
      IMPLEMENTS: '#22c55e',
      CALLS: '#3b82f6',
      VERIFIED_BY: '#f59e0b',
      MENTIONS: '#94a3b8',
      CONTAINS_SECTION: '#f97316'
    };
    return colors[type] || '#4b5563';
  };

  return (
    <div className="flex h-full gap-4">
      <div className="w-64 bg-card border border-border rounded-lg p-4 flex flex-col">
        <h3 className="font-semibold mb-4">Filters</h3>
        <div className="space-y-2 flex-1 overflow-y-auto">
          {Object.keys(filters).map(key => {
            if (key === 'ghostOnly') return null;
            return (
              <label key={key} className="flex items-center gap-2 cursor-pointer">
                <input 
                  type="checkbox" 
                  checked={(filters as any)[key]} 
                  onChange={(e) => setFilters({...filters, [key]: e.target.checked})}
                />
                <span className="text-sm">{key}</span>
              </label>
            );
          })}
          <hr className="border-border my-2"/>
          <label className="flex items-center gap-2 cursor-pointer text-red">
            <input 
              type="checkbox" 
              checked={filters.ghostOnly} 
              onChange={(e) => setFilters({...filters, ghostOnly: e.target.checked})}
            />
            <span className="text-sm">Ghost Nodes Only</span>
          </label>
          
          <div className="mt-4">
            <label className="text-sm text-gray-400 block mb-1">Max Nodes: {limit}</label>
            <input 
              type="range" min="100" max="2000" step="100" 
              value={limit} onChange={(e) => setLimit(parseInt(e.target.value))}
              className="w-full"
            />
          </div>
        </div>
        <button onClick={fetchGraph} className="w-full py-2 bg-primary hover:bg-primary/80 text-white rounded mt-4">
          Apply Filters
        </button>
      </div>
      
      <div className="flex-1 bg-black rounded-lg border border-border relative overflow-hidden flex items-center justify-center">
        {loading ? <div>Loading Graph...</div> : (
          <ForceGraph3D
            graphData={data}
            nodeLabel="name"
            nodeColor="color"
            linkColor="color"
            linkWidth={1.5}
            onNodeClick={(n: any) => setSelectedNode(n)}
          />
        )}
      </div>

      {selectedNode && (
        <div className="w-80 bg-card border border-border rounded-lg p-4 overflow-y-auto">
          <div className="flex justify-between items-center mb-4">
            <h3 className="font-bold truncate" title={selectedNode.name}>{selectedNode.name}</h3>
            <button onClick={() => setSelectedNode(null)} className="text-gray-400 hover:text-white">✕</button>
          </div>
          <div className="inline-block px-2 py-1 rounded text-xs font-semibold mb-4" style={{ backgroundColor: selectedNode.color }}>
            {selectedNode.label}
          </div>
          <div className="space-y-2 text-sm">
            {Object.entries(selectedNode.properties || {}).map(([k, v]) => {
              if(k==='body' || k==='embedding' || k==='baseline_embedding') return null; // hide huge fields
              return (
                <div key={k} className="bg-bg p-2 rounded">
                  <span className="text-gray-400 block text-xs">{k}</span>
                  <span className="break-all">{String(v)}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
