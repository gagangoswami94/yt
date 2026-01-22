import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { apiService } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { copyToClipboard } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { 
  ArrowLeft, 
  Copy, 
  Check, 
  Lightbulb, 
  Clock,
  Hash,
  FileText,
  Sparkles,
  MessageSquare,
  Volume2,
  Loader2
} from "lucide-react";
import { toast } from "sonner";

const ScriptEditor = () => {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const currentProject = useAppStore((state) => state.currentProject);
  const currentScript = useAppStore((state) => state.currentScript);
  const setCurrentScript = useAppStore((state) => state.setCurrentScript);
  
  const [loading, setLoading] = useState(true);
  const [script, setScript] = useState(null);
  const [deliveryGuidance, setDeliveryGuidance] = useState(null);
  const [generatingDelivery, setGeneratingDelivery] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState(null);
  const [selectedComponent, setSelectedComponent] = useState(0);

  useEffect(() => {
    const fetchScript = async () => {
      try {
        setLoading(true);
        if (currentScript && currentScript.project_id === projectId) {
          setScript(currentScript);
        } else {
          const response = await apiService.getScriptByProject(projectId);
          setScript(response.data);
          setCurrentScript(response.data);
        }
      } catch (error) {
        console.error("Error fetching script:", error);
        toast.error("Failed to load script");
        navigate(`/project/${projectId}`);
      } finally {
        setLoading(false);
      }
    };
    
    fetchScript();
  }, [projectId, currentScript, setCurrentScript, navigate]);

  const handleCopy = async (text, index) => {
    await copyToClipboard(text);
    setCopiedIndex(index);
    toast.success("Copied to clipboard");
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const handleGenerateDelivery = async () => {
    if (!script) return;
    
    setGeneratingDelivery(true);
    try {
      const response = await apiService.generateDelivery(script.id);
      setDeliveryGuidance(response.data.delivery_guidance);
      toast.success("Delivery guidance generated!");
    } catch (error) {
      console.error("Error generating delivery:", error);
      toast.error("Failed to generate delivery guidance");
    } finally {
      setGeneratingDelivery(false);
    }
  };

  const getComponentIcon = (type) => {
    const icons = {
      hook: Sparkles,
      introduction: FileText,
      segment: MessageSquare,
      transition: ArrowLeft,
      cta: Volume2,
      conclusion: Check,
    };
    return icons[type] || FileText;
  };

  const getComponentColor = (type) => {
    const colors = {
      hook: "text-primary bg-primary/10",
      introduction: "text-blue-400 bg-blue-400/10",
      segment: "text-purple-400 bg-purple-400/10",
      transition: "text-yellow-400 bg-yellow-400/10",
      cta: "text-green-400 bg-green-400/10",
      conclusion: "text-orange-400 bg-orange-400/10",
    };
    return colors[type] || "text-muted-foreground bg-muted";
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-1/3" />
        <div className="grid grid-cols-12 gap-6">
          <div className="col-span-8 space-y-4">
            <Skeleton className="h-64" />
            <Skeleton className="h-64" />
          </div>
          <div className="col-span-4 space-y-4">
            <Skeleton className="h-48" />
            <Skeleton className="h-48" />
          </div>
        </div>
      </div>
    );
  }

  if (!script) {
    return null;
  }

  return (
    <div className="space-y-6" data-testid="script-editor">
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
            <h1 className="font-heading text-4xl font-bold tracking-tight">Script Editor</h1>
            <p className="text-muted-foreground mt-2">{currentProject?.title || script.title}</p>
          </div>
          {script.estimated_runtime && (
            <Badge variant="outline" className="gap-1">
              <Clock className="w-3 h-3" />
              {script.estimated_runtime}
            </Badge>
          )}
        </div>
      </div>

      <Tabs defaultValue="script" className="space-y-6">
        <TabsList>
          <TabsTrigger value="script" data-testid="tab-script">Script</TabsTrigger>
          <TabsTrigger value="hooks" data-testid="tab-hooks">Hooks ({script.hooks?.length || 0})</TabsTrigger>
          <TabsTrigger value="seo" data-testid="tab-seo">SEO & Meta</TabsTrigger>
          <TabsTrigger value="delivery" data-testid="tab-delivery">Delivery Guide</TabsTrigger>
        </TabsList>

        {/* Script Tab */}
        <TabsContent value="script" className="space-y-6">
          <div className="grid grid-cols-12 gap-6">
            {/* Script Components Navigation */}
            <Card className="col-span-12 lg:col-span-3 border-border">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium">Script Structure</CardTitle>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-[400px]">
                  <div className="space-y-1">
                    {script.components?.map((comp, index) => {
                      const Icon = getComponentIcon(comp.type);
                      return (
                        <button
                          key={index}
                          onClick={() => setSelectedComponent(index)}
                          className={`w-full text-left p-3 rounded-lg transition-colors ${
                            selectedComponent === index
                              ? "bg-primary/10 border border-primary/30"
                              : "hover:bg-secondary"
                          }`}
                          data-testid={`script-component-${index}`}
                        >
                          <div className="flex items-center gap-2">
                            <div className={`p-1.5 rounded ${getComponentColor(comp.type)}`}>
                              <Icon className="w-3 h-3" />
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-medium capitalize truncate">
                                {comp.type.replace('_', ' ')}
                              </p>
                              {comp.timestamp_start && (
                                <p className="text-xs text-muted-foreground font-mono">
                                  {comp.timestamp_start}
                                </p>
                              )}
                            </div>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </ScrollArea>
              </CardContent>
            </Card>

            {/* Script Content */}
            <Card className="col-span-12 lg:col-span-9 border-border">
              <CardContent className="p-6">
                {script.components?.[selectedComponent] && (
                  <motion.div
                    key={selectedComponent}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="space-y-6"
                  >
                    {/* Component Header */}
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className={`p-2 rounded-lg ${getComponentColor(script.components[selectedComponent].type)}`}>
                          {(() => {
                            const Icon = getComponentIcon(script.components[selectedComponent].type);
                            return <Icon className="w-5 h-5" />;
                          })()}
                        </div>
                        <div>
                          <h3 className="font-heading text-xl font-semibold capitalize">
                            {script.components[selectedComponent].type.replace('_', ' ')}
                          </h3>
                          {script.components[selectedComponent].timestamp_start && (
                            <p className="text-sm text-muted-foreground font-mono">
                              {script.components[selectedComponent].timestamp_start} - {script.components[selectedComponent].timestamp_end}
                            </p>
                          )}
                        </div>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleCopy(script.components[selectedComponent].content, selectedComponent)}
                        data-testid="copy-component-btn"
                      >
                        {copiedIndex === selectedComponent ? (
                          <Check className="w-4 h-4 mr-2 text-green-500" />
                        ) : (
                          <Copy className="w-4 h-4 mr-2" />
                        )}
                        Copy
                      </Button>
                    </div>

                    {/* Content */}
                    <div className="bg-secondary/30 rounded-lg p-6 border border-border">
                      <p className="text-lg leading-relaxed whitespace-pre-wrap">
                        {script.components[selectedComponent].content}
                      </p>
                    </div>

                    {/* Delivery Notes */}
                    {script.components[selectedComponent].delivery_notes && (
                      <div className="bg-primary/5 border border-primary/20 rounded-lg p-4">
                        <p className="text-sm font-medium text-primary mb-2">Delivery Notes</p>
                        <p className="text-sm text-muted-foreground">
                          {script.components[selectedComponent].delivery_notes}
                        </p>
                      </div>
                    )}

                    {/* Additional Info */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                      {script.components[selectedComponent].emotion && (
                        <div className="bg-secondary/30 rounded-lg p-3">
                          <p className="text-xs text-muted-foreground">Emotion</p>
                          <p className="font-medium capitalize mt-1">{script.components[selectedComponent].emotion}</p>
                        </div>
                      )}
                      {script.components[selectedComponent].pacing && (
                        <div className="bg-secondary/30 rounded-lg p-3">
                          <p className="text-xs text-muted-foreground">Pacing</p>
                          <p className="font-medium capitalize mt-1">{script.components[selectedComponent].pacing}</p>
                        </div>
                      )}
                      {script.components[selectedComponent].camera_direction && (
                        <div className="bg-secondary/30 rounded-lg p-3 col-span-2">
                          <p className="text-xs text-muted-foreground">Camera Direction</p>
                          <p className="font-medium mt-1">{script.components[selectedComponent].camera_direction}</p>
                        </div>
                      )}
                    </div>

                    {/* Emphasis Words */}
                    {script.components[selectedComponent].emphasis_words?.length > 0 && (
                      <div>
                        <p className="text-sm font-medium mb-2">Words to Emphasize</p>
                        <div className="flex flex-wrap gap-2">
                          {script.components[selectedComponent].emphasis_words.map((word, i) => (
                            <Badge key={i} variant="outline" className="bg-primary/5">
                              {word}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </motion.div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Hooks Tab */}
        <TabsContent value="hooks">
          <Card className="border-border">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Lightbulb className="w-5 h-5 text-primary" />
                Generated Hooks
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {script.hooks?.map((hook, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="flex items-start justify-between p-4 bg-secondary/30 rounded-lg border border-border hover:border-primary/30 transition-colors"
                  >
                    <div className="flex items-start gap-3">
                      <span className="text-sm font-mono text-muted-foreground mt-1">
                        #{index + 1}
                      </span>
                      <p className="text-lg">"{hook}"</p>
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleCopy(hook, `hook-${index}`)}
                      data-testid={`copy-hook-${index}`}
                    >
                      {copiedIndex === `hook-${index}` ? (
                        <Check className="w-4 h-4 text-green-500" />
                      ) : (
                        <Copy className="w-4 h-4" />
                      )}
                    </Button>
                  </motion.div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* SEO Tab */}
        <TabsContent value="seo" className="space-y-6">
          {/* Title Suggestions */}
          <Card className="border-border">
            <CardHeader>
              <CardTitle>Video Title Suggestions</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                {script.video_title_suggestions?.map((title, index) => (
                  <div
                    key={index}
                    className="flex items-center justify-between p-3 bg-secondary/30 rounded-lg"
                  >
                    <p>{title}</p>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleCopy(title, `title-${index}`)}
                    >
                      {copiedIndex === `title-${index}` ? (
                        <Check className="w-4 h-4 text-green-500" />
                      ) : (
                        <Copy className="w-4 h-4" />
                      )}
                    </Button>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Thumbnail Ideas */}
          <Card className="border-border">
            <CardHeader>
              <CardTitle>Thumbnail Text Ideas</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {script.thumbnail_ideas?.map((idea, index) => (
                  <div
                    key={index}
                    className="p-4 bg-secondary/30 rounded-lg border border-border"
                  >
                    <p className="font-medium">{idea}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Description & Hashtags */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card className="border-border">
              <CardHeader>
                <CardTitle>Video Description</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="relative">
                  <pre className="whitespace-pre-wrap text-sm text-muted-foreground bg-secondary/30 p-4 rounded-lg">
                    {script.video_description}
                  </pre>
                  <Button
                    variant="outline"
                    size="sm"
                    className="absolute top-2 right-2"
                    onClick={() => handleCopy(script.video_description, 'description')}
                  >
                    {copiedIndex === 'description' ? (
                      <Check className="w-4 h-4" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </Button>
                </div>
              </CardContent>
            </Card>

            <Card className="border-border">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Hash className="w-5 h-5" />
                  Hashtags
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {script.hashtags?.map((tag, index) => (
                    <Badge
                      key={index}
                      variant="secondary"
                      className="cursor-pointer hover:bg-primary/20"
                      onClick={() => handleCopy(`#${tag}`, `tag-${index}`)}
                    >
                      #{tag}
                    </Badge>
                  ))}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  className="mt-4"
                  onClick={() => handleCopy(script.hashtags?.map(t => `#${t}`).join(' '), 'all-tags')}
                >
                  {copiedIndex === 'all-tags' ? (
                    <Check className="w-4 h-4 mr-2" />
                  ) : (
                    <Copy className="w-4 h-4 mr-2" />
                  )}
                  Copy All
                </Button>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Delivery Guide Tab */}
        <TabsContent value="delivery">
          <Card className="border-border">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <Volume2 className="w-5 h-5 text-primary" />
                  Delivery Guidance
                </CardTitle>
                {!deliveryGuidance && (
                  <Button
                    onClick={handleGenerateDelivery}
                    disabled={generatingDelivery}
                    data-testid="generate-delivery-btn"
                  >
                    {generatingDelivery ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Generating...
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4 mr-2" />
                        Generate Delivery Guide
                      </>
                    )}
                  </Button>
                )}
              </div>
            </CardHeader>
            <CardContent>
              {deliveryGuidance ? (
                <ScrollArea className="h-[500px]">
                  <div className="space-y-4">
                    {deliveryGuidance.map((item, index) => (
                      <motion.div
                        key={index}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: index * 0.05 }}
                        className="p-4 bg-secondary/30 rounded-lg border border-border"
                      >
                        <p className="text-sm text-muted-foreground mb-2">Line {item.line_number}</p>
                        <p className="font-medium mb-4">"{item.text}"</p>
                        <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                          <div>
                            <p className="text-xs text-muted-foreground">Tone</p>
                            <p className="font-medium">{item.tone_instruction}</p>
                          </div>
                          <div>
                            <p className="text-xs text-muted-foreground">Emotion</p>
                            <p className="font-medium capitalize">{item.emotion_cue}</p>
                          </div>
                          <div>
                            <p className="text-xs text-muted-foreground">Pacing</p>
                            <p className="font-medium capitalize">{item.pacing}</p>
                          </div>
                          <div>
                            <p className="text-xs text-muted-foreground">Expression</p>
                            <p className="font-medium">{item.facial_expression}</p>
                          </div>
                          <div className="col-span-2">
                            <p className="text-xs text-muted-foreground">Camera</p>
                            <p className="font-medium">{item.camera_direction}</p>
                          </div>
                        </div>
                        {item.emphasis_words?.length > 0 && (
                          <div className="mt-3 flex items-center gap-2">
                            <span className="text-xs text-muted-foreground">Emphasize:</span>
                            {item.emphasis_words.map((word, i) => (
                              <Badge key={i} variant="outline" className="bg-primary/5 text-xs">
                                {word}
                              </Badge>
                            ))}
                          </div>
                        )}
                      </motion.div>
                    ))}
                  </div>
                </ScrollArea>
              ) : (
                <div className="text-center py-12">
                  <Volume2 className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                  <p className="text-muted-foreground">
                    Generate delivery guidance to get line-by-line instructions on tone, emotion, and pacing.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default ScriptEditor;
