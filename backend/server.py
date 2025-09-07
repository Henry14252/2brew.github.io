from fastapi import FastAPI, APIRouter, File, UploadFile, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import base64
from PIL import Image
import io
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(
    title="Plant Disease Diagnosis API",
    description="API for diagnosing plant diseases using AI",
    version="1.0.0"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Models
class PlantDiagnosis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    plant_type: str  # فواكه، خضروات، بقوليات
    disease_name: str
    confidence: float
    symptoms: List[str]
    treatment: str
    prevention: List[str]
    image_base64: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class PlantDiagnosisCreate(BaseModel):
    user_id: Optional[str] = None
    plant_type: str
    image_base64: str

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserCreate(BaseModel):
    name: str
    email: str

class PlantInfo(BaseModel):
    plant_type: str
    common_diseases: List[str]
    description: str

# Plant disease knowledge base
PLANT_DISEASES_AR = {
    "فواكه": {
        "التفاح": ["جرب التفاح", "البياض الدقيقي", "تعفن الجذور", "حشرة التفاح"],
        "البرتقال": ["تصمغ الحمضيات", "البياض الدقيقي", "ذبابة الفاكهة", "تبقع الأوراق"],
        "العنب": ["البياض الزغبي", "البياض الدقيقي", "تعفن الجذور", "المن"],
        "الموز": ["مرض بنما", "التبقع الأسود", "تعفن التاج", "النيماتودا"],
    },
    "خضروات": {
        "الطماطم": ["اللفحة المبكرة", "اللفحة المتأخرة", "الذبول البكتيري", "حفار الأوراق"],
        "الخيار": ["البياض الدقيقي", "الذبول البكتيري", "تبقع الأوراق", "المن"],
        "الباذنجان": ["الذبول الفطري", "حفار الساق", "المن", "العنكبوت الأحمر"],
        "الفلفل": ["تبقع الأوراق البكتيري", "الذبول الفطري", "حشرة التبغ", "المن"],
    },
    "بقوليات": {
        "الفول": ["صدأ الفول", "البياض الدقيقي", "الذبول الفطري", "حفار القرون"],
        "العدس": ["ذبول العدس", "تبقع الأوراق", "صدأ العدس", "المن"],
        "الحمص": ["الذبول الفطري", "تبقع الأوراق", "حفار القرون", "العنكبوت الأحمر"],
        "اللوبيا": ["صدأ اللوبيا", "الذبول البكتيري", "حفار القرون", "المن"],
    }
}

async def analyze_plant_image(image_base64: str, plant_type: str) -> dict:
    """تحليل صورة النبات باستخدام الذكاء الاصطناعي"""
    try:
        # Initialize AI chat
        chat = LlmChat(
            api_key=os.environ.get('EMERGENT_LLM_KEY'),
            session_id=f"plant_diagnosis_{uuid.uuid4()}",
            system_message=f"""أنت خبير في تشخيص أمراض النباتات. تخصصك في {plant_type}. 
            احلل الصورة المرفقة وحدد:
            1. نوع النبات المحدد
            2. المرض أو المشكلة إن وجدت
            3. الأعراض الظاهرة
            4. العلاج المقترح
            5. طرق الوقاية
            6. مستوى الثقة في التشخيص (من 0 إلى 1)
            
            يجب أن تكون إجابتك باللغة العربية ومفصلة وعملية."""
        ).with_model("openai", "gpt-4o")
        
        # Create image content
        image_content = ImageContent(image_base64=image_base64)
        
        # Create message with image
        user_message = UserMessage(
            text=f"حلل هذه الصورة للنبات من نوع {plant_type} وحدد أي أمراض أو مشاكل صحية. قدم تشخيصاً مفصلاً مع العلاج والوقاية.",
            file_contents=[image_content]
        )
        
        # Send message and get response
        response = await chat.send_message(user_message)
        
        # Parse the AI response (simplified parsing)
        response_text = str(response)
        
        # Extract information (this is a simplified approach)
        # In a real application, you might want more sophisticated parsing
        disease_name = "مرض غير محدد"
        confidence = 0.7
        symptoms = ["أعراض تحتاج إلى تحليل إضافي"]
        treatment = response_text
        prevention = ["اتبع التوصيات المذكورة في التشخيص"]
        
        # Try to extract specific information from the response
        if "مرض" in response_text or "عدوى" in response_text:
            lines = response_text.split('\n')
            for line in lines:
                if any(keyword in line for keyword in ["المرض", "التشخيص", "المشكلة"]):
                    disease_name = line.strip()
                    break
        
        if "%" in response_text:
            import re
            confidence_match = re.search(r'(\d+)%', response_text)
            if confidence_match:
                confidence = float(confidence_match.group(1)) / 100
        
        return {
            "disease_name": disease_name,
            "confidence": confidence,
            "symptoms": symptoms,
            "treatment": treatment,
            "prevention": prevention,
            "ai_response": response_text
        }
        
    except Exception as e:
        logging.error(f"Error analyzing plant image: {str(e)}")
        return {
            "disease_name": "خطأ في التحليل",
            "confidence": 0.0,
            "symptoms": ["لم يتم التمكن من تحليل الصورة"],
            "treatment": f"حدث خطأ في التحليل: {str(e)}",
            "prevention": ["تأكد من جودة الصورة وحاول مرة أخرى"],
            "ai_response": f"Error: {str(e)}"
        }

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Plant Disease Diagnosis API", "version": "1.0.0"}

@api_router.post("/users", response_model=User)
async def create_user(user_data: UserCreate):
    """إنشاء مستخدم جديد"""
    user = User(**user_data.dict())
    await db.users.insert_one(user.dict())
    return user

@api_router.get("/users/{user_id}", response_model=User)
async def get_user(user_id: str):
    """الحصول على بيانات مستخدم"""
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return User(**user)

@api_router.post("/diagnose", response_model=PlantDiagnosis)
async def diagnose_plant(diagnosis_data: PlantDiagnosisCreate):
    """تشخيص مرض النبات من الصورة"""
    try:
        # Validate base64 image
        try:
            image_data = base64.b64decode(diagnosis_data.image_base64.split(',')[1] if ',' in diagnosis_data.image_base64 else diagnosis_data.image_base64)
            image = Image.open(io.BytesIO(image_data))
            # Validate image format
            if image.format not in ['JPEG', 'PNG', 'JPG']:
                raise HTTPException(status_code=400, detail="يجب أن تكون الصورة من نوع JPEG أو PNG")
        except Exception as e:
            raise HTTPException(status_code=400, detail="صورة غير صالحة")
        
        # Analyze image using AI
        analysis = await analyze_plant_image(diagnosis_data.image_base64, diagnosis_data.plant_type)
        
        # Create diagnosis record
        diagnosis = PlantDiagnosis(
            user_id=diagnosis_data.user_id,
            plant_type=diagnosis_data.plant_type,
            disease_name=analysis["disease_name"],
            confidence=analysis["confidence"],
            symptoms=analysis["symptoms"],
            treatment=analysis["treatment"],
            prevention=analysis["prevention"],
            image_base64=diagnosis_data.image_base64
        )
        
        # Save to database
        await db.diagnoses.insert_one(diagnosis.dict())
        
        return diagnosis
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in plant diagnosis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"خطأ في التشخيص: {str(e)}")

@api_router.get("/diagnoses/{user_id}", response_model=List[PlantDiagnosis])
async def get_user_diagnoses(user_id: str):
    """الحصول على تشخيصات المستخدم"""
    diagnoses = await db.diagnoses.find({"user_id": user_id}).sort("timestamp", -1).to_list(100)
    return [PlantDiagnosis(**diagnosis) for diagnosis in diagnoses]

@api_router.get("/diagnoses", response_model=List[PlantDiagnosis])
async def get_all_diagnoses():
    """الحصول على جميع التشخيصات"""
    diagnoses = await db.diagnoses.find().sort("timestamp", -1).to_list(100)
    return [PlantDiagnosis(**diagnosis) for diagnosis in diagnoses]

@api_router.get("/plant-info")
async def get_plant_info():
    """الحصول على معلومات الأمراض الشائعة للنباتات"""
    return PLANT_DISEASES_AR

@api_router.delete("/diagnoses/{diagnosis_id}")
async def delete_diagnosis(diagnosis_id: str):
    """حذف تشخيص"""
    result = await db.diagnoses.delete_one({"id": diagnosis_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="التشخيص غير موجود")
    return {"message": "تم حذف التشخيص بنجاح"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)