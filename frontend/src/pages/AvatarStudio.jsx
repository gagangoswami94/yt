import { useEffect, useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { apiService } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/components/ui/progress";
import { 
  ArrowLeft, 
  User2, 
  Mic, 
  Video,
  Play,
  Download,
  Loader2,
  Check,
  Clock,
  AlertCircle,
  RefreshCw
} from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const AvatarStudio = () => {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const currentProject = useAppStore((state) => state.currentProject);
  const currentScript = useAppStore((state) => state.currentScript);
  const avatars = useAppStore((state) => state.avatars);
  const voices = useAppStore((state) => state.voices);
  const isGeneratingVideo = useAppStore((state) => state.isGeneratingVideo);
  const setIsGeneratingVideo = useAppStore((state) => state.setIsGeneratingVideo);
  
  const [loading, setLoading] = useState(true);
  const [video, setVideo] = useState(null);
  const [selectedAvatar, setSelectedAvatar] = useState("");
  const [selectedVoice, setSelectedVoice] = useState("");
  const [aspectRatio, setAspectRatio] = useState("16:9");
  const [backgroundColor, setBackgroundColor] = useState("#1a1a1a");
  const [pollingInterval, setPollingInterval] = useState(null);

  useEffect(() => {
    const fetchVideo = async () => {
      try {
        setLoading(true);
        const response = await apiService.getVideoByProject(projectId);
        setVideo(response.data);
      } catch (e) {
        // No video yet
      } finally {
        setLoading(false);
      }
    };
    
    fetchVideo();
    
    return () => {
      if (pollingInterval) {
        clearInterval(pollingInterval);
      }
    };
  }, [projectId]);

  // Poll for video status
  const pollVideoStatus = useCallback(async (videoId) => {
    try {
      const response = await apiService.getVideo(videoId);
      setVideo(response.data);
      
      if (response.data.status === "completed" || response.data.status === "failed") {
        if (pollingInterval) {
          clearInterval(pollingInterval);
          setPollingInterval(null);
        }
        setIsGeneratingVideo(false);
        
        if (response.data.status === "completed") {
          toast.success("Video generated successfully!");
        } else {
          toast.error(response.data.error_message || "Video generation failed");
        }
      }
    } catch (error) {
      console.error("Error polling video status:", error);
    }
  }, [pollingInterval, setIsGeneratingVideo]);

  const handleGenerateVideo = async () => {
    if (!currentScript) {
      toast.error("Please generate a script first");
      return;
    }
    
    if (!selectedAvatar || !selectedVoice) {
      toast.error("Please select an avatar and voice");
      return;
    }
    
    setIsGeneratingVideo(true);
    try {
      const response = await apiService.generateVideo({
        project_id: projectId,
        script_id: currentScript.id,
        avatar_id: selectedAvatar,
        voice_id: selectedVoice,
        background_type: "color",
        background_value: backgroundColor,
        aspect_ratio: aspectRatio,
      });
      
      setVideo(response.data);
      toast.success("Video generation started!");
      
      // Start polling
      const interval = setInterval(() => {
        pollVideoStatus(response.data.id);
      }, 5000);
      setPollingInterval(interval);
      
    } catch (error) {
      console.error("Error generating video:", error);
      toast.error("Failed to start video generation");
      setIsGeneratingVideo(false);
    }
  };

  const getStatusInfo = (status) => {
    const info = {
      pending: { label: "Pending", color: "bg-yellow-500/20 text-yellow-500", icon: Clock },
      processing: { label: "Processing", color: "bg-blue-500/20 text-blue-500", icon: Loader2 },
      completed: { label: "Completed", color: "bg-green-500/20 text-green-500", icon: Check },
      failed: { label: "Failed", color: "bg-red-500/20 text-red-500", icon: AlertCircle },
    };
    return info[status] || info.pending;
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-1/3" />
        <div className="grid grid-cols-12 gap-6">
          <div className="col-span-8">
            <Skeleton className="h-96" />
          </div>
          <div className="col-span-4 space-y-4">
            <Skeleton className="h-48" />
            <Skeleton className="h-48" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="avatar-studio">
      {/* Header */}
      <div>
        <Button 
          variant="ghost" 
          onClick={() => navigate(`/project/${projectId}`)}
          className="mb-4 -ml-2"
          data-testid="back-to-project"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Project
        </Button>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="font-heading text-4xl font-bold tracking-tight">AI Avatar Studio</h1>
            <p className="text-muted-foreground mt-2">
              Generate AI presenter videos for {currentProject?.title}
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-6">
        {/* Main Content */}
        <div className="col-span-12 lg:col-span-8 space-y-6">
          {/* Video Preview / Status */}
          <Card className="border-border">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Video className="w-5 h-5 text-primary" />
                Video Preview
              </CardTitle>
            </CardHeader>
            <CardContent>
              {video?.status === "completed" && video.video_url ? (
                <div className="space-y-4">
                  <div className="aspect-video rounded-lg overflow-hidden bg-black">
                    <video 
                      src={video.video_url} 
                      controls 
                      className="w-full h-full object-contain"
                      data-testid="video-player"
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Badge className={getStatusInfo("completed").color}>
                      <Check className="w-3 h-3 mr-1" />
                      Video Ready
                    </Badge>
                    <Button variant="outline" asChild>
                      <a href={video.video_url} download target="_blank" rel="noreferrer">
                        <Download className="w-4 h-4 mr-2" />
                        Download Video
                      </a>
                    </Button>
                  </div>
                </div>
              ) : video?.status === "processing" || video?.status === "pending" ? (
                <div className="aspect-video rounded-lg bg-secondary/30 flex flex-col items-center justify-center">
                  <Loader2 className="w-12 h-12 text-primary animate-spin mb-4" />
                  <p className="text-lg font-medium">Generating your video...</p>
                  <p className="text-sm text-muted-foreground mt-2">
                    This may take a few minutes
                  </p>
                  <Badge className={getStatusInfo(video.status).color + " mt-4"}>
                    {getStatusInfo(video.status).label}
                  </Badge>
                </div>
              ) : video?.status === "failed" ? (
                <div className="aspect-video rounded-lg bg-red-500/5 border border-red-500/20 flex flex-col items-center justify-center">
                  <AlertCircle className="w-12 h-12 text-red-500 mb-4" />
                  <p className="text-lg font-medium text-red-500">Video Generation Failed</p>
                  <p className="text-sm text-muted-foreground mt-2 max-w-md text-center">
                    {video.error_message || "An error occurred during video generation."}
                  </p>
                  <Button 
                    className="mt-4"
                    onClick={() => setVideo(null)}
                    data-testid="try-again-btn"
                  >
                    <RefreshCw className="w-4 h-4 mr-2" />
                    Try Again
                  </Button>
                </div>
              ) : (
                <div className="aspect-video rounded-lg bg-secondary/30 flex flex-col items-center justify-center">
                  <User2 className="w-16 h-16 text-muted-foreground mb-4" />
                  <p className="text-lg font-medium">No video generated yet</p>
                  <p className="text-sm text-muted-foreground mt-2">
                    Configure your avatar and voice settings, then generate
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Avatar Selection */}
          <Card className="border-border">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <User2 className="w-5 h-5 text-blue-400" />
                Select Avatar
              </CardTitle>
              <CardDescription>
                Choose an AI presenter for your video
              </CardDescription>
            </CardHeader>
            <CardContent>
              <RadioGroup
                value={selectedAvatar}
                onValueChange={setSelectedAvatar}
                className="grid grid-cols-2 md:grid-cols-3 gap-4"
              >
                {avatars?.map((avatar) => (
                  <Label
                    key={avatar.id}
                    className={cn(
                      "flex flex-col items-center p-4 rounded-lg border-2 cursor-pointer transition-all",
                      selectedAvatar === avatar.id
                        ? "border-primary bg-primary/5"
                        : "border-border hover:border-primary/50"
                    )}
                    data-testid={`avatar-${avatar.id}`}
                  >
                    <RadioGroupItem value={avatar.id} className="sr-only" />
                    <div className="w-20 h-20 rounded-full overflow-hidden mb-3 bg-secondary">
                      {avatar.preview_url ? (
                        <img 
                          src={avatar.preview_url} 
                          alt={avatar.name}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center">
                          <User2 className="w-8 h-8 text-muted-foreground" />
                        </div>
                      )}
                    </div>
                    <span className="font-medium text-sm">{avatar.name}</span>
                    <span className="text-xs text-muted-foreground capitalize">{avatar.style}</span>
                  </Label>
                ))}
              </RadioGroup>
            </CardContent>
          </Card>
        </div>

        {/* Sidebar Settings */}
        <div className="col-span-12 lg:col-span-4 space-y-6">
          {/* Voice Selection */}
          <Card className="border-border">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Mic className="w-5 h-5 text-green-400" />
                Voice Settings
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label>Select Voice</Label>
                <Select value={selectedVoice} onValueChange={setSelectedVoice}>
                  <SelectTrigger className="mt-2" data-testid="voice-select">
                    <SelectValue placeholder="Choose a voice" />
                  </SelectTrigger>
                  <SelectContent>
                    {voices?.map((voice) => (
                      <SelectItem key={voice.id} value={voice.id}>
                        <div className="flex items-center gap-2">
                          <span>{voice.name}</span>
                          <Badge variant="outline" className="text-xs">
                            {voice.language}
                          </Badge>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Video Settings */}
          <Card className="border-border">
            <CardHeader>
              <CardTitle>Video Settings</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label>Aspect Ratio</Label>
                <Select value={aspectRatio} onValueChange={setAspectRatio}>
                  <SelectTrigger className="mt-2" data-testid="aspect-ratio-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="16:9">16:9 (YouTube)</SelectItem>
                    <SelectItem value="9:16">9:16 (Shorts/Reels)</SelectItem>
                    <SelectItem value="1:1">1:1 (Square)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div>
                <Label>Background Color</Label>
                <div className="flex items-center gap-3 mt-2">
                  <input
                    type="color"
                    value={backgroundColor}
                    onChange={(e) => setBackgroundColor(e.target.value)}
                    className="w-12 h-10 rounded cursor-pointer border border-border"
                    data-testid="background-color-input"
                  />
                  <span className="text-sm font-mono text-muted-foreground">
                    {backgroundColor}
                  </span>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Generate Button */}
          <Card className="border-border bg-primary/5">
            <CardContent className="p-6">
              <Button
                className="w-full glow-red"
                size="lg"
                onClick={handleGenerateVideo}
                disabled={
                  isGeneratingVideo || 
                  !selectedAvatar || 
                  !selectedVoice || 
                  !currentScript ||
                  video?.status === "processing"
                }
                data-testid="generate-video-btn"
              >
                {isGeneratingVideo || video?.status === "processing" ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Play className="w-5 h-5 mr-2" />
                    Generate Video
                  </>
                )}
              </Button>
              
              {!currentScript && (
                <p className="text-xs text-yellow-500 text-center mt-3">
                  Please generate a script first
                </p>
              )}
              
              {(!selectedAvatar || !selectedVoice) && currentScript && (
                <p className="text-xs text-muted-foreground text-center mt-3">
                  Select an avatar and voice to continue
                </p>
              )}
            </CardContent>
          </Card>

          {/* Demo Mode Notice */}
          <Card className="border-border border-dashed">
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <AlertCircle className="w-5 h-5 text-yellow-500 shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-medium text-yellow-500">Demo Mode Active</p>
                  <p className="text-muted-foreground mt-1">
                    HeyGen and ElevenLabs APIs are running in demo mode. 
                    Add your API keys to generate real videos.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default AvatarStudio;
