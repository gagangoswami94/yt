import { Outlet, useNavigate, useLocation } from "react-router-dom";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";
import { useAppStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { 
  LayoutDashboard, 
  Plus, 
  Video, 
  FileText, 
  Scissors, 
  User2, 
  ChevronLeft,
  ChevronRight,
  Settings,
  Sparkles
} from "lucide-react";

const Layout = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const sidebarOpen = useAppStore((state) => state.sidebarOpen);
  const toggleSidebar = useAppStore((state) => state.toggleSidebar);
  const currentProject = useAppStore((state) => state.currentProject);

  const navItems = [
    { icon: LayoutDashboard, label: "Dashboard", path: "/" },
    { icon: Plus, label: "New Project", path: "/new-project" },
  ];

  const projectNavItems = currentProject ? [
    { icon: FileText, label: "Script", path: `/project/${currentProject.id}/script` },
    { icon: Scissors, label: "Editing", path: `/project/${currentProject.id}/editing` },
    { icon: User2, label: "Avatar Studio", path: `/project/${currentProject.id}/avatar` },
  ] : [];

  return (
    <div className="flex min-h-screen bg-background">
      {/* Sidebar */}
      <motion.aside
        initial={false}
        animate={{ width: sidebarOpen ? 280 : 72 }}
        className="fixed left-0 top-0 h-full bg-card border-r border-border z-50 flex flex-col"
      >
        {/* Logo */}
        <div className="h-16 flex items-center px-4 border-b border-border">
          <motion.div 
            className="flex items-center gap-3"
            animate={{ opacity: 1 }}
          >
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center glow-red">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            {sidebarOpen && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                <h1 className="font-heading font-bold text-lg text-foreground">CreatorPal</h1>
                <p className="text-xs text-muted-foreground">AI Content Studio</p>
              </motion.div>
            )}
          </motion.div>
        </div>

        {/* Navigation */}
        <ScrollArea className="flex-1 py-4">
          <nav className="space-y-1 px-3">
            {navItems.map((item) => {
              const isActive = location.pathname === item.path;
              return (
                <Button
                  key={item.path}
                  variant={isActive ? "secondary" : "ghost"}
                  className={cn(
                    "w-full justify-start gap-3 h-11",
                    isActive && "bg-primary/10 text-primary border border-primary/20"
                  )}
                  onClick={() => navigate(item.path)}
                  data-testid={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
                >
                  <item.icon className="w-5 h-5 shrink-0" />
                  {sidebarOpen && (
                    <span className="truncate">{item.label}</span>
                  )}
                </Button>
              );
            })}
          </nav>

          {/* Current Project Section */}
          {currentProject && sidebarOpen && (
            <>
              <Separator className="my-4 mx-3" />
              <div className="px-3">
                <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider mb-2 px-3">
                  Current Project
                </p>
                <div className="bg-secondary/50 rounded-lg p-3 mb-3">
                  <p className="text-sm font-medium truncate">{currentProject.title}</p>
                  <p className="text-xs text-muted-foreground capitalize">
                    {currentProject.status?.replace('_', ' ')}
                  </p>
                </div>
                <nav className="space-y-1">
                  {projectNavItems.map((item) => {
                    const isActive = location.pathname === item.path;
                    return (
                      <Button
                        key={item.path}
                        variant={isActive ? "secondary" : "ghost"}
                        className={cn(
                          "w-full justify-start gap-3 h-10 text-sm",
                          isActive && "bg-primary/10 text-primary"
                        )}
                        onClick={() => navigate(item.path)}
                        data-testid={`nav-project-${item.label.toLowerCase()}`}
                      >
                        <item.icon className="w-4 h-4 shrink-0" />
                        <span>{item.label}</span>
                      </Button>
                    );
                  })}
                </nav>
              </div>
            </>
          )}
        </ScrollArea>

        {/* Sidebar Toggle */}
        <div className="p-3 border-t border-border">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebar}
            className="w-full h-10"
            data-testid="sidebar-toggle"
          >
            {sidebarOpen ? (
              <ChevronLeft className="w-5 h-5" />
            ) : (
              <ChevronRight className="w-5 h-5" />
            )}
          </Button>
        </div>
      </motion.aside>

      {/* Main Content */}
      <main 
        className={cn(
          "flex-1 min-h-screen transition-all duration-300",
          sidebarOpen ? "ml-[280px]" : "ml-[72px]"
        )}
      >
        <div className="p-6 md:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
};

export default Layout;
