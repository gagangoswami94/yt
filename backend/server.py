from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from enum import Enum
import httpx
import json
import asyncio
import traceback

# Setup Environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create the main app
app = FastAPI(title="AI YouTube Content Studio API")

# ================= CORS FIX =================
origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ============================================

# MongoDB connection
try:
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.environ.get('DB_NAME', 'ai_youtube_studio')]
except Exception as e:
    print(f"Database Error: {e}")

# API Keys
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
HEYGEN_API_KEY = os.environ.get('HEYGEN_API_KEY')
ELEVENLABS_API_KEY = os.environ.get('ELEVENLABS_API_KEY')

# Create routers
api_router = APIRouter(prefix="/api")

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
    BLUEPRINT_READY = "blueprint_ready"
    VIDEO_PROCESSING = "video_processing"
    PROCESSING = "processing"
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
    type: str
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
    instruction_type: str
    description: str
    asset_suggestion: Optional[str] = None
    duration: Optional[str] = None

class EditingBlueprint(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    script_id: str
    style_preset: str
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
        self.api_key = os.environ.get("OPENAI_API_KEY")
        self.max_retries = 2
    
    async def _call_llm(self, prompt: str, session_id: str, system_message: str) -> str:
        from openai import AsyncOpenAI
        try:
            if not self.api_key:
                return "Error: OPENAI_API_KEY is missing in .env file."
            
            client = AsyncOpenAI(api_key=self.api_key)
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            logging.error(f"OpenAI API Error: {str(e)}")
            return f"Error: {str(e)}"
    
    def _parse_json_response(self, response: str) -> Dict:
        try:
            json_str = response
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            return json.loads(json_str.strip())
        except Exception as e:
            logging.error(f"JSON Parsing Error: {e}")
            return {}
    
    async def generate_script(self, project: Any) -> Dict[str, Any]:
        p_topic = getattr(project, 'topic', 'General')
        p_title = getattr(project, 'title', 'Untitled')
        p_format = getattr(project, 'video_format', 'standard')
        p_format_val = p_format.value if hasattr(p_format, 'value') else str(p_format)
        p_cat = getattr(project, 'content_category', 'Education')
        p_cat_val = p_cat.value if hasattr(p_cat, 'value') else str(p_cat)
        p_tone = getattr(project, 'tone_style', 'Professional')
        p_tone_val = p_tone.value if hasattr(p_tone, 'value') else str(p_tone)
        p_audience = getattr(project, 'target_audience', 'Everyone')
        # 👇 NEW: Catch Language from Project 👇
        p_language = getattr(project, 'language', 'English')

        json_template = '''
{
  "hooks": ["3 attention-grabbing opening lines"],
  "script_components": [
    {"type": "hook", "content": "Opening hook text", "timestamp_start": "0:00", "timestamp_end": "0:05", "delivery_notes": "Say energetically", "emotion": "excited", "pacing": "fast"},
    {"type": "introduction", "content": "Intro text", "timestamp_start": "0:05", "timestamp_end": "0:30"},
    {"type": "segment_1", "content": "Main content", "timestamp_start": "0:30", "timestamp_end": "2:00"},
    {"type": "cta", "content": "Call to action", "timestamp_start": "2:00", "timestamp_end": "2:15"},
    {"type": "conclusion", "content": "Closing", "timestamp_start": "2:15", "timestamp_end": "2:30"}
  ],
  "thumbnail_ideas": ["2-3 thumbnail text ideas"],
  "video_title_suggestions": ["3 SEO titles"],
  "video_description": "Brief YouTube description",
  "hashtags": ["relevant", "hashtags"],
  "estimated_runtime": "2:30"
}
'''
        # 👇 UPDATED PROMPT: Force Language 👇
        prompt = f"""Generate a YouTube video script as JSON.
Topic: {p_topic}
Title: {p_title}
Format: {p_format_val}
Category: {p_cat_val}
Tone: {p_tone_val}
Audience: {p_audience}
Language: {p_language}

IMPORTANT: Write all script content (hooks, intro, body, conclusion) in {p_language} language.
JSON structure required: {json_template}
Return ONLY valid JSON."""

        try:
            response = await self._call_llm(prompt, f"script-{uuid.uuid4()}", "You are a YouTube scriptwriter. Return JSON only.")
            return self._parse_json_response(response)
        except Exception as e:
            logging.error(f"Error generating script: {e}")
            raise HTTPException(status_code=500, detail=f"Script generation failed: {str(e)}")
    
    async def generate_hooks_only(self, topic: str, tone: str, category: str, count: int = 10) -> List[str]:
        prompt = f"Generate {min(count, 5)} YouTube video hooks for {topic} (Tone: {tone}). Return JSON array only."
        try:
            response = await self._call_llm(prompt, f"hooks-{uuid.uuid4()}", "Generate video hooks as JSON array.")
            parsed = self._parse_json_response(response)
            return parsed if isinstance(parsed, list) else []
        except Exception as e:
            logging.error(f"Error generating hooks: {e}")
            return []
    
    async def generate_delivery_guidance(self, script_text: str, tone: str) -> List[Dict]:
        limited_text = script_text[:1500]
        json_example = '[{"line_number": 1, "text": "Line", "tone_instruction": "Instruction"}]'
        prompt = f"Analyze script delivery (Tone: {tone}). Script: {limited_text}. Return JSON array like: {json_example}"
        try:
            response = await self._call_llm(prompt, f"delivery-{uuid.uuid4()}", "Provide delivery guidance as JSON array.")
            parsed = self._parse_json_response(response)
            return parsed if isinstance(parsed, list) else []
        except Exception as e:
            logging.error(f"Error generating guidance: {e}")
            return []

    async def generate_editing_blueprint(self, script: Any, style_preset: str) -> Dict[str, Any]:
        components = getattr(script, 'components', [])
        script_summary = "\n".join([f"[{getattr(c, 'type', 'text')}] {getattr(c, 'content', '')[:100]}" for c in components[:5]])
        
        json_template = '''
        {
            "visual_instructions": [
                {"timestamp": "0:00", "instruction_type": "cut", "description": "Start with host in center frame saying the opening hook."},
                {"timestamp": "0:05", "instruction_type": "broll", "description": "Cut to B-Roll footage illustrating the topic."}
            ],
            "audio_instructions": [
                {"timestamp": "0:00", "instruction_type": "music", "description": "Start with upbeat, energetic background music."}
            ],
            "engagement_elements": [
                {"timestamp": "0:10", "instruction_type": "text", "description": "Overlay text: 'Subscribe Now'"}
            ],
            "pacing_notes": "Fast-paced and energetic."
        }
        '''
        prompt = f"""Create a detailed editing blueprint for this video script.
Script Summary: {script_summary}
Style: {style_preset}
Instructions:
1. Provide DETAILED descriptions for visual_instructions. Explain exactly what should be on screen.
2. Return strictly JSON matching this structure: {json_template}
3. Ensure lists are valid arrays of objects."""

        try:
            response = await self._call_llm(prompt, f"blueprint-{uuid.uuid4()}", "You are a video editor. Return JSON only.")
            return self._parse_json_response(response)
        except Exception as e:
            logging.error(f"Error generating blueprint: {e}")
            return {}

    async def translate_text(self, text: str, target_language: str) -> str:
        prompt = f"Translate the following text to {target_language}. Maintain the tone:\n\n{text[:2000]}"
        try:
            return await self._call_llm(prompt, f"trans-{uuid.uuid4()}", "You are a professional translator.")
        except Exception as e:
            logging.error(f"Translation error: {e}")
            return text

ai_service = AIService()

# ============== HEYGEN SERVICE (UPDATED FOR MULTI-VOICE & AVATARS) ==============
class HeyGenService:
    def __init__(self):
        self.api_key = HEYGEN_API_KEY or ""
        self.base_url = "https://api.heygen.com"
        self.demo_mode = self.api_key == "demo_mode"
        
        # Hardcoded fallback list (Your Safety Net)
        self.fallback_avatars = [
            Avatar(id="Abigail_expressive_2024112501", name="Abigail (Upper Body)", preview_url="https://files2.heygen.ai/avatar/v3/1ad51ab9fee24ae88af067206e14a1d8_44250/preview_target.webp", gender="female", style="expressive"),
            Avatar(id="Aditya_public_4", name="Aditya in Brown Blazer", preview_url="https://files2.heygen.ai/avatar/v3/17ad4b824e5a47e8b4f61e6a9cd346e7_62180/preview_target.webp", gender="male", style="professional"),
            Avatar(id="Adrian_public_3_20240312", name="Adrian in Blue Shirt", preview_url="https://files2.heygen.ai/avatar/v3/696e5afe51ee4794aa232753fa703fea_14947/preview_talk_2.webp", gender="male", style="professional"),
            Avatar(id="Adriana_Business_Front_public", name="Adriana Business", preview_url="https://files2.heygen.ai/avatar/v3/2b68bcf81edc44fabdc9070e62ca1f82_42780/preview_talk_2.webp", gender="female", style="business"),
            Avatar(id="Aiko_public", name="Aiko (Japanese)", preview_url="https://files2.heygen.ai/avatar/v3/1cc18796d5e44342b3247c1aa847bc8f_52250/preview_target.webp", gender="female", style="casual"),
            Avatar(id="Albert_public_1", name="Albert in Blue Suit", preview_url="https://files2.heygen.ai/avatar/v3/57a701a3f0af49e6bda8cf47f1f7c7df_62550/preview_target.webp", gender="male", style="suit"),
            Avatar(id="Ambika_public_20240320", name="Ambika (Indian)", preview_url="https://files2.heygen.ai/avatar/v3/3200772275664da69325992982d62327_39230/preview_target.webp", gender="female", style="traditional"),
            Avatar(id="Anna_public_3_20240108", name="Anna in White", preview_url="https://files2.heygen.ai/avatar/v3/37f4d9b233024b8c9b233024b8c/full/preview_target.webp", gender="female", style="professional"),
        ]
    
    async def list_avatars(self) -> List[Avatar]:
        # 1. Fetch from Real API
        try:
            async with httpx.AsyncClient(verify=False, trust_env=False, timeout=15.0) as client:
                res = await client.get(f"{self.base_url}/v2/avatars", headers={"X-API-KEY": self.api_key})
                if res.status_code == 200:
                    data = res.json().get("data", {})
                    # Handle different response structures safely
                    items = []
                    if isinstance(data, list):
                        items = data
                    elif isinstance(data, dict):
                        items = data.get("avatars", [])
                    
                    if items:
                        live_avatars = []
                        for a in items:
                            aid = a.get("avatar_id") or a.get("id")
                            if aid:
                                live_avatars.append(Avatar(
                                    id=aid,
                                    name=a.get("name", "Avatar"),
                                    preview_url=a.get("preview_image_url") or a.get("preview_url") or "",
                                    gender=a.get("gender", "unknown"),
                                    style="normal"
                                ))
                        # Merge with fallback to ensure safety, prioritising live ones
                        return live_avatars + self.fallback_avatars
        except Exception as e:
            print(f"⚠️ Avatar API Error, using fallback: {e}")
        
        # 2. If API fails, return Safety Net
        return self.fallback_avatars

    async def list_voices(self) -> List[Voice]:
        # Fetch HEYGEN voices directly (Support Hindi, Punjabi, etc.)
        try:
            async with httpx.AsyncClient(verify=False, trust_env=False, timeout=15.0) as client:
                res = await client.get(f"{self.base_url}/v2/voices", headers={"X-API-KEY": self.api_key})
                if res.status_code == 200:
                    voices = res.json().get("data", {}).get("voices", [])
                    return [
                        Voice(
                            id=v.get("voice_id"),
                            name=f"{v.get('name')} ({v.get('language')})", # Show language in name
                            language=v.get("language"),
                            gender=v.get("gender"),
                            preview_url=v.get("preview_audio"),
                            provider="heygen"
                        ) for v in voices
                    ]
        except Exception as e:
            print(f"⚠️ Voice API Error: {e}")
        
        return [Voice(id="1bd001e7e50f421d891986aad5158bc8", name="Fallback Voice", language="English", gender="Male")]

    async def create_video(self, avatar_id: str, script: str, voice_id: str, background: Dict = None) -> str:
        if self.demo_mode:
             return f"demo_video_{uuid.uuid4().hex[:8]}"
        
        try:
            print(f"🚀 Launching Generation | Avatar: {avatar_id} | Voice: {voice_id}")
            
            # --- UPDATED VOICE LOGIC: Use the ID selected by user ---
            # If voice_id is empty/null, use a safe default. Otherwise, TRUST THE USER.
            final_voice_id = voice_id if voice_id else "1bd001e7e50f421d891986aad5158bc8"

            payload = {
                "video_inputs": [
                    {
                        "character": {
                            "type": "avatar",
                            "avatar_id": avatar_id,
                            "avatar_style": "normal"
                        },
                        "voice": {
                            "type": "text", 
                            "input_text": script,
                            "voice_id": final_voice_id # ✅ Uses Selected Voice
                        }
                    }
                ],
                "dimension": { "width": 1280, "height": 720 }
            }

            async with httpx.AsyncClient(verify=False, trust_env=False, timeout=60.0) as client:
                response = await client.post(
                    f"{self.base_url}/v2/video/generate",
                    headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
                    json=payload
                )
                
                if response.status_code != 200:
                    print(f"❌ HeyGen API Error: {response.status_code} - {response.text}")
                    return f"demo_video_{uuid.uuid4().hex[:8]}"
                
                video_data = response.json().get("data", {})
                video_id = video_data.get("video_id")
                
                print(f"✅ SUCCESS! Real Video ID: {video_id}")
                return video_id

        except Exception as e:
            print(f"❌ Fatal Error: {str(e)}")
            return f"demo_video_{uuid.uuid4().hex[:8]}"
    
    async def get_video_status(self, video_id: str) -> Dict:
        if "demo" in video_id or self.demo_mode:
            return {
                "status": "completed",
                "video_url": "https://storage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4"
            }
        
        try:
            async with httpx.AsyncClient(verify=False, trust_env=False, timeout=30.0) as client:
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

# ============== ELEVENLABS SERVICE ==============
class ElevenLabsService:
    def __init__(self):
        self.api_key = ELEVENLABS_API_KEY
        self.demo_mode = self.api_key == "demo_mode"
    
    async def list_voices(self) -> List[Voice]:
        if self.demo_mode:
            return [
                Voice(id="voice_demo_1", name="Rachel", language="en", gender="female", preview_url=None, provider="elevenlabs"),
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
            return b""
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
@api_router.get("/")
async def root():
    return {"message": "AI YouTube Content Studio API", "version": "1.0.0"}

@api_router.get("/health")
async def health():
    return {"status": "healthy"}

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
    script_data = await ai_service.generate_script(project_obj)
    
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
    
    doc = script.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.scripts.insert_one(doc)
    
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
    
    script_text = "\n".join([c.get("content", "") for c in script.get("components", [])])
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
    blueprint_data = await ai_service.generate_editing_blueprint(script_obj, request.style_preset)
    
    # SAFETY CHECK
    visual_instructions = []
    if blueprint_data.get("visual_instructions") and isinstance(blueprint_data.get("visual_instructions"), list):
        for i in blueprint_data.get("visual_instructions"):
            if isinstance(i, dict):
                visual_instructions.append(EditingInstruction(**i))
                
    audio_instructions = []
    if blueprint_data.get("audio_instructions") and isinstance(blueprint_data.get("audio_instructions"), list):
        for i in blueprint_data.get("audio_instructions"):
            if isinstance(i, dict):
                audio_instructions.append(EditingInstruction(**i))

    engagement_elements = []
    if blueprint_data.get("engagement_elements") and isinstance(blueprint_data.get("engagement_elements"), list):
        for i in blueprint_data.get("engagement_elements"):
            if isinstance(i, dict):
                engagement_elements.append(EditingInstruction(**i))
    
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
    
    doc = blueprint.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.editing_blueprints.insert_one(doc)
    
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

# 👇 CHANGED: NOW IT AUTO-GENERATES IF MISSING! 👇
@api_router.get("/editing-blueprint/project/{project_id}", response_model=Optional[EditingBlueprint])
async def get_editing_blueprint_by_project(project_id: str):
    # 1. Try to fetch existing
    blueprint = await db.editing_blueprints.find_one({"project_id": project_id}, {"_id": 0})
    
    if blueprint:
        if isinstance(blueprint.get('created_at'), str):
            blueprint['created_at'] = datetime.fromisoformat(blueprint['created_at'])
        return blueprint

    # 2. Not found? AUTO-GENERATE!
    print(f"⚠️ Blueprint missing for {project_id}. Auto-generating now...")
    
    script = await db.scripts.find_one({"project_id": project_id}, {"_id": 0})
    if not script:
        # No script = No blueprint possible. Return None.
        return None

    # Logic from generate_editing_blueprint
    try:
        if isinstance(script.get('created_at'), str):
            script['created_at'] = datetime.fromisoformat(script['created_at'])
        
        script_obj = Script(**script)
        # Use default style 'mr_beast' for auto-gen
        blueprint_data = await ai_service.generate_editing_blueprint(script_obj, "mr_beast") 
        
        visual_instructions = [EditingInstruction(**i) for i in blueprint_data.get("visual_instructions", []) if isinstance(i, dict)]
        audio_instructions = [EditingInstruction(**i) for i in blueprint_data.get("audio_instructions", []) if isinstance(i, dict)]
        engagement_elements = [EditingInstruction(**i) for i in blueprint_data.get("engagement_elements", []) if isinstance(i, dict)]

        new_blueprint = EditingBlueprint(
            project_id=script_obj.project_id,
            script_id=script_obj.id,
            style_preset="mr_beast",
            visual_instructions=visual_instructions,
            audio_instructions=audio_instructions,
            engagement_elements=engagement_elements,
            color_grading=blueprint_data.get("color_grading"),
            pacing_notes=blueprint_data.get("pacing_notes")
        )

        doc = new_blueprint.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.editing_blueprints.insert_one(doc)
        
        await db.projects.update_one(
            {"id": script_obj.project_id},
            {"$set": {"editing_blueprint_id": new_blueprint.id, "status": ProjectStatus.EDITING_READY.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        print("✅ Auto-generation successful!")
        return new_blueprint

    except Exception as e:
        print(f"❌ Auto-generation failed: {e}")
        return None

# ===== AVATARS & VOICES =====
@api_router.get("/avatars", response_model=List[Avatar])
async def list_avatars():
    return await heygen_service.list_avatars()

@api_router.get("/voices", response_model=List[Voice])
async def list_voices():
    return await heygen_service.list_voices()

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
    project = await db.projects.find_one({"id": request.project_id}, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    script = await db.scripts.find_one({"id": request.script_id}, {"_id": 0})
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    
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
    
    await db.projects.update_one(
        {"id": request.project_id},
        {"$set": {"avatar_video_id": video.id, "status": ProjectStatus.VIDEO_PROCESSING.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    background_tasks.add_task(process_video_generation, video.id, script)
    return video

async def process_video_generation(video_id: str, script: Dict):
    try:
        video = await db.avatar_videos.find_one({"id": video_id}, {"_id": 0})
        if not video:
            return
        
        script_text = "\n".join([c.get("content", "") for c in script.get("components", [])])
        background = {"type": video.get("background_type"), "value": video.get("background_value")}
        
        # Call HeyGen to create video
        heygen_video_id = await heygen_service.create_video(
            video.get("avatar_id"),
            script_text[:5000],
            video.get("voice_id"),
            background
        )
        
        await db.avatar_videos.update_one(
            {"id": video_id},
            {"$set": {"heygen_video_id": heygen_video_id, "status": VideoGenerationStatus.PROCESSING.value}}
        )
        
        # Poll for status (Increased to 300 checks * 5s = 25 mins)
        for _ in range(300):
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
                
                video_doc = await db.avatar_videos.find_one({"id": video_id}, {"_id": 0})
                await db.projects.update_one(
                    {"id": video_doc.get("project_id")},
                    {"$set": {"status": ProjectStatus.COMPLETED.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
                )
                return
            
            elif status.get("status") == "failed":
                error_msg = status.get("error")
                if isinstance(error_msg, dict):
                    error_msg = json.dumps(error_msg)
                else:
                    error_msg = str(error_msg)

                await db.avatar_videos.update_one(
                    {"id": video_id},
                    {"$set": {
                        "status": VideoGenerationStatus.FAILED.value,
                        "error_message": error_msg
                    }}
                )
                return
        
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

app.include_router(api_router)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()