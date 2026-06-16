import { useState, useEffect } from 'react';
import axios from 'axios';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts';
import { useProject } from '../ProjectContext';

export default function Dashboard() {
  const { activeProject } = useProject();
  const [metrics, setMetrics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const fetchMetrics = async () => {
    setLoading(true);
    try {
      const res = await axios.get('/api/metrics');
      setMetrics(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMetrics();
  }, [activeProject]);

  if (loading) return <div className="flex justify-center items-center h-full">Loading metrics...</div>;
  if (!metrics) return <div className="text-red">Failed to load metrics.</div>;

  const pieData = [
    { name: 'Implemented', value: metrics.implemented_requirements, color: '#22c55e' },
    { name: 'Ghost Nodes', value: metrics.ghost_requirements, color: '#ef4444' }
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-3 gap-6">
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm">
          <h3 className="text-gray-400 text-sm font-medium">Requirements Coverage</h3>
          <p className="text-4xl font-bold text-green mt-2">{metrics.coverage_percentage}%</p>
          <p className="text-sm text-gray-500 mt-1">{metrics.implemented_requirements} / {metrics.total_requirements} implemented</p>
        </div>
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm">
          <h3 className="text-gray-400 text-sm font-medium">Ghost Nodes</h3>
          <p className={`text-4xl font-bold mt-2 ${metrics.ghost_requirements > 0 ? 'text-red animate-pulse-red' : 'text-green'}`}>
            {metrics.ghost_requirements}
          </p>
          <p className="text-sm text-gray-500 mt-1">Unimplemented requirements</p>
        </div>
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm">
          <h3 className="text-gray-400 text-sm font-medium">Test Coverage</h3>
          <p className="text-4xl font-bold text-yellow mt-2">{metrics.test_coverage_percentage}%</p>
          <p className="text-sm text-gray-500 mt-1">Requirements with verified tests</p>
        </div>
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm">
          <h3 className="text-gray-400 text-sm font-medium">Functions Mapped</h3>
          <p className="text-4xl font-bold text-blue mt-2">{metrics.total_functions}</p>
        </div>
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm">
          <h3 className="text-gray-400 text-sm font-medium">Graph Complexity</h3>
          <p className="text-4xl font-bold text-gray mt-2">{metrics.total_edges}</p>
          <p className="text-sm text-gray-500 mt-1">Total Relationships</p>
        </div>
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm">
          <h3 className="text-gray-400 text-sm font-medium">Drift Flagged</h3>
          <p className={`text-4xl font-bold mt-2 ${metrics.drift_flagged_count > 0 ? 'text-yellow' : 'text-green'}`}>
            {metrics.drift_flagged_count}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6 h-80">
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm flex flex-col">
          <h3 className="text-gray-400 text-sm font-medium mb-4">Implementation Status</h3>
          <div className="flex-1">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={60} outerRadius={80} paddingAngle={5} dataKey="value">
                  {pieData.map((entry, index) => <Cell key={`cell-${index}`} fill={entry.color} />)}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#1a1d2e', borderColor: '#2a2d3e' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="bg-card border border-border p-6 rounded-lg shadow-sm flex flex-col">
          <h3 className="text-gray-400 text-sm font-medium mb-4">Pipeline Status</h3>
          <div className="flex flex-col justify-center h-full space-y-4">
             <p className="text-lg">Last Completed: <span className="text-primary font-bold">{metrics.pipeline_last_run !== "Never" ? new Date(metrics.pipeline_last_run).toLocaleString() : "Never"}</span></p>
             <button onClick={fetchMetrics} className="px-4 py-2 bg-border hover:bg-border/80 rounded transition-colors self-start">Refresh Data</button>
          </div>
        </div>
      </div>
    </div>
  );
}
