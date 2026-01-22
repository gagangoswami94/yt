import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { apiService } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { 
  ArrowLeft, 
  ArrowRight, 
  Check, 
  Video, 
  FileText, 
  Users, 
  Palette,
  Globe,
  Sparkles,
  Loader2
} from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const steps = [
  { id: 1, title: "Video Format", icon: Video },
  { id: 2, title: "Content Type", icon: FileText },
  { id: 3, title: "Audience & Tone", icon: Users },
  { id: 4, title: "Topic Details", icon: Sparkles },
];

const NewProject = () => {
  const navigate = useNavigate();
  const templates = useAppStore((state) => state.templates);
  const addProject = useAppStore((state) => state.addProject);
  const setCurrentProject = useAppStore((state) => state.setCurrentProject);
  
  const [currentStep, setCurrentStep] = useState(1);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formData, setFormData] = useState({
    video_format: "",
    content_category: "",
    tone_style: "",
    target_audience: "general",
    language: "en",
    title: "",
    topic: "",
    description: "",
  });

  const handleChange = (field, value) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const canProceed = () => {
    switch (currentStep) {
      case 1:
        return formData.video_format !== "";
      case 2:
        return formData.content_category !== "";
      case 3:
        return formData.tone_style !== "" && formData.language !== "";
      case 4:
        return formData.title.trim() !== "" && formData.topic.trim() !== "";
      default:
        return false;
    }
  };

  const handleNext = () => {
    if (currentStep < steps.length) {
      setCurrentStep((prev) => prev + 1);
    }
  };

  const handleBack = () => {
    if (currentStep > 1) {
      setCurrentStep((prev) => prev - 1);
    }
  };

  const handleSubmit = async () => {
    if (!canProceed()) return;
    
    setIsSubmitting(true);
    try {
      const response = await apiService.createProject(formData);
      const newProject = response.data;
      addProject(newProject);
      setCurrentProject(newProject);
      toast.success("Project created successfully!");
      navigate(`/project/${newProject.id}`);
    } catch (error) {
      console.error("Error creating project:", error);
      toast.error("Failed to create project");
    } finally {
      setIsSubmitting(false);
    }
  };

  const progress = (currentStep / steps.length) * 100;

  return (
    <div className="max-w-4xl mx-auto" data-testid="new-project-page">
      {/* Header */}
      <div className="mb-8">
        <Button 
          variant="ghost" 
          onClick={() => navigate("/")}
          className="mb-4 -ml-2"
          data-testid="back-to-dashboard"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Dashboard
        </Button>
        <h1 className="font-heading text-4xl font-bold tracking-tight">Create New Project</h1>
        <p className="text-muted-foreground mt-2">Set up your video project in a few simple steps</p>
      </div>

      {/* Progress */}
      <div className="mb-8">
        <Progress value={progress} className="h-2 mb-4" />
        <div className="flex justify-between">
          {steps.map((step, index) => (
            <div
              key={step.id}
              className={cn(
                "flex items-center gap-2",
                currentStep >= step.id ? "text-foreground" : "text-muted-foreground"
              )}
            >
              <div
                className={cn(
                  "w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium transition-colors",
                  currentStep > step.id
                    ? "bg-primary text-primary-foreground"
                    : currentStep === step.id
                    ? "bg-primary/20 text-primary border border-primary"
                    : "bg-secondary text-muted-foreground"
                )}
              >
                {currentStep > step.id ? (
                  <Check className="w-4 h-4" />
                ) : (
                  step.id
                )}
              </div>
              <span className="hidden sm:inline text-sm font-medium">{step.title}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Step Content */}
      <Card className="border-border">
        <CardContent className="p-6">
          <AnimatePresence mode="wait">
            {currentStep === 1 && (
              <motion.div
                key="step1"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <div>
                  <h2 className="font-heading text-2xl font-semibold mb-2">Choose Video Format</h2>
                  <p className="text-muted-foreground">Select the format that best fits your content</p>
                </div>
                
                <RadioGroup
                  value={formData.video_format}
                  onValueChange={(value) => handleChange("video_format", value)}
                  className="grid grid-cols-1 md:grid-cols-2 gap-4"
                >
                  {templates?.video_formats?.map((format) => (
                    <Label
                      key={format.id}
                      className={cn(
                        "flex items-start p-4 rounded-lg border-2 cursor-pointer transition-all",
                        formData.video_format === format.id
                          ? "border-primary bg-primary/5"
                          : "border-border hover:border-primary/50"
                      )}
                      data-testid={`format-${format.id}`}
                    >
                      <RadioGroupItem value={format.id} className="sr-only" />
                      <div className="flex-1">
                        <div className="flex items-center justify-between mb-2">
                          <span className="font-semibold">{format.name}</span>
                          <Badge variant="outline">{format.aspect_ratio}</Badge>
                        </div>
                        <p className="text-sm text-muted-foreground">{format.duration}</p>
                      </div>
                    </Label>
                  ))}
                </RadioGroup>
              </motion.div>
            )}

            {currentStep === 2 && (
              <motion.div
                key="step2"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <div>
                  <h2 className="font-heading text-2xl font-semibold mb-2">Content Category</h2>
                  <p className="text-muted-foreground">What type of content are you creating?</p>
                </div>
                
                <RadioGroup
                  value={formData.content_category}
                  onValueChange={(value) => handleChange("content_category", value)}
                  className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3"
                >
                  {templates?.content_categories?.map((category) => (
                    <Label
                      key={category.id}
                      className={cn(
                        "flex flex-col items-center p-4 rounded-lg border-2 cursor-pointer transition-all text-center",
                        formData.content_category === category.id
                          ? "border-primary bg-primary/5"
                          : "border-border hover:border-primary/50"
                      )}
                      data-testid={`category-${category.id}`}
                    >
                      <RadioGroupItem value={category.id} className="sr-only" />
                      <span className="font-medium">{category.name}</span>
                    </Label>
                  ))}
                </RadioGroup>
              </motion.div>
            )}

            {currentStep === 3 && (
              <motion.div
                key="step3"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <div>
                  <h2 className="font-heading text-2xl font-semibold mb-2">Audience & Tone</h2>
                  <p className="text-muted-foreground">Define your target audience and content tone</p>
                </div>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="space-y-4">
                    <Label>Tone & Style</Label>
                    <RadioGroup
                      value={formData.tone_style}
                      onValueChange={(value) => handleChange("tone_style", value)}
                      className="space-y-2"
                    >
                      {templates?.tone_styles?.map((tone) => (
                        <Label
                          key={tone.id}
                          className={cn(
                            "flex items-center p-3 rounded-lg border-2 cursor-pointer transition-all",
                            formData.tone_style === tone.id
                              ? "border-primary bg-primary/5"
                              : "border-border hover:border-primary/50"
                          )}
                          data-testid={`tone-${tone.id}`}
                        >
                          <RadioGroupItem value={tone.id} className="mr-3" />
                          <span>{tone.name}</span>
                        </Label>
                      ))}
                    </RadioGroup>
                  </div>
                  
                  <div className="space-y-4">
                    <div>
                      <Label htmlFor="language">Language</Label>
                      <Select
                        value={formData.language}
                        onValueChange={(value) => handleChange("language", value)}
                      >
                        <SelectTrigger className="mt-2" data-testid="language-select">
                          <SelectValue placeholder="Select language" />
                        </SelectTrigger>
                        <SelectContent>
                          {templates?.languages?.map((lang) => (
                            <SelectItem key={lang.code} value={lang.code}>
                              {lang.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    
                    <div>
                      <Label htmlFor="target_audience">Target Audience</Label>
                      <Input
                        id="target_audience"
                        value={formData.target_audience}
                        onChange={(e) => handleChange("target_audience", e.target.value)}
                        placeholder="e.g., Tech enthusiasts, 18-35"
                        className="mt-2"
                        data-testid="target-audience-input"
                      />
                    </div>
                  </div>
                </div>
              </motion.div>
            )}

            {currentStep === 4 && (
              <motion.div
                key="step4"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
              >
                <div>
                  <h2 className="font-heading text-2xl font-semibold mb-2">Topic Details</h2>
                  <p className="text-muted-foreground">Describe what your video is about</p>
                </div>
                
                <div className="space-y-4">
                  <div>
                    <Label htmlFor="title">Project Title</Label>
                    <Input
                      id="title"
                      value={formData.title}
                      onChange={(e) => handleChange("title", e.target.value)}
                      placeholder="e.g., 5 AI Tools That Changed My Workflow"
                      className="mt-2"
                      data-testid="project-title-input"
                    />
                  </div>
                  
                  <div>
                    <Label htmlFor="topic">Topic / Main Idea</Label>
                    <Textarea
                      id="topic"
                      value={formData.topic}
                      onChange={(e) => handleChange("topic", e.target.value)}
                      placeholder="Describe the main topic of your video. Be specific about what you want to cover..."
                      className="mt-2 min-h-[100px]"
                      data-testid="project-topic-input"
                    />
                  </div>
                  
                  <div>
                    <Label htmlFor="description">Additional Notes (Optional)</Label>
                    <Textarea
                      id="description"
                      value={formData.description}
                      onChange={(e) => handleChange("description", e.target.value)}
                      placeholder="Any specific points, examples, or style preferences you want the AI to consider..."
                      className="mt-2 min-h-[80px]"
                      data-testid="project-description-input"
                    />
                  </div>
                </div>

                {/* Preview Summary */}
                <Card className="bg-secondary/50 border-border">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-medium text-muted-foreground">Project Summary</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2 text-sm">
                    <div className="flex gap-2 flex-wrap">
                      <Badge variant="outline" className="capitalize">{formData.video_format?.replace('_', ' ')}</Badge>
                      <Badge variant="outline" className="capitalize">{formData.content_category}</Badge>
                      <Badge variant="outline" className="capitalize">{formData.tone_style}</Badge>
                      <Badge variant="outline">{templates?.languages?.find(l => l.code === formData.language)?.name}</Badge>
                    </div>
                    <p className="text-muted-foreground">Audience: {formData.target_audience}</p>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Navigation */}
          <div className="flex justify-between mt-8 pt-6 border-t border-border">
            <Button
              variant="outline"
              onClick={handleBack}
              disabled={currentStep === 1}
              data-testid="step-back-btn"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            
            {currentStep < steps.length ? (
              <Button
                onClick={handleNext}
                disabled={!canProceed()}
                data-testid="step-next-btn"
              >
                Next
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            ) : (
              <Button
                onClick={handleSubmit}
                disabled={!canProceed() || isSubmitting}
                className="glow-red"
                data-testid="create-project-btn"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Creating...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4 mr-2" />
                    Create Project
                  </>
                )}
              </Button>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default NewProject;
