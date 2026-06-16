import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';

interface ActiveProject {
  project_name: string;
  source: string;
  loaded_at: string;
  status: string;
}

interface ProjectContextType {
  activeProject: ActiveProject | null;
  refreshProject: () => Promise<void>;
  loading: boolean;
}

const ProjectContext = createContext<ProjectContextType | undefined>(undefined);

export const ProjectProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activeProject, setActiveProject] = useState<ActiveProject | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshProject = useCallback(async () => {
    try {
      const res = await axios.get('/api/active_project');
      setActiveProject(res.data);
    } catch (err) {
      console.error("Failed to fetch active project", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProject();
    // Poll for project changes or pipeline status updates
    const interval = setInterval(refreshProject, 10000);
    return () => clearInterval(interval);
  }, [refreshProject]);

  return (
    <ProjectContext.Provider value={{ activeProject, refreshProject, loading }}>
      {children}
    </ProjectContext.Provider>
  );
};

export const useProject = () => {
  const context = useContext(ProjectContext);
  if (!context) throw new Error('useProject must be used within a ProjectProvider');
  return context;
};
