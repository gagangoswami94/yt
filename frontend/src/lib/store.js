import { create } from 'zustand';

export const useAppStore = create((set, get) => ({
  // Current project being worked on
  currentProject: null,
  setCurrentProject: (project) => set({ currentProject: project }),
  
  // Current script
  currentScript: null,
  setCurrentScript: (script) => set({ currentScript: script }),
  
  // Current editing blueprint
  currentBlueprint: null,
  setCurrentBlueprint: (blueprint) => set({ currentBlueprint: blueprint }),
  
  // Projects list
  projects: [],
  setProjects: (projects) => set({ projects }),
  addProject: (project) => set((state) => ({ projects: [project, ...state.projects] })),
  removeProject: (id) => set((state) => ({ 
    projects: state.projects.filter(p => p.id !== id) 
  })),
  
  // Templates data
  templates: null,
  setTemplates: (templates) => set({ templates }),
  
  // Avatars and Voices
  avatars: [],
  setAvatars: (avatars) => set({ avatars }),
  voices: [],
  setVoices: (voices) => set({ voices }),
  
  // UI state
  sidebarOpen: true,
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  
  // Loading states
  isGeneratingScript: false,
  setIsGeneratingScript: (value) => set({ isGeneratingScript: value }),
  isGeneratingBlueprint: false,
  setIsGeneratingBlueprint: (value) => set({ isGeneratingBlueprint: value }),
  isGeneratingVideo: false,
  setIsGeneratingVideo: (value) => set({ isGeneratingVideo: value }),
  
  // Notifications
  notifications: [],
  addNotification: (notification) => set((state) => ({
    notifications: [...state.notifications, { id: Date.now(), ...notification }]
  })),
  removeNotification: (id) => set((state) => ({
    notifications: state.notifications.filter(n => n.id !== id)
  })),
  
  // Clear all state (for logout/reset)
  clearState: () => set({
    currentProject: null,
    currentScript: null,
    currentBlueprint: null,
    projects: [],
    isGeneratingScript: false,
    isGeneratingBlueprint: false,
    isGeneratingVideo: false,
  }),
}));
