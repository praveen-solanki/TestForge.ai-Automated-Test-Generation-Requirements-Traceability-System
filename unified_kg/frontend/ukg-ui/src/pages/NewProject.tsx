import React, { useState, useCallback } from 'react';
import axios from 'axios';
import { useProject } from '../ProjectContext';
import { Github, FileUp, Play, CheckCircle2, AlertCircle, Loader2, FileText, X, Trash2 } from 'lucide-react';

export default function NewProject() {
  const { activeProject, refreshProject } = useProject();
  const [projectName, setProjectName] = useState('');
  const [githubUrl, setGithubUrl] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  
  const [showConfirm, setShowConfirm] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [status, setStatus] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile.type === "application/pdf") {
        setFile(droppedFile);
      } else {
        setError("Only PDF files are allowed.");
      }
    }
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const startAnalysis = async () => {
    setShowConfirm(false);
    setError(null);
    setAnalyzing(true);
    try {
      let uploadedPdfPath = null;
      
      if (file) {
        const formData = new FormData();
        formData.append('file', file);
        const uploadRes = await axios.post('/api/upload_pdf', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        uploadedPdfPath = uploadRes.data.local_path;
      }

      await axios.post('/api/analyze_github', {
        project_name: projectName,
        github_url: githubUrl,
        pdf_path: uploadedPdfPath
      });
      pollStatus();
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message);
      setAnalyzing(false);
    }
  };

  const pollStatus = async () => {
    const interval = setInterval(async () => {
      try {
        const res = await axios.get('/api/pipeline_status');
        setStatus(res.data);
        
        if (res.data.error) {
          setError(res.data.error);
          setAnalyzing(false);
          clearInterval(interval);
        } else if (!res.data.running && res.data.progress === 100) {
          setAnalyzing(false);
          refreshProject();
          clearInterval(interval);
        }
      } catch (err) {
        console.error("Polling error", err);
      }
    }, 2000);
  };

  return (
    <div className="max-w-2xl mx-auto space-y-8 py-8">
      <div className="text-center">
        <h1 className="text-3xl font-bold mb-2 text-primary">Analyze New Project</h1>
        <p className="text-gray-400">Map a public GitHub repository to its specification graph.</p>
      </div>

      <div className="bg-card border border-border p-8 rounded-xl shadow-xl space-y-6">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Project Name</label>
            <input 
              type="text" 
              placeholder="e.g. fast-api-v2"
              className="w-full bg-bg border border-border rounded-lg px-4 py-3 focus:border-primary outline-none transition-all"
              value={projectName}
              onChange={e => setProjectName(e.target.value)}
              disabled={analyzing}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1 flex items-center gap-2">
              <Github size={16} /> GitHub Repository URL
            </label>
            <input 
              type="text" 
              placeholder="https://github.com/user/repo"
              className="w-full bg-bg border border-border rounded-lg px-4 py-3 focus:border-primary outline-none transition-all"
              value={githubUrl}
              onChange={e => setGithubUrl(e.target.value)}
              disabled={analyzing}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2 flex items-center gap-2">
              <FileUp size={16} /> Specification PDF (Optional)
            </label>
            
            {!file ? (
              <div 
                className={`border-2 border-dashed rounded-lg p-8 text-center transition-all ${
                  dragActive ? 'border-primary bg-primary/5' : 'border-border hover:border-gray-600'
                }`}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
              >
                <input 
                  type="file" 
                  id="file-upload" 
                  className="hidden" 
                  accept=".pdf" 
                  onChange={handleChange}
                />
                <label htmlFor="file-upload" className="cursor-pointer">
                  <FileUp className="mx-auto mb-2 text-gray-500" size={32} />
                  <p className="text-sm text-gray-400">Drag and drop your PDF here, or <span className="text-primary font-bold">browse</span></p>
                </label>
              </div>
            ) : (
              <div className="bg-bg border border-border rounded-lg p-4 flex items-center justify-between group">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-primary/10 text-primary rounded-md">
                    <FileText size={20} />
                  </div>
                  <div>
                    <p className="text-sm font-medium truncate max-w-[300px]">{file.name}</p>
                    <p className="text-xs text-gray-500">{(file.size / 1024).toFixed(1)} KB</p>
                  </div>
                </div>
                <button 
                  onClick={() => setFile(null)}
                  className="p-2 text-gray-500 hover:text-red transition-colors"
                  disabled={analyzing}
                >
                  <X size={18} />
                </button>
              </div>
            )}
          </div>
        </div>

        {error && (
          <div className="bg-red/10 border border-red text-red p-4 rounded-lg flex gap-3 items-start">
            <AlertCircle className="shrink-0" />
            <div>
              <p className="font-bold">Analysis Failed</p>
              <p className="text-sm opacity-90">{error}</p>
            </div>
          </div>
        )}

        {analyzing && status && (
          <div className="space-y-3">
            <div className="flex justify-between text-sm">
              <span className="text-primary font-medium animate-pulse flex items-center gap-2">
                <Loader2 className="animate-spin" size={14} /> {status.current_stage}
              </span>
              <span className="text-gray-400">{status.progress}%</span>
            </div>
            <div className="w-full bg-bg rounded-full h-2 overflow-hidden border border-border">
              <div 
                className="bg-primary h-full transition-all duration-500 shadow-[0_0_10px_#6366f1]" 
                style={{ width: `${status.progress}%` }}
              ></div>
            </div>
          </div>
        )}

        {!showConfirm ? (
          <button 
            onClick={() => setShowConfirm(true)}
            disabled={analyzing || !projectName || !githubUrl}
            className="w-full py-4 bg-primary hover:bg-primary/90 text-white rounded-lg font-bold flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-lg shadow-primary/20"
          >
            {analyzing ? <Loader2 className="animate-spin" /> : <Play size={20} />}
            {analyzing ? 'Analyzing Repository...' : 'Start UKG Analysis'}
          </button>
        ) : (
          <div className="bg-orange/10 border border-orange p-6 rounded-xl space-y-4 animate-in fade-in slide-in-from-top-2">
            <div className="flex gap-3 text-orange">
              <Trash2 className="shrink-0" />
              <div>
                <p className="font-bold">Full Database Wipe Required</p>
                <p className="text-sm">
                  Starting this analysis will <strong>permanently delete</strong> the currently loaded project: 
                  <span className="ml-1 px-1 bg-orange/20 rounded font-mono font-bold text-orange-400">
                    {activeProject?.project_name || 'default'}
                  </span>.
                </p>
              </div>
            </div>
            <div className="flex gap-2">
              <button 
                onClick={startAnalysis}
                className="flex-1 py-3 bg-red hover:bg-red/90 text-white rounded-lg font-bold transition-all"
              >
                Yes, Wipe and Start
              </button>
              <button 
                onClick={() => setShowConfirm(false)}
                className="px-6 py-3 bg-border hover:bg-border/80 text-white rounded-lg font-bold transition-all"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      {status && status.progress === 100 && (
        <div className="bg-green/10 border border-green text-green p-6 rounded-xl flex gap-4 items-center animate-in fade-in zoom-in duration-500">
          <CheckCircle2 size={32} />
          <div>
            <h3 className="text-lg font-bold">Analysis Complete!</h3>
            <p>You can now explore the Knowledge Graph for <strong>{activeProject?.project_name}</strong>.</p>
          </div>
        </div>
      )}
    </div>
  );
}
