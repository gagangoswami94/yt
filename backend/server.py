from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks, UploadFile, File, Form
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any, Literal
import uuid
from datetime import datetime, timezone
from enum import Enum
import httpx
import json
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# API Keys
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')
HEYGEN_API_KEY = os.environ.get('HEYGEN_API_KEY', 'demo_mode')
ELEVENLABS_API_KEY = os.environ.get('ELEVENLABS_API_KEY', 'demo_mode')
DEEPL_API_KEY = os.environ.get('DEEPL_API_KEY', 'demo_mode')

# Create the main app
app = FastAPI(title="AI YouTube Content Studio API")

# Create routers
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== ENUMS ==============
class VideoFormat(str, Enum):
    SHORTS = "shorts"
    STANDARD = "standard"
    LONG_FORM = "long_form"
    LIVE_STREAM = "live_stream"

class ContentCategory(str, Enum):
    EDUCATION = "education"
    ENTERTAINMENT = "entertainment"
    REVIEW = "review"
    TUTORIAL = "tutorial"
    VLOG = "vlog"
    COMMENTARY = "commentary"
    NEWS = "news"
    PRODUCT_DEMO = "product_demo"
    STORYTELLING = "storytelling"
    COMEDY = "comedy"
    MOTIVATION = "motivation"

class ToneStyle(str, Enum):
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    ENERGETIC = "energetic"
    CALM = "calm"
    HUMOROUS = "humorous"
    SERIOUS = "serious"
    INSPIRATIONAL = "inspirational"

class ProjectStatus(str, Enum):
    DRAFT = "draft"
    SCRIPT_READY = "script_ready"
    EDITING_READY = "editing_ready"
    VIDEO_PROCESSING = "video_processing"
    COMPLETED = "completed"
    FAILED = "failed"

class VideoGenerationStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

# ============== MODELS ==============
class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    video_format: VideoFormat
    content_category: ContentCategory
    tone_style: ToneStyle
    target_audience: str = Field(default="general")
    language: str = Field(default="en")
    topic: str = Field(..., min_length=1)
    description: Optional[str] = None

class Project(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    video_format: VideoFormat
    content_category: ContentCategory
    tone_style: ToneStyle
    target_audience: str
    language: str
    topic: str
    description: Optional[str] = None
    status: ProjectStatus = ProjectStatus.DRAFT
    script_id: Optional[str] = None
    editing_blueprint_id: Optional[str] = None
    avatar_video_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ScriptComponent(BaseModel):
    type: str  # hook, introduction, segment, transition, cta, conclusion
    content: str
    timestamp_start: Optional[str] = None
    timestamp_end: Optional[str] = None
    delivery_notes: Optional[str] = None
    emotion: Optional[str] = None
    pacing: Optional[str] = None
    emphasis_words: Optional[List[str]] = None
    camera_direction: Optional[str] = None

class Script(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    title: str
    components: List[ScriptComponent] = []
    hooks: List[str] = []
    thumbnail_ideas: List[str] = []
    video_title_suggestions: List[str] = []
    video_description: Optional[str] = None
    hashtags: List[str] = []
    estimated_runtime: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DeliveryGuidance(BaseModel):
    line_number: int
    text: str
    tone_instruction: str
    emotion_cue: str
    pacing: str
    emphasis_words: List[str]
    camera_direction: str
    facial_expression: str

class EditingInstruction(BaseModel):
    timestamp: str
    instruction_type: str  # cut, broll, text_overlay, sfx, music, zoom, transition
    description: str
    asset_suggestion: Optional[str] = None
    duration: Optional[str] = None

class EditingBlueprint(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    script_id: str
    style_preset: str  # mr_beast, video_essay, tutorial, vlog, documentary
    visual_instructions: List[EditingInstruction] = []
    audio_instructions: List[EditingInstruction] = []
    engagement_elements: List[EditingInstruction] = []
    color_grading: Optional[str] = None
    pacing_notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AvatarVideo(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    script_id: str
    avatar_id: str
    voice_id: str
    background_type: str = "color"
    background_value: str = "#1a1a1a"
    aspect_ratio: str = "16:9"
    status: VideoGenerationStatus = VideoGenerationStatus.PENDING
    video_url: Optional[str] = None
    error_message: Optional[str] = None
    heygen_video_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

class Voice(BaseModel):
    id: str
    name: str
    language: str
    gender: str
    preview_url: Optional[str] = None
    provider: str = "elevenlabs"

class Avatar(BaseModel):
    id: str
    name: str
    preview_url: Optional[str] = None
    gender: str
    style: str

# ============== AI SERVICE ==============
class AIService:
    def __init__(self):
        self.api_key = EMERGENT_LLM_KEY
        self.max_retries = 2
    
    async def _call_llm(self, prompt: str, session_id: str, system_message: str) -> str:
        """Helper method to call LLM with retry logic"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        for attempt in range(self.max_retries):
            try:
                chat = LlmChat(
                    api_key=self.api_key,
                    session_id=session_id,
                    system_message=system_message
                ).with_model("anthropic", "claude-sonnet-4-5-20250929")
                
                response = await chat.send_message(UserMessage(text=prompt))
                return response
            except Exception as e:
                logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")
                if attempt == self.max_retries - 1:
                    raise
                await asyncio.sleep(1)
        return ""
    
    def _parse_json_response(self, response: str) -> Dict:
        """Parse JSON from LLM response"""
        json_str = response
        if "```json" in response:
            json_str = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            json_str = response.split("```")[1].split("```")[0]
        return json.loads(json_str.strip())
    
    async def generate_script(self, project: Project) -> Dict[str, Any]:
        format_info = {
            "shorts": "15-60 seconds",
            "standard": "5-15 minutes",
            "long_form": "15-60 minutes",
            "live_stream": "Flexible"
        }
        
        # Simplified prompt for faster response
        prompt = f"""Generate a YouTube video script as JSON.

Topic: {project.topic}
Title: {project.title}
Format: {project.video_format.value} ({format_info.get(project.video_format.value, '')})
Category: {project.content_category.value}
Tone: {project.tone_style.value}
Audience: {project.target_audience}

**Generate a JSON response with the following structure:**
{{
    "hooks": ["5 different attention-grabbing opening lines (first 3-5 seconds)"],
    "script_components": [
        {{
            "type": "hook",
            "content": "The opening hook text",
            "timestamp_start": "0:00",
            "timestamp_end": "0:05",
            "delivery_notes": "Say this energetically, lean into camera",
            "emotion": "excited",
            "pacing": "fast",
            "emphasis_words": ["key", "words", "to", "stress"],
            "camera_direction": "Close up, direct eye contact"
        }},
        // ... more components: introduction, segment_1, segment_2, etc., transition, cta, conclusion
    ],
    "thumbnail_ideas": ["3-5 eye-catching thumbnail text ideas"],
    "video_title_suggestions": ["5 SEO-optimized title options"],
    "video_description": "Complete YouTube description with timestamps",
    "hashtags": ["relevant", "hashtags", "for", "discovery"],
    "estimated_runtime": "X:XX - X:XX"
}}

Make the script engaging, retention-focused, and tailored to the specified tone and audience. Include B-roll suggestions inline where appropriate."""

        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"script-{project.id}",
                system_message="You are an expert YouTube content creator and scriptwriter. Always respond with valid JSON."
            ).with_model("anthropic", "claude-sonnet-4-5-20250929")
            
            response = await chat.send_message(UserMessage(text=prompt))
            
            # Parse JSON from response
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            
            return json.loads(json_str)
        except Exception as e:
            logger.error(f"Error generating script: {e}")
            raise HTTPException(status_code=500, detail=f"Script generation failed: {str(e)}")
    
    async def generate_hooks_only(self, topic: str, tone: str, category: str, count: int = 10) -> List[str]:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        prompt = f"""Generate {count} attention-grabbing YouTube video hooks for the following:
- Topic: {topic}
- Tone: {tone}
- Category: {category}

These hooks should be the first 3-5 seconds of a video. Make them:
1. Create curiosity or urgency
2. Make a bold claim or ask a provocative question
3. Promise value immediately
4. Use pattern interrupts

Respond with a JSON array of hooks:
["Hook 1", "Hook 2", ...]"""

        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"hooks-{uuid.uuid4()}",
                system_message="You are a viral content expert. Respond with valid JSON arrays only."
            ).with_model("anthropic", "claude-sonnet-4-5-20250929")
            
            response = await chat.send_message(UserMessage(text=prompt))
            
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            
            return json.loads(json_str)
        except Exception as e:
            logger.error(f"Error generating hooks: {e}")
            raise HTTPException(status_code=500, detail=f"Hook generation failed: {str(e)}")
    
    async def generate_delivery_guidance(self, script_text: str, tone: str) -> List[Dict]:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        prompt = f"""Analyze this script and provide line-by-line delivery guidance:

**Script:**
{script_text}

**Desired Tone:** {tone}

For each line/sentence, provide a JSON array with:
{{
    "line_number": 1,
    "text": "The actual line from script",
    "tone_instruction": "How to say it (e.g., 'Say this energetically', 'Pause for effect here')",
    "emotion_cue": "excited/serious/empathetic/humorous/surprised/curious",
    "pacing": "fast/medium/slow",
    "emphasis_words": ["words", "to", "stress"],
    "camera_direction": "Look directly at camera/Gesture with hands/Lean in",
    "facial_expression": "Smile/Serious face/Raised eyebrows/etc."
}}

Respond with a JSON array of these objects."""

        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"delivery-{uuid.uuid4()}",
                system_message="You are a presentation coach and delivery expert. Respond with valid JSON."
            ).with_model("anthropic", "claude-sonnet-4-5-20250929")
            
            response = await chat.send_message(UserMessage(text=prompt))
            
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            
            return json.loads(json_str)
        except Exception as e:
            logger.error(f"Error generating delivery guidance: {e}")
            raise HTTPException(status_code=500, detail=f"Delivery guidance generation failed: {str(e)}")
    
    async def generate_editing_blueprint(self, script: Script, style_preset: str) -> Dict[str, Any]:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        style_guides = {
            "mr_beast": "Fast cuts every 2-3 seconds, constant text overlays, high-energy music, zoom effects on key words, sound effects for emphasis, dynamic b-roll",
            "video_essay": "Longer shots 5-8 seconds, smooth transitions, contemplative music, artistic b-roll, minimal text overlays, color grading",
            "tutorial": "Clear cuts at logical points, step numbers on screen, screen recordings, callout boxes for important info, moderate pacing",
            "vlog": "Natural pacing, jump cuts only when needed, personal b-roll, subtle background music, authentic feel, minimal effects",
            "documentary": "Cinematic shots, narrative pacing, interview cuts, archive footage suggestions, ambient sound design"
        }
        
        script_text = "\n".join([f"[{c.type}] {c.content}" for c in script.components])
        
        prompt = f"""Create a comprehensive editing blueprint for this video script:

**Script:**
{script_text}

**Style Preset:** {style_preset}
**Style Guide:** {style_guides.get(style_preset, 'Standard editing')}

Generate a detailed JSON response:
{{
    "visual_instructions": [
        {{
            "timestamp": "0:00-0:05",
            "instruction_type": "cut/broll/text_overlay/zoom/transition",
            "description": "What to do at this moment",
            "asset_suggestion": "Suggested stock footage/graphic",
            "duration": "2s"
        }}
    ],
    "audio_instructions": [
        {{
            "timestamp": "0:00",
            "instruction_type": "sfx/music/ducking/silence",
            "description": "Audio instruction",
            "asset_suggestion": "e.g., 'whoosh sound', 'upbeat electronic'",
            "duration": "throughout"
        }}
    ],
    "engagement_elements": [
        {{
            "timestamp": "0:30",
            "instruction_type": "subscribe_animation/like_prompt/comment_cta",
            "description": "Add subscribe button animation",
            "duration": "2s"
        }}
    ],
    "color_grading": "Overall color/mood recommendation",
    "pacing_notes": "General pacing guidance"
}}"""

        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"editing-{uuid.uuid4()}",
                system_message="You are a professional video editor. Respond with valid JSON."
            ).with_model("anthropic", "claude-sonnet-4-5-20250929")
            
            response = await chat.send_message(UserMessage(text=prompt))
            
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            
            return json.loads(json_str)
        except Exception as e:
            logger.error(f"Error generating editing blueprint: {e}")
            raise HTTPException(status_code=500, detail=f"Editing blueprint generation failed: {str(e)}")
    
    async def translate_text(self, text: str, target_language: str) -> str:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        prompt = f"""Translate the following text to {target_language}. 
Maintain the natural flow and adapt cultural references appropriately.
Do not translate literally - make it sound natural in the target language.

Text to translate:
{text}

Respond with ONLY the translated text, nothing else."""

        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"translate-{uuid.uuid4()}",
                system_message="You are a professional translator. Respond with only the translated text."
            ).with_model("anthropic", "claude-sonnet-4-5-20250929")
            
            response = await chat.send_message(UserMessage(text=prompt))
            return response.strip()
        except Exception as e:
            logger.error(f"Error translating: {e}")
            raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")

ai_service = AIService()

# ============== HEYGEN SERVICE (Demo Mode Available) ==============
class HeyGenService:
    def __init__(self):
        self.api_key = HEYGEN_API_KEY
        self.base_url = "https://api.heygen.com"
        self.demo_mode = self.api_key == "demo_mode"
    
    async def list_avatars(self) -> List[Avatar]:
        if self.demo_mode:
            return [
                Avatar(id="avatar_demo_1", name="Alex (Professional)", preview_url="https://images.unsplash.com/photo-1706824250412-42b8ba877abb?w=200", gender="male", style="professional"),
                Avatar(id="avatar_demo_2", name="Sarah (Casual)", preview_url="https://images.unsplash.com/photo-1717068342175-c3a303a09f91?w=200", gender="female", style="casual"),
                Avatar(id="avatar_demo_3", name="Marcus (Energetic)", preview_url="https://images.unsplash.com/photo-1706824261828-6127b3beb64d?w=200", gender="male", style="energetic"),
            ]
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/v2/avatars",
                    headers={"X-API-KEY": self.api_key}
                )
                response.raise_for_status()
                data = response.json().get("data", [])
                return [Avatar(
                    id=a.get("avatar_id"),
                    name=a.get("name", "Unknown"),
                    preview_url=a.get("preview_url"),
                    gender=a.get("gender", "unknown"),
                    style=a.get("style", "default")
                ) for a in data]
        except Exception as e:
            logger.error(f"Error listing avatars: {e}")
            return []
    
    async def create_video(self, avatar_id: str, script: str, voice_id: str, background: Dict = None) -> str:
        if self.demo_mode:
            # Return a demo video ID
            return f"demo_video_{uuid.uuid4().hex[:8]}"
        
        try:
            payload = {
                "avatar_id": avatar_id,
                "input_text": script,
                "voice_id": voice_id,
                "test": False
            }
            if background:
                payload["background"] = background
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/v2/video/generate",
                    headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
                    json=payload
                )
                response.raise_for_status()
                return response.json().get("data", {}).get("video_id")
        except Exception as e:
            logger.error(f"Error creating video: {e}")
            raise HTTPException(status_code=500, detail=f"Video creation failed: {str(e)}")
    
    async def get_video_status(self, video_id: str) -> Dict:
        if self.demo_mode:
            return {
                "status": "completed",
                "video_url": "https://storage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4"
            }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/v1/video_status.get",
                    headers={"X-API-KEY": self.api_key},
                    params={"video_id": video_id}
                )
                response.raise_for_status()
                return response.json().get("data", {})
        except Exception as e:
            logger.error(f"Error getting video status: {e}")
            return {"status": "failed", "error": str(e)}

heygen_service = HeyGenService()

# ============== ELEVENLABS SERVICE (Demo Mode Available) ==============
class ElevenLabsService:
    def __init__(self):
        self.api_key = ELEVENLABS_API_KEY
        self.demo_mode = self.api_key == "demo_mode"
    
    async def list_voices(self) -> List[Voice]:
        if self.demo_mode:
            return [
                Voice(id="voice_demo_1", name="Rachel", language="en", gender="female", preview_url=None, provider="elevenlabs"),
                Voice(id="voice_demo_2", name="Adam", language="en", gender="male", preview_url=None, provider="elevenlabs"),
                Voice(id="voice_demo_3", name="Antoni", language="en", gender="male", preview_url=None, provider="elevenlabs"),
                Voice(id="voice_demo_4", name="Bella", language="en", gender="female", preview_url=None, provider="elevenlabs"),
                Voice(id="voice_demo_5", name="Josh", language="en", gender="male", preview_url=None, provider="elevenlabs"),
            ]
        
        try:
            from elevenlabs import ElevenLabs
            client = ElevenLabs(api_key=self.api_key)
            voices_response = client.voices.get_all()
            return [Voice(
                id=v.voice_id,
                name=v.name,
                language=v.labels.get("language", "en") if v.labels else "en",
                gender=v.labels.get("gender", "unknown") if v.labels else "unknown",
                preview_url=v.preview_url,
                provider="elevenlabs"
            ) for v in voices_response.voices]
        except Exception as e:
            logger.error(f"Error listing voices: {e}")
            return []
    
    async def generate_tts(self, text: str, voice_id: str) -> bytes:
        if self.demo_mode:
            return b""  # Return empty bytes in demo mode
        
        try:
            from elevenlabs import ElevenLabs, VoiceSettings
            client = ElevenLabs(api_key=self.api_key)
            
            audio_generator = client.text_to_speech.convert(
                text=text,
                voice_id=voice_id,
                model_id="eleven_multilingual_v2",
                voice_settings=VoiceSettings(stability=0.5, similarity_boost=0.75)
            )
            
            audio_data = b""
            for chunk in audio_generator:
                audio_data += chunk
            
            return audio_data
        except Exception as e:
            logger.error(f"Error generating TTS: {e}")
            raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")

elevenlabs_service = ElevenLabsService()

# ============== API ROUTES ==============

# Health check
@api_router.get("/")
async def root():
    return {"message": "AI YouTube Content Studio API", "version": "1.0.0"}

@api_router.get("/health")
async def health():
    return {
        "status": "healthy",
        "demo_mode": {
            "heygen": heygen_service.demo_mode,
            "elevenlabs": elevenlabs_service.demo_mode
        }
    }

# ===== PROJECTS =====
@api_router.post("/projects", response_model=Project)
async def create_project(project_data: ProjectCreate):
    project = Project(**project_data.model_dump())
    doc = project.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.projects.insert_one(doc)
    return project

@api_router.get("/projects", response_model=List[Project])
async def list_projects():
    projects = await db.projects.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    for p in projects:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
        if isinstance(p.get('updated_at'), str):
            p['updated_at'] = datetime.fromisoformat(p['updated_at'])
    return projects

@api_router.get("/projects/{project_id}", response_model=Project)
async def get_project(project_id: str):
    project = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if isinstance(project.get('created_at'), str):
        project['created_at'] = datetime.fromisoformat(project['created_at'])
    if isinstance(project.get('updated_at'), str):
        project['updated_at'] = datetime.fromisoformat(project['updated_at'])
    return project

@api_router.delete("/projects/{project_id}")
async def delete_project(project_id: str):
    result = await db.projects.delete_one({"id": project_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    # Also delete related data
    await db.scripts.delete_many({"project_id": project_id})
    await db.editing_blueprints.delete_many({"project_id": project_id})
    await db.avatar_videos.delete_many({"project_id": project_id})
    return {"status": "deleted"}

# ===== SCRIPTS =====
class GenerateScriptRequest(BaseModel):
    project_id: str

@api_router.post("/scripts/generate", response_model=Script)
async def generate_script(request: GenerateScriptRequest):
    project = await db.projects.find_one({"id": request.project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    if isinstance(project.get('created_at'), str):
        project['created_at'] = datetime.fromisoformat(project['created_at'])
    if isinstance(project.get('updated_at'), str):
        project['updated_at'] = datetime.fromisoformat(project['updated_at'])
    
    project_obj = Project(**project)
    
    # Generate script using AI
    script_data = await ai_service.generate_script(project_obj)
    
    # Create script object
    components = []
    for comp in script_data.get("script_components", []):
        components.append(ScriptComponent(**comp))
    
    script = Script(
        project_id=request.project_id,
        title=project_obj.title,
        components=components,
        hooks=script_data.get("hooks", []),
        thumbnail_ideas=script_data.get("thumbnail_ideas", []),
        video_title_suggestions=script_data.get("video_title_suggestions", []),
        video_description=script_data.get("video_description"),
        hashtags=script_data.get("hashtags", []),
        estimated_runtime=script_data.get("estimated_runtime")
    )
    
    # Save to database
    doc = script.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.scripts.insert_one(doc)
    
    # Update project
    await db.projects.update_one(
        {"id": request.project_id},
        {"$set": {"script_id": script.id, "status": ProjectStatus.SCRIPT_READY.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return script

class GenerateHooksRequest(BaseModel):
    topic: str
    tone: str = "energetic"
    category: str = "education"
    count: int = 10

@api_router.post("/scripts/hooks")
async def generate_hooks(request: GenerateHooksRequest):
    hooks = await ai_service.generate_hooks_only(request.topic, request.tone, request.category, request.count)
    return {"hooks": hooks}

@api_router.get("/scripts/{script_id}", response_model=Script)
async def get_script(script_id: str):
    script = await db.scripts.find_one({"id": script_id}, {"_id": 0})
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    if isinstance(script.get('created_at'), str):
        script['created_at'] = datetime.fromisoformat(script['created_at'])
    return script

@api_router.get("/scripts/project/{project_id}", response_model=Script)
async def get_script_by_project(project_id: str):
    script = await db.scripts.find_one({"project_id": project_id}, {"_id": 0})
    if not script:
        raise HTTPException(status_code=404, detail="Script not found for this project")
    if isinstance(script.get('created_at'), str):
        script['created_at'] = datetime.fromisoformat(script['created_at'])
    return script

# ===== DELIVERY GUIDANCE =====
class DeliveryRequest(BaseModel):
    script_id: str

@api_router.post("/delivery/generate")
async def generate_delivery(request: DeliveryRequest):
    script = await db.scripts.find_one({"id": request.script_id}, {"_id": 0})
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    
    # Combine script text
    script_text = "\n".join([c.get("content", "") for c in script.get("components", [])])
    
    # Get project tone
    project = await db.projects.find_one({"id": script.get("project_id")}, {"_id": 0})
    tone = project.get("tone_style", "professional") if project else "professional"
    
    guidance = await ai_service.generate_delivery_guidance(script_text, tone)
    return {"delivery_guidance": guidance}

# ===== EDITING BLUEPRINT =====
class EditingBlueprintRequest(BaseModel):
    script_id: str
    style_preset: str = "mr_beast"

@api_router.post("/editing-blueprint/generate", response_model=EditingBlueprint)
async def generate_editing_blueprint(request: EditingBlueprintRequest):
    script = await db.scripts.find_one({"id": request.script_id}, {"_id": 0})
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    
    if isinstance(script.get('created_at'), str):
        script['created_at'] = datetime.fromisoformat(script['created_at'])
    
    script_obj = Script(**script)
    
    # Generate editing blueprint
    blueprint_data = await ai_service.generate_editing_blueprint(script_obj, request.style_preset)
    
    visual_instructions = [EditingInstruction(**i) for i in blueprint_data.get("visual_instructions", [])]
    audio_instructions = [EditingInstruction(**i) for i in blueprint_data.get("audio_instructions", [])]
    engagement_elements = [EditingInstruction(**i) for i in blueprint_data.get("engagement_elements", [])]
    
    blueprint = EditingBlueprint(
        project_id=script_obj.project_id,
        script_id=request.script_id,
        style_preset=request.style_preset,
        visual_instructions=visual_instructions,
        audio_instructions=audio_instructions,
        engagement_elements=engagement_elements,
        color_grading=blueprint_data.get("color_grading"),
        pacing_notes=blueprint_data.get("pacing_notes")
    )
    
    # Save to database
    doc = blueprint.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.editing_blueprints.insert_one(doc)
    
    # Update project
    await db.projects.update_one(
        {"id": script_obj.project_id},
        {"$set": {"editing_blueprint_id": blueprint.id, "status": ProjectStatus.EDITING_READY.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return blueprint

@api_router.get("/editing-blueprint/{blueprint_id}", response_model=EditingBlueprint)
async def get_editing_blueprint(blueprint_id: str):
    blueprint = await db.editing_blueprints.find_one({"id": blueprint_id}, {"_id": 0})
    if not blueprint:
        raise HTTPException(status_code=404, detail="Editing blueprint not found")
    if isinstance(blueprint.get('created_at'), str):
        blueprint['created_at'] = datetime.fromisoformat(blueprint['created_at'])
    return blueprint

@api_router.get("/editing-blueprint/project/{project_id}", response_model=EditingBlueprint)
async def get_editing_blueprint_by_project(project_id: str):
    blueprint = await db.editing_blueprints.find_one({"project_id": project_id}, {"_id": 0})
    if not blueprint:
        raise HTTPException(status_code=404, detail="Editing blueprint not found for this project")
    if isinstance(blueprint.get('created_at'), str):
        blueprint['created_at'] = datetime.fromisoformat(blueprint['created_at'])
    return blueprint

# ===== AVATARS & VOICES =====
@api_router.get("/avatars", response_model=List[Avatar])
async def list_avatars():
    return await heygen_service.list_avatars()

@api_router.get("/voices", response_model=List[Voice])
async def list_voices():
    return await elevenlabs_service.list_voices()

# ===== AVATAR VIDEO GENERATION =====
class CreateVideoRequest(BaseModel):
    project_id: str
    script_id: str
    avatar_id: str
    voice_id: str
    background_type: str = "color"
    background_value: str = "#1a1a1a"
    aspect_ratio: str = "16:9"

@api_router.post("/videos/generate", response_model=AvatarVideo)
async def generate_avatar_video(request: CreateVideoRequest, background_tasks: BackgroundTasks):
    # Verify project and script exist
    project = await db.projects.find_one({"id": request.project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    script = await db.scripts.find_one({"id": request.script_id}, {"_id": 0})
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    
    # Create video record
    video = AvatarVideo(
        project_id=request.project_id,
        script_id=request.script_id,
        avatar_id=request.avatar_id,
        voice_id=request.voice_id,
        background_type=request.background_type,
        background_value=request.background_value,
        aspect_ratio=request.aspect_ratio
    )
    
    doc = video.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    if doc.get('completed_at'):
        doc['completed_at'] = doc['completed_at'].isoformat()
    await db.avatar_videos.insert_one(doc)
    
    # Update project status
    await db.projects.update_one(
        {"id": request.project_id},
        {"$set": {"avatar_video_id": video.id, "status": ProjectStatus.VIDEO_PROCESSING.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Start background video generation
    background_tasks.add_task(process_video_generation, video.id, script)
    
    return video

async def process_video_generation(video_id: str, script: Dict):
    """Background task to process video generation"""
    try:
        # Get video record
        video = await db.avatar_videos.find_one({"id": video_id}, {"_id": 0})
        if not video:
            return
        
        # Combine script text
        script_text = "\n".join([c.get("content", "") for c in script.get("components", [])])
        
        # Create video with HeyGen
        background = {"type": video.get("background_type"), "value": video.get("background_value")}
        heygen_video_id = await heygen_service.create_video(
            video.get("avatar_id"),
            script_text[:5000],  # HeyGen has text limits
            video.get("voice_id"),
            background
        )
        
        # Update with HeyGen video ID
        await db.avatar_videos.update_one(
            {"id": video_id},
            {"$set": {"heygen_video_id": heygen_video_id, "status": VideoGenerationStatus.PROCESSING.value}}
        )
        
        # Poll for completion (in demo mode, this returns immediately)
        for _ in range(60):  # Poll for up to 5 minutes
            await asyncio.sleep(5)
            status = await heygen_service.get_video_status(heygen_video_id)
            
            if status.get("status") == "completed":
                await db.avatar_videos.update_one(
                    {"id": video_id},
                    {"$set": {
                        "status": VideoGenerationStatus.COMPLETED.value,
                        "video_url": status.get("video_url"),
                        "completed_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                
                # Update project status
                video = await db.avatar_videos.find_one({"id": video_id}, {"_id": 0})
                await db.projects.update_one(
                    {"id": video.get("project_id")},
                    {"$set": {"status": ProjectStatus.COMPLETED.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
                )
                return
            
            elif status.get("status") == "failed":
                await db.avatar_videos.update_one(
                    {"id": video_id},
                    {"$set": {
                        "status": VideoGenerationStatus.FAILED.value,
                        "error_message": status.get("error", "Video generation failed")
                    }}
                )
                return
        
        # Timeout
        await db.avatar_videos.update_one(
            {"id": video_id},
            {"$set": {"status": VideoGenerationStatus.FAILED.value, "error_message": "Video generation timed out"}}
        )
        
    except Exception as e:
        logger.error(f"Error processing video: {e}")
        await db.avatar_videos.update_one(
            {"id": video_id},
            {"$set": {"status": VideoGenerationStatus.FAILED.value, "error_message": str(e)}}
        )

@api_router.get("/videos/{video_id}", response_model=AvatarVideo)
async def get_video(video_id: str):
    video = await db.avatar_videos.find_one({"id": video_id}, {"_id": 0})
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    if isinstance(video.get('created_at'), str):
        video['created_at'] = datetime.fromisoformat(video['created_at'])
    if video.get('completed_at') and isinstance(video['completed_at'], str):
        video['completed_at'] = datetime.fromisoformat(video['completed_at'])
    return video

@api_router.get("/videos/project/{project_id}", response_model=AvatarVideo)
async def get_video_by_project(project_id: str):
    video = await db.avatar_videos.find_one({"project_id": project_id}, {"_id": 0})
    if not video:
        raise HTTPException(status_code=404, detail="Video not found for this project")
    if isinstance(video.get('created_at'), str):
        video['created_at'] = datetime.fromisoformat(video['created_at'])
    if video.get('completed_at') and isinstance(video['completed_at'], str):
        video['completed_at'] = datetime.fromisoformat(video['completed_at'])
    return video

# ===== TRANSLATION =====
class TranslateRequest(BaseModel):
    text: str
    target_language: str

@api_router.post("/translate")
async def translate_text(request: TranslateRequest):
    translated = await ai_service.translate_text(request.text, request.target_language)
    return {"original": request.text, "translated": translated, "target_language": request.target_language}

# ===== TEMPLATES =====
@api_router.get("/templates")
async def get_templates():
    return {
        "video_formats": [
            {"id": "shorts", "name": "YouTube Shorts", "duration": "15-60 seconds", "aspect_ratio": "9:16"},
            {"id": "standard", "name": "Standard Video", "duration": "5-15 minutes", "aspect_ratio": "16:9"},
            {"id": "long_form", "name": "Long-Form Content", "duration": "15-60 minutes", "aspect_ratio": "16:9"},
            {"id": "live_stream", "name": "Live Stream Script", "duration": "Flexible", "aspect_ratio": "16:9"},
        ],
        "content_categories": [
            {"id": "education", "name": "Education", "icon": "graduation-cap"},
            {"id": "entertainment", "name": "Entertainment", "icon": "sparkles"},
            {"id": "review", "name": "Review", "icon": "star"},
            {"id": "tutorial", "name": "Tutorial", "icon": "book-open"},
            {"id": "vlog", "name": "Vlog", "icon": "video"},
            {"id": "commentary", "name": "Commentary", "icon": "message-circle"},
            {"id": "news", "name": "News/Analysis", "icon": "newspaper"},
            {"id": "product_demo", "name": "Product Demo", "icon": "package"},
            {"id": "storytelling", "name": "Storytelling", "icon": "book"},
            {"id": "comedy", "name": "Comedy", "icon": "smile"},
            {"id": "motivation", "name": "Motivation", "icon": "flame"},
        ],
        "tone_styles": [
            {"id": "professional", "name": "Professional"},
            {"id": "casual", "name": "Casual"},
            {"id": "energetic", "name": "Energetic"},
            {"id": "calm", "name": "Calm"},
            {"id": "humorous", "name": "Humorous"},
            {"id": "serious", "name": "Serious"},
            {"id": "inspirational", "name": "Inspirational"},
        ],
        "editing_styles": [
            {"id": "mr_beast", "name": "Mr Beast Style", "description": "Fast cuts, high energy, big text"},
            {"id": "video_essay", "name": "Video Essay", "description": "Smooth b-roll, contemplative pacing"},
            {"id": "tutorial", "name": "Tutorial", "description": "Clear steps, screen recordings"},
            {"id": "vlog", "name": "Vlog", "description": "Casual cuts, authentic feel"},
            {"id": "documentary", "name": "Documentary", "description": "Cinematic b-roll, narrative pacing"},
        ],
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "es", "name": "Spanish"},
            {"code": "hi", "name": "Hindi"},
            {"code": "fr", "name": "French"},
            {"code": "de", "name": "German"},
            {"code": "ja", "name": "Japanese"},
            {"code": "ko", "name": "Korean"},
            {"code": "ar", "name": "Arabic"},
            {"code": "pt", "name": "Portuguese"},
            {"code": "zh", "name": "Chinese"},
        ]
    }

# Include router and add middleware
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
