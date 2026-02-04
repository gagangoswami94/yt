import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { apiService } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { formatDate, getStatusColor, getStatusLabel } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { 
  ArrowLeft,
  FileText, 
  Scissors, 
  User2, 
  Video,
  ArrowRight,
  Loader2,
  Check,
  Clock,
  Sparkles
} from "lucide-react";
import { toast } from "sonner";

const ProjectView = () => {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const currentProject = useAppStore((state) => state.currentProject);
  const setCurrentProject = useAppStore((state) => state.setCurrentProject);
  const setCurrentScript = useAppStore((state) => state.setCurrentScript);
  const setCurrentBlueprint = useAppStore((state) => state.setCurrentBlueprint);
  const isGeneratingScript = useAppStore((state) => state.isGeneratingScript);
  const setIsGeneratingScript = useAppStore((state) => state.setIsGeneratingScript);
  
  const [loading, setLoading] = useState(true);
  const [script, setScript] = useState(null);
  const [blueprint, setBlueprint] = useState(null);
  const [video, setVideo] = useState(null);

  useEffect(() => {
    const fetchProjectData = async () => {
      try {
        setLoading(true);
        
        // Fetch project
        const projectRes = await apiService.getProject(projectId);
        setCurrentProject(projectRes.data);
        
        // Fetch script if exists
        if (projectRes.data.script_id) {
          try {
            const scriptRes = await apiService.getScript(projectRes.data.script_id);
            setScript(scriptRes.data);
            setCurrentScript(scriptRes.data);
          } catch (e) {
            console.log("No script found");
          }
        }
        
        // Fetch blueprint if exists
        if (projectRes.data.editing_blueprint_id) {
          try {
            const blueprintRes = await apiService.getEditingBlueprint(projectRes.data.editing_blueprint_id);
            setBlueprint(blueprintRes.data);
            setCurrentBlueprint(blueprintRes.data);
          } catch (e) {
            console.log("No blueprint found");
          }
        }
        
        // Fetch video if exists
        if (projectRes.data.avatar_video_id) {
          try {
            const videoRes = await apiService.getVideo(projectRes.data.avatar_video_id);
            setVideo(videoRes.data);
          } catch (e) {
            console.log("No video found");
          }
        }
      } catch (error) {
        console.error("Error fetching project:", error);
        toast.error("Failed to load project");
        navigate("/");
      } finally {
        setLoading(false);
      }
    };
    
    fetchProjectData();
  }, [projectId, setCurrentProject, setCurrentScript, setCurrentBlueprint, navigate]);

  const handleGenerateScript = async () => {
    setIsGeneratingScript(true);
    try {
      const response = await apiService.generateScript(projectId);
      setScript(response.data);
      setCurrentScript(response.data);
      
      // Update project
      const projectRes = await apiService.getProject(projectId);
      setCurrentProject(projectRes.data);
      
      toast.success("Script generated successfully!");
    } catch (error) {
      console.error("Error generating script:", error);
      toast.error("Failed to generate script");
    } finally {
      setIsGeneratingScript(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-1/3" />
        <Skeleton className="h-6 w-1/4" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Skeleton className="h-48" />
          <Skeleton className="h-48" />
          <Skeleton className="h-48" />
        </div>
      </div>
    );
  }

  if (!currentProject) {
    return null;
  }

  const workflowSteps = [
    {
      id: "script",
      title: "Script",
      description: "Generate your video script with AI",
      icon: FileText,
      status: script ? "completed" : "pending",
      action: script ? () => navigate(`/project/${projectId}/script`) : handleGenerateScript,
      actionLabel: script ? "View Script" : "Generate Script",
      isLoading: isGeneratingScript,
    },
    {
      id: "editing",
      title: "Editing Blueprint",
      description: "Get detailed editing instructions",
      icon: Scissors,
      status: blueprint ? "completed" : script ? "ready" : "locked",
      action: () => navigate(`/project/${projectId}/editing`),
      actionLabel: blueprint ? "View Blueprint" : "Create Blueprint",
      disabled: !script,
    },
    {
      id: "avatar",
      title: "AI Avatar Video",
      description: "Generate video with AI presenter",
      icon: User2,
      status: video?.status === "completed" ? "completed" : video ? video.status : script ? "ready" : "locked",
      action: () => navigate(`/project/${projectId}/avatar`),
      actionLabel: video?.status === "completed" ? "View Video" : "Create Video",
      disabled: !script,
    },
  ];

  return (
    <div className="space-y-8" data-testid="project-view">
      {/* Header */}
      <div>
        <Button 
          variant="ghost" 
          onClick={() => navigate("/")}
          className="mb-4 -ml-2"
          data-testid="back-to-dashboard"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Dashboard
        </Button>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="font-heading text-4xl font-bold tracking-tight">{currentProject.title}</h1>
            <p className="text-muted-foreground mt-2">{currentProject.topic}</p>
          </div>
          <Badge className={getStatusColor(currentProject.status)}>
            {getStatusLabel(currentProject.status)}
          </Badge>
        </div>
      </div>

      {/* Project Info */}
      <Card className="border-border">
        <CardContent className="p-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <div>
              <p className="text-sm text-muted-foreground">Format</p>
              <p className="font-medium capitalize mt-1">{currentProject.video_format?.replace('_', ' ')}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Category</p>
              <p className="font-medium capitalize mt-1">{currentProject.content_category}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Tone</p>
              <p className="font-medium capitalize mt-1">{currentProject.tone_style}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Created</p>
              <p className="font-medium mt-1">{formatDate(currentProject.created_at)}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Workflow Steps */}
      <div>
        <h2 className="font-heading text-xl font-semibold mb-4">Content Workflow</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {workflowSteps.map((step, index) => (
            <motion.div
              key={step.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
            >
              <Card 
                className={`border-border transition-all ${
                  step.status === "locked" ? "opacity-50" : "hover:border-primary/50"
                }`}
                data-testid={`workflow-step-${step.id}`}
              >
                <CardHeader>
                  <div className="flex items-center justify-between mb-2">
                    <div className={`p-3 rounded-lg ${
                      step.status === "completed" 
                        ? "bg-green-500/10 text-green-500"
                        : step.status === "locked"
                        ? "bg-muted text-muted-foreground"
                        : "bg-primary/10 text-primary"
                    }`}>
                      <step.icon className="w-6 h-6" />
                    </div>
                    {step.status === "completed" && (
                      <Badge className="bg-green-500/20 text-green-500">
                        <Check className="w-3 h-3 mr-1" />
                        Done
                      </Badge>
                    )}
                    {step.status === "processing" && (
                      <Badge className="bg-blue-500/20 text-blue-500">
                        <Clock className="w-3 h-3 mr-1" />
                        Processing
                      </Badge>
                    )}
                  </div>
                  <CardTitle className="text-lg">{step.title}</CardTitle>
                  <CardDescription>{step.description}</CardDescription>
                </CardHeader>
                <CardContent>
                  <Button
                    className="w-full"
                    variant={step.status === "completed" ? "outline" : "default"}
                    disabled={step.disabled || step.isLoading}
                    onClick={step.action}
                    data-testid={`${step.id}-action-btn`}
                  >
                    {step.isLoading ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Generating...
                      </>
                    ) : (
                      <>
                        {step.actionLabel}
                        <ArrowRight className="w-4 h-4 ml-2" />
                      </>
                    )}
                  </Button>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      </div>

      {/* Quick Script Preview */}
      {script && (
        <Card className="border-border">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="w-5 h-5 text-primary" />
              Script Preview
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {/* Hooks */}
              {script.hooks?.length > 0 && (
                <div>
                  <p className="text-sm font-medium text-muted-foreground mb-2">Generated Hooks</p>
                  <div className="space-y-2">
                    {script.hooks.slice(0, 3).map((hook, i) => (
                      <div key={i} className="p-3 bg-secondary/50 rounded-lg text-sm">
                        "{hook}"
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              {/* Runtime */}
              {script.estimated_runtime && (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Clock className="w-4 h-4" />
                  Estimated runtime: {script.estimated_runtime}
                </div>
              )}
              
              <Button 
                variant="outline" 
                onClick={() => navigate(`/project/${projectId}/script`)}
                data-testid="view-full-script-btn"
              >
                View Full Script
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Video Preview */}
      {video?.status === "completed" && video.video_url && (
        <Card className="border-border">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Video className="w-5 h-5 text-primary" />
              Generated Video
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="aspect-video rounded-lg overflow-hidden bg-black">
              <video 
                src={video.video_url} 
                controls 
                className="w-full h-full object-contain"
                data-testid="generated-video-player"
              />
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

export default ProjectView;
