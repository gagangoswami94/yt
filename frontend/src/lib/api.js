import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API_BASE = `${BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// API functions
export const apiService = {
  // Health
  health: () => api.get('/health'),
  
  // Templates
  getTemplates: () => api.get('/templates'),
  
  // Projects
  createProject: (data) => api.post('/projects', data),
  getProjects: () => api.get('/projects'),
  getProject: (id) => api.get(`/projects/${id}`),
  deleteProject: (id) => api.delete(`/projects/${id}`),
  
  // Scripts
  generateScript: (projectId) => api.post('/scripts/generate', { project_id: projectId }),
  generateHooks: (data) => api.post('/scripts/hooks', data),
  getScript: (id) => api.get(`/scripts/${id}`),
  getScriptByProject: (projectId) => api.get(`/scripts/project/${projectId}`),
  
  // Delivery Guidance
  generateDelivery: (scriptId) => api.post('/delivery/generate', { script_id: scriptId }),
  
  // Editing Blueprint
  generateEditingBlueprint: (scriptId, stylePreset) => 
    api.post('/editing-blueprint/generate', { script_id: scriptId, style_preset: stylePreset }),
  getEditingBlueprint: (id) => api.get(`/editing-blueprint/${id}`),
  getEditingBlueprintByProject: (projectId) => api.get(`/editing-blueprint/project/${projectId}`),
  
  // Avatars & Voices
  getAvatars: () => api.get('/avatars'),
  getVoices: () => api.get('/voices'),
  
  // Video Generation
  generateVideo: (data) => api.post('/videos/generate', data),
  getVideo: (id) => api.get(`/videos/${id}`),
  getVideoByProject: (projectId) => api.get(`/videos/project/${projectId}`),
  
  // Translation
  translate: (text, targetLanguage) => api.post('/translate', { text, target_language: targetLanguage }),
};

export default api;
