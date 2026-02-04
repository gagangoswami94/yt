import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { apiService } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { 
  ArrowLeft, 
  Scissors, 
  Video, 
  Music, 
  Sparkles,
  Clock,
  Loader2,
  Eye,
  Volume2,
  ThumbsUp,
  Palette,
  Zap
} from "lucide-react";
import { toast } from "sonner";

const EditingBlueprint = () => {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const currentProject = useAppStore((state) => state.currentProject);
  const currentScript = useAppStore((state) => state.currentScript);
  const currentBlueprint = useAppStore((state) => state.currentBlueprint);
  const setCurrentBlueprint = useAppStore((state) => state.setCurrentBlueprint);
  const isGeneratingBlueprint = useAppStore((state) => state.isGeneratingBlueprint);
  const setIsGeneratingBlueprint = useAppStore((state) => state.setIsGeneratingBlueprint);
  const templates = useAppStore((state) => state.templates);
  
  const [loading, setLoading] = useState(true);
  const [blueprint, setBlueprint] = useState(null);
  const [selectedStyle, setSelectedStyle] = useState("mr_beast");

  useEffect(() => {
    const fetchBlueprint = async () => {
      try {
        setLoading(true);
        if (currentBlueprint && currentBlueprint.project_id === projectId) {
          setBlueprint(currentBlueprint);
        } else {
          try {
            const response = await apiService.getEditingBlueprintByProject(projectId);
            setBlueprint(response.data);
            setCurrentBlueprint(response.data);
          } catch (e) {
            // No blueprint yet
          }
        }
      } catch (error) {
        console.error("Error fetching blueprint:", error);
      } finally {
        setLoading(false);
      }
    };
    
    fetchBlueprint();
  }, [projectId, currentBlueprint, setCurrentBlueprint]);

  const handleGenerateBlueprint = async () => {
    if (!currentScript) {
      toast.error("Please generate a script first");
      return;
    }
    
    setIsGeneratingBlueprint(true);
    try {
      const response = await apiService.generateEditingBlueprint(currentScript.id, selectedStyle);
      setBlueprint(response.data);
      setCurrentBlueprint(response.data);
      toast.success("Editing blueprint generated!");
    } catch (error) {
      console.error("Error generating blueprint:", error);
      toast.error("Failed to generate editing blueprint");
    } finally {
      setIsGeneratingBlueprint(false);
    }
  };

  const getInstructionIcon = (type) => {
    const icons = {
      cut: Scissors,
      broll: Video,
      text_overlay: Eye,
      sfx: Volume2,
      music: Music,
      zoom: Zap,
      transition: Sparkles,
      subscribe_animation: ThumbsUp,
      like_prompt: ThumbsUp,
      comment_cta: ThumbsUp,
    };
    return icons[type] || Scissors;
  };

  const getInstructionColor = (type) => {
    const colors = {
      cut: "text-red-400 bg-red-400/10",
      broll: "text-blue-400 bg-blue-400/10",
      text_overlay: "text-purple-400 bg-purple-400/10",
      sfx: "text-yellow-400 bg-yellow-400/10",
      music: "text-green-400 bg-green-400/10",
      zoom: "text-orange-400 bg-orange-400/10",
      transition: "text-pink-400 bg-pink-400/10",
      subscribe_animation: "text-primary bg-primary/10",
      like_prompt: "text-primary bg-primary/10",
      comment_cta: "text-primary bg-primary/10",
    };
    return colors[type] || "text-muted-foreground bg-muted";
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-1/3" />
        <Skeleton className="h-64" />
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="editing-blueprint">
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
            <h1 className="font-heading text-4xl font-bold tracking-tight">Editing Blueprint</h1>
            <p className="text-muted-foreground mt-2">
              Comprehensive editing instructions for {currentProject?.title}
            </p>
          </div>
        </div>
      </div>

      {!blueprint ? (
        <Card className="border-border">
          <CardContent className="p-8 text-center">
            <Scissors className="w-16 h-16 text-muted-foreground mx-auto mb-6" />
            <h2 className="font-heading text-2xl font-semibold mb-2">Generate Editing Blueprint</h2>
            <p className="text-muted-foreground mb-6 max-w-md mx-auto">
              Get detailed editing instructions including cuts, B-roll, music, sound effects, and engagement elements.
            </p>
            
            <div className="max-w-xs mx-auto mb-6">
              <Label className="text-sm text-muted-foreground">Editing Style</Label>
              <Select value={selectedStyle} onValueChange={setSelectedStyle}>
                <SelectTrigger className="mt-2" data-testid="style-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {templates?.editing_styles?.map((style) => (
                    <SelectItem key={style.id} value={style.id}>
                      <div>
                        <p className="font-medium">{style.name}</p>
                        <p className="text-xs text-muted-foreground">{style.description}</p>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <Button
              size="lg"
              onClick={handleGenerateBlueprint}
              disabled={isGeneratingBlueprint || !currentScript}
              className="glow-red"
              data-testid="generate-blueprint-btn"
            >
              {isGeneratingBlueprint ? (
                <>
                  <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                  Generating Blueprint...
                </>
              ) : (
                <>
                  <Scissors className="w-5 h-5 mr-2" />
                  Generate Blueprint
                </>
              )}
            </Button>
            
            {!currentScript && (
              <p className="text-sm text-yellow-500 mt-4">
                Please generate a script first before creating an editing blueprint.
              </p>
            )}
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {/* Blueprint Info */}
          <Card className="border-border">
            <CardContent className="p-6">
              <div className="flex items-center justify-between flex-wrap gap-4">
                <div className="flex items-center gap-4">
                  <Badge variant="outline" className="capitalize">
                    <Palette className="w-3 h-3 mr-1" />
                    {blueprint.style_preset?.replace('_', ' ')} Style
                  </Badge>
                  {blueprint.color_grading && (
                    <Badge variant="secondary">
                      Color: {blueprint.color_grading}
                    </Badge>
                  )}
                </div>
                {blueprint.pacing_notes && (
                  <p className="text-sm text-muted-foreground">
                    Pacing: {blueprint.pacing_notes}
                  </p>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Instructions Tabs */}
          <Tabs defaultValue="visual" className="space-y-6">
            <TabsList className="grid grid-cols-3 w-full max-w-md">
              <TabsTrigger value="visual" data-testid="tab-visual">
                <Video className="w-4 h-4 mr-2" />
                Visual
              </TabsTrigger>
              <TabsTrigger value="audio" data-testid="tab-audio">
                <Music className="w-4 h-4 mr-2" />
                Audio
              </TabsTrigger>
              <TabsTrigger value="engagement" data-testid="tab-engagement">
                <ThumbsUp className="w-4 h-4 mr-2" />
                Engagement
              </TabsTrigger>
            </TabsList>

            {/* Visual Instructions */}
            <TabsContent value="visual">
              <Card className="border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Video className="w-5 h-5 text-primary" />
                    Visual Editing Instructions
                  </CardTitle>
                  <CardDescription>
                    Cuts, B-roll, text overlays, zooms, and transitions
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-[500px]">
                    <div className="space-y-3">
                      {blueprint.visual_instructions?.map((instruction, index) => {
                        const Icon = getInstructionIcon(instruction.instruction_type);
                        return (
                          <motion.div
                            key={index}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.05 }}
                            className="instruction-card p-4 bg-secondary/30 rounded-lg border border-border pl-6"
                          >
                            <div className="flex items-start gap-4">
                              <div className={`p-2 rounded-lg ${getInstructionColor(instruction.instruction_type)}`}>
                                <Icon className="w-4 h-4" />
                              </div>
                              <div className="flex-1">
                                <div className="flex items-center gap-2 mb-2">
                                  <Badge variant="outline" className="font-mono text-xs">
                                    <Clock className="w-3 h-3 mr-1" />
                                    {instruction.timestamp}
                                  </Badge>
                                  <Badge variant="secondary" className="capitalize text-xs">
                                    {instruction.instruction_type?.replace('_', ' ')}
                                  </Badge>
                                  {instruction.duration && (
                                    <Badge variant="outline" className="text-xs">
                                      {instruction.duration}
                                    </Badge>
                                  )}
                                </div>
                                <p className="text-sm">{instruction.description}</p>
                                {instruction.asset_suggestion && (
                                  <p className="text-xs text-muted-foreground mt-2">
                                    Asset: {instruction.asset_suggestion}
                                  </p>
                                )}
                              </div>
                            </div>
                          </motion.div>
                        );
                      })}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Audio Instructions */}
            <TabsContent value="audio">
              <Card className="border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Music className="w-5 h-5 text-green-400" />
                    Audio Editing Instructions
                  </CardTitle>
                  <CardDescription>
                    Music, sound effects, audio ducking, and silence
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-[500px]">
                    <div className="space-y-3">
                      {blueprint.audio_instructions?.map((instruction, index) => {
                        const Icon = getInstructionIcon(instruction.instruction_type);
                        return (
                          <motion.div
                            key={index}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.05 }}
                            className="instruction-card p-4 bg-secondary/30 rounded-lg border border-border pl-6"
                          >
                            <div className="flex items-start gap-4">
                              <div className={`p-2 rounded-lg ${getInstructionColor(instruction.instruction_type)}`}>
                                <Icon className="w-4 h-4" />
                              </div>
                              <div className="flex-1">
                                <div className="flex items-center gap-2 mb-2">
                                  <Badge variant="outline" className="font-mono text-xs">
                                    <Clock className="w-3 h-3 mr-1" />
                                    {instruction.timestamp}
                                  </Badge>
                                  <Badge variant="secondary" className="capitalize text-xs">
                                    {instruction.instruction_type?.replace('_', ' ')}
                                  </Badge>
                                  {instruction.duration && (
                                    <Badge variant="outline" className="text-xs">
                                      {instruction.duration}
                                    </Badge>
                                  )}
                                </div>
                                <p className="text-sm">{instruction.description}</p>
                                {instruction.asset_suggestion && (
                                  <p className="text-xs text-muted-foreground mt-2">
                                    Suggestion: {instruction.asset_suggestion}
                                  </p>
                                )}
                              </div>
                            </div>
                          </motion.div>
                        );
                      })}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Engagement Elements */}
            <TabsContent value="engagement">
              <Card className="border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <ThumbsUp className="w-5 h-5 text-primary" />
                    Engagement Elements
                  </CardTitle>
                  <CardDescription>
                    Subscribe buttons, like prompts, and call-to-actions
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-[500px]">
                    <div className="space-y-3">
                      {blueprint.engagement_elements?.map((element, index) => {
                        const Icon = getInstructionIcon(element.instruction_type);
                        return (
                          <motion.div
                            key={index}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.05 }}
                            className="instruction-card p-4 bg-primary/5 rounded-lg border border-primary/20 pl-6"
                          >
                            <div className="flex items-start gap-4">
                              <div className="p-2 rounded-lg bg-primary/10 text-primary">
                                <Icon className="w-4 h-4" />
                              </div>
                              <div className="flex-1">
                                <div className="flex items-center gap-2 mb-2">
                                  <Badge variant="outline" className="font-mono text-xs">
                                    <Clock className="w-3 h-3 mr-1" />
                                    {element.timestamp}
                                  </Badge>
                                  <Badge className="bg-primary/20 text-primary capitalize text-xs">
                                    {element.instruction_type?.replace('_', ' ')}
                                  </Badge>
                                  {element.duration && (
                                    <Badge variant="outline" className="text-xs">
                                      {element.duration}
                                    </Badge>
                                  )}
                                </div>
                                <p className="text-sm">{element.description}</p>
                              </div>
                            </div>
                          </motion.div>
                        );
                      })}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </div>
      )}
    </div>
  );
};

export default EditingBlueprint;
