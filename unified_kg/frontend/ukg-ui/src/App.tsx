import { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import axios from 'axios';
import { 
  LayoutDashboard, 
  Network, 
  MessageSquare, 
  Activity, 
  FileText, 
  Play,
  AlertCircle,
  PlusCircle,
  ExternalLink,
  Clock
} from 'lucide-react';

import { ProjectProvider, useProject } from './ProjectContext';
import Dashboard from './pages/Dashboard';
import GraphExplorer from './pages/GraphExplorer';
import QueryAgent from './pages/QueryAgent';
import ImpactAnalysis from './pages/ImpactAnalysis';
import Reports from './pages/Reports';
import NewProject from './pages/NewProject';

axios.defaults.baseURL = 'http://localhost:9555';

const Sidebar = () => {
  const location = useLocation();
  const [expanded, setExpanded] = useState(false);
  const { activeProject } = useProject();
  
  const navItems = [
    { path: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { path: '/graph', icon: Network, label: 'Graph Explorer' },
    { path: '/query', icon: MessageSquare, label: 'Query Agent' },
    { path: '/impact', icon: Activity, label: 'Impact Analysis' },
    { path: '/reports', icon: FileText, label: 'Reports' },
    { path: '/new', icon: PlusCircle, label: 'New Project' },
  ];

  return (
    <div 
      className={`h-screen bg-card border-r border-border transition-all duration-300 flex flex-col ${expanded ? 'w-56' : 'w-16'}`}
      onMouseEnter={() => setExpanded(true)}
      onMouseLeave={() => setExpanded(false)}
    >
      <div className="p-4 flex items-center justify-center border-b border-border h-16">
        <Network className="text-primary w-8 h-8 shrink-0" />
        {expanded && <span className="ml-2 font-bold text-lg">UKG</span>}
      </div>
      
      <div className="flex-1 py-4 flex flex-col gap-1 overflow-hidden">
        {navItems.map((item) => (
          <Link 
            key={item.path} 
            to={item.path}
            className={`flex items-center p-3 mx-2 rounded-md transition-colors ${
              location.pathname === item.path ? 'bg-primary/20 text-primary' : 'hover:bg-border text-gray-300'
            }`}
          >
            <item.icon className="w-6 h-6 shrink-0" />
            {expanded && <span className="ml-3 whitespace-nowrap">{item.label}</span>}
          </Link>
        ))}

        {expanded && activeProject && (
          <div className="mt-8 px-4 animate-in fade-in duration-500">
            <div className="mb-2 text-xs font-bold text-gray-500 uppercase">Active Project</div>
            <div className="bg-bg border border-border p-3 rounded-lg space-y-2">
              <div className="text-sm font-bold text-primary truncate" title={activeProject.project_name}>
                {activeProject.project_name}
              </div>
              <div className="flex items-center gap-1.5 text-[10px] text-gray-400">
                <ExternalLink size={10} />
                <span className="truncate">{activeProject.source}</span>
              </div>
              <div className="flex items-center gap-1.5 text-[10px] text-gray-500">
                <Clock size={10} />
                <span>{activeProject.loaded_at !== "Never" ? new Date(activeProject.loaded_at).toLocaleDateString() : "N/A"}</span>
              </div>
            </div>
          </div>
        )}
      </div>
      
      <div className="p-4 border-t border-border">
        {expanded && <div className="text-xs text-gray-500 text-center">UKG v1.2.0 (Single Project)</div>}
      </div>
    </div>
  );
};

const Topbar = () => {
  const [health, setHealth] = useState({ neo4j: 'loading', vllm: 'loading', ollama: 'loading' });
  const { activeProject } = useProject();

  useEffect(() => {
    const fetchHealth = async () => {
      try {
        const res = await axios.get('/api/health');
        setHealth(res.data);
      } catch (err) {
        setHealth({ neo4j: 'error', vllm: 'error', ollama: 'error' });
      }
    };
    fetchHealth();
    const interval = setInterval(fetchHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  const StatusDot = ({ status, label }: { status: string, label: string }) => (
    <div className="flex items-center gap-1.5" title={`${label}: ${status}`}>
      <div className={`w-2.5 h-2.5 rounded-full ${status === 'ok' ? 'bg-green' : status === 'loading' ? 'bg-yellow' : 'bg-red'}`}></div>
      <span className="text-xs text-gray-400 font-medium">{label}</span>
    </div>
  );

  return (
    <div className="h-16 border-b border-border bg-card flex items-center justify-between px-6 shrink-0">
      <div className="flex items-center gap-4">
        <h1 className="text-xl font-bold tracking-tight text-white">UKG</h1>
        <div className="h-4 w-[1px] bg-border"></div>
        <div className="flex items-center gap-2">
           <span className="text-xs text-gray-500 uppercase font-bold tracking-widest">Active:</span>
           <span className="text-sm font-semibold text-primary">{activeProject?.project_name || 'None'}</span>
        </div>
      </div>
      
      <div className="flex items-center gap-8 bg-bg/50 px-4 py-2 rounded-full border border-border">
        <StatusDot status={health.neo4j} label="Graph" />
        <StatusDot status={health.vllm} label="Reasoning" />
        <StatusDot status={health.ollama} label="Embeddings" />
      </div>
    </div>
  );
};

function AppContent() {
  const [dbError, setDbError] = useState(false);

  useEffect(() => {
    axios.get('/api/health').catch(() => setDbError(true)).then(res => {
      if(res && res.data.neo4j === 'error') setDbError(true);
      else setDbError(false);
    });
  }, []);

  return (
    <div className="flex h-screen overflow-hidden bg-bg text-white font-sans">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Topbar />
        {dbError && (
          <div className="bg-red/20 border-b border-red/40 text-red-400 px-4 py-2 flex items-center justify-center gap-2 text-sm font-medium animate-pulse">
            <AlertCircle className="w-4 h-4" />
            <span>Neo4j instance is offline. Connect to AuraDB to see your graph.</span>
          </div>
        )}
        <div className="flex-1 overflow-auto p-8 relative">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/graph" element={<GraphExplorer />} />
            <Route path="/query" element={<QueryAgent />} />
            <Route path="/impact" element={<ImpactAnalysis />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/new" element={<NewProject />} />
          </Routes>
        </div>
      </div>
    </div>
  );
}

function App() {
  return (
    <ProjectProvider>
      <Router>
        <AppContent />
      </Router>
    </ProjectProvider>
  );
}

export default App;
