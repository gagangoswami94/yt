import { useEffect } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import Layout from "@/components/Layout";
import Dashboard from "@/pages/Dashboard";
import NewProject from "@/pages/NewProject";
import ProjectView from "@/pages/ProjectView";
import ScriptEditor from "@/pages/ScriptEditor";
import EditingBlueprint from "@/pages/EditingBlueprint";
import AvatarStudio from "@/pages/AvatarStudio";
import { apiService } from "@/lib/api";
import { useAppStore } from "@/lib/store";

function App() {
  const setTemplates = useAppStore((state) => state.setTemplates);
  const setAvatars = useAppStore((state) => state.setAvatars);
  const setVoices = useAppStore((state) => state.setVoices);

  useEffect(() => {
    // Load initial data
    const loadInitialData = async () => {
      try {
        const [templatesRes, avatarsRes, voicesRes] = await Promise.all([
          apiService.getTemplates(),
          apiService.getAvatars(),
          apiService.getVoices(),
        ]);
        setTemplates(templatesRes.data);
        setAvatars(avatarsRes.data);
        setVoices(voicesRes.data);
      } catch (error) {
        console.error("Error loading initial data:", error);
      }
    };
    loadInitialData();
  }, [setTemplates, setAvatars, setVoices]);

  return (
    <div className="App min-h-screen bg-background">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="new-project" element={<NewProject />} />
            <Route path="project/:projectId" element={<ProjectView />} />
            <Route path="project/:projectId/script" element={<ScriptEditor />} />
            <Route path="project/:projectId/editing" element={<EditingBlueprint />} />
            <Route path="project/:projectId/avatar" element={<AvatarStudio />} />
          </Route>
        </Routes>
      </BrowserRouter>
      <Toaster position="bottom-right" theme="dark" richColors />
    </div>
  );
}

export default App;
