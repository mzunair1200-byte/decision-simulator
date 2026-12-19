import os
import json
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field as PField, ValidationError, field_validator
from groq import Groq, NotFoundError, BadRequestError
from dotenv import load_dotenv
from sqlmodel import Field, SQLModel, create_engine, Session, select

load_dotenv()

# --- DATABASE CONFIGURATION ---
# Guard against missing URL
DATABASE_URL = os.environ.get("POSTGRES_URL") 

if not DATABASE_URL:
    print("WARNING: POSTGRES_URL not found, falling back to SQLite")
    DATABASE_URL = "sqlite:///./database.db"
else:
    # Name the driver explicitly. A bare "postgresql://" lets newer SQLAlchemy pick
    # psycopg v3, which isn't installed here (we ship psycopg2-binary) and crashes on import.
    for prefix in ("postgres://", "postgresql://"):
        if DATABASE_URL.startswith(prefix):
            DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len(prefix):]
            break

# Create engine with a shorter timeout for serverless
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# --- MODELS ---
class Decision(SQLModel, table=True):
    __table_args__ = {"extend_existing": True} 
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    prompt: str
    risk_percentage: int
    worst_case: str
    likely_case: str
    healthy_outcome: str
    suggestions: str  
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# --- APP SETUP ---
app = FastAPI()

app.add_middleware(
    CORSMiddleware, 
    allow_origins=["*"], 
    allow_methods=["*"], 
    allow_headers=["*"]
)

# Initialize Groq with a guard
GRO_KEY = os.environ.get("GROQ_API_KEY")
client = None
if GRO_KEY:
    client = Groq(api_key=GRO_KEY)

class DecisionRequest(BaseModel):
    prompt: str = PField(min_length=5, max_length=2000)
    username: str = PField(min_length=1, max_length=100)

    @field_validator("prompt", "username")
    @classmethod
    def strip_text(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be blank")
        return v


class Factor(BaseModel):
    """One thing driving the risk score (shown as a bar in the UI)."""
    name: str = PField(min_length=1, max_length=60)
    impact: int = PField(ge=0, le=100)  # how much this factor contributes to risk


class AIAnalysis(BaseModel):
    """Strict schema for what the model must return. Anything off => retry."""
    risk_percentage: int = PField(ge=0, le=100)
    confidence: int = PField(ge=0, le=100, default=60)
    verdict: str = PField(default="Proceed with caution", max_length=80)
    summary: str = PField(default="", max_length=400)
    worst_case: str = PField(min_length=10)
    likely_case: str = PField(min_length=10)
    healthy_outcome: str = PField(min_length=10)
    risk_factors: List[Factor] = PField(default_factory=list, max_length=6)
    suggestions: List[str] = PField(min_length=3, max_length=7)

    @field_validator("risk_percentage", "confidence", mode="before")
    @classmethod
    def coerce_percent(cls, v):
        # Models sometimes send "67%", 67.4 or "67" - accept those, clamp the rest.
        if isinstance(v, str):
            v = v.replace("%", "").strip()
        v = round(float(v))
        return max(0, min(100, v))

    @field_validator("suggestions")
    @classmethod
    def clean_suggestions(cls, v: List[str]) -> List[str]:
        cleaned = [s.strip() for s in v if isinstance(s, str) and s.strip()]
        if len(cleaned) < 3:
            raise ValueError("need at least 3 non-empty suggestions")
        return cleaned


SYSTEM_PROMPT = """You are a senior decision scientist and risk consultant. You give honest, specific, \
numerate analysis of a single decision. You are NOT a motivational coach.

HOW TO THINK (do this silently, do not output it):
1. Identify the real decision, the options, the time horizon and what is irreversible.
2. Pull out every concrete detail the user gave (amounts, ages, deadlines, locations, skills). \
Anchor the analysis to those details. If key facts are missing, state the assumption you made inside the text.
3. Estimate downside probability and severity, upside probability, and how reversible the decision is.

RISK SCORE CALIBRATION (risk_percentage = chance the decision ends materially worse than the status quo):
- 0-20: low risk, easily reversible, small stakes (e.g. buying a book, trying a new IDE)
- 21-40: moderate, recoverable (e.g. switching teams, a side project with real time cost)
- 41-60: significant, partly reversible (e.g. changing careers with savings runway)
- 61-80: high, hard to reverse (e.g. quitting with no runway, large concentrated investment)
- 81-100: severe or near-irreversible, catastrophic downside (e.g. all savings on one speculative asset, leveraged bets)
Use a specific, non-round number (e.g. 37, 64, 78). Never default to 50.

FIELD RULES:
- verdict: 2-5 words, e.g. "Proceed with a safety net", "Wait and gather data", "Do not proceed".
- summary: ONE sentence (max 30 words) giving the bottom line.
- worst_case: 2-3 sentences. Name the "point of no return" and what it would concretely cost the user.
- likely_case: 2-3 sentences. The most probable outcome, with realistic timelines or numbers where possible.
- healthy_outcome: 2-3 sentences. What success looks like if executed well, and what must go right.
- risk_factors: 3-5 items. name = short label (max 4 words). impact = 0-100, how much it drives the risk.
- suggestions: exactly 5 items. Each is ONE concrete action that mitigates a risk named above, \
starting with a verb, specific enough to do this week. Ban generic advice ("do research", "follow your heart", "be careful").
- confidence: 0-100, how sure you are given how much detail the user provided (vague input => lower).

If the input is not a real decision (gibberish, a greeting, harmful intent), still return valid JSON: \
risk_percentage 0, confidence 10, verdict "Not enough information", and explain in summary what you need.

OUTPUT: return ONLY one JSON object, no markdown, no commentary, exactly these keys:
{
  "risk_percentage": int,
  "confidence": int,
  "verdict": str,
  "summary": str,
  "worst_case": str,
  "likely_case": str,
  "healthy_outcome": str,
  "risk_factors": [{"name": str, "impact": int}],
  "suggestions": [str, str, str, str, str]
}"""

MAX_ATTEMPTS = 3

# Models are tried in order. Set GROQ_MODEL in Vercel to pick your own first choice;
# if Groq retires a model (404 / "decommissioned"), we silently move to the next one.
MODEL_CANDIDATES = [
    m for m in [
        os.environ.get("GROQ_MODEL"),
        "openai/gpt-oss-120b",
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
    ] if m
]
_working_model: Optional[str] = None  # remembered between calls while the instance is warm


def call_model(messages: list, temperature: float):
    """Call Groq, falling through the candidate list if a model is gone/unsupported."""
    global _working_model
    order = ([_working_model] if _working_model else []) + [m for m in MODEL_CANDIDATES if m != _working_model]
    last_exc = None
    for model in order:
        try:
            completion = client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=temperature,
                max_tokens=1500,
            )
            _working_model = model
            return completion
        except (NotFoundError, BadRequestError) as e:
            # model retired, renamed or doesn't support JSON mode -> try the next one
            print(f"Model {model} unusable: {str(e)[:200]}")
            if model == _working_model:
                _working_model = None
            last_exc = e
    raise last_exc or RuntimeError("No Groq model available")


def extract_json(raw: str) -> dict:
    """Parse model output; tolerate stray ```json fences or text around the object."""
    raw = (raw or "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start == -1 or end <= start:
            raise
        return json.loads(raw[start : end + 1])


def run_analysis(user_prompt: str) -> AIAnalysis:
    """Call Groq and validate the result. On bad JSON/schema, tell the model what
    was wrong and retry (up to MAX_ATTEMPTS)."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Decision to analyze:\n\"\"\"\n{user_prompt}\n\"\"\""},
    ]
    last_error = "unknown"
    for attempt in range(1, MAX_ATTEMPTS + 1):
        completion = call_model(messages, 0.4 if attempt == 1 else 0.2)
        raw = completion.choices[0].message.content
        try:
            return AIAnalysis.model_validate(extract_json(raw))
        except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as e:
            last_error = str(e)[:500]
            print(f"AI output invalid (attempt {attempt}): {last_error}")
            messages += [
                {"role": "assistant", "content": raw or ""},
                {
                    "role": "user",
                    "content": (
                        "Your last reply failed validation: "
                        f"{last_error}\nReturn the corrected JSON object only, following the schema exactly."
                    ),
                },
            ]
    raise ValueError(f"Model returned invalid output after {MAX_ATTEMPTS} attempts: {last_error}")


# --- ROUTES ---

@app.get("/api/python")
def hello():
    return {
        "status": "online",
        "database": "postgres" if DATABASE_URL.startswith("postgresql") else "sqlite",
        "ai_ready": client is not None,
        "model": _working_model or (MODEL_CANDIDATES[0] if MODEL_CANDIDATES else None)
    }

@app.post("/api/predict")
async def analyze_decision(request: DecisionRequest):
    if not client:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY is not configured in Vercel")
    
    try:
        # Create tables right before we need them (Safe for Serverless)
        SQLModel.metadata.create_all(engine)
        analysis = run_analysis(request.prompt)
    except ValueError as e:
        # The model kept giving unusable output - a gateway-style error, not our crash
        print(f"Prediction Error: {e}")
        raise HTTPException(status_code=502, detail="The AI returned an unreadable answer. Please try again.")
    except Exception as e:
        print(f"Prediction Error: {e}")
        raise HTTPException(status_code=500, detail="Analysis failed. Please try again.")

    # Extra fields (confidence, verdict, factors...) are packed into the existing
    # `suggestions` JSON column so no database migration is needed.
    stored = {
        "items": analysis.suggestions,
        "confidence": analysis.confidence,
        "verdict": analysis.verdict,
        "summary": analysis.summary,
        "risk_factors": [f.model_dump() for f in analysis.risk_factors],
    }
    try:
        with Session(engine) as session:
            new_decision = Decision(
                username=request.username,
                prompt=request.prompt,
                risk_percentage=analysis.risk_percentage,
                worst_case=analysis.worst_case,
                likely_case=analysis.likely_case,
                healthy_outcome=analysis.healthy_outcome,
                suggestions=json.dumps(stored),
            )
            session.add(new_decision)
            session.commit()
    except Exception as e:
        # Saving history failing shouldn't throw away a good analysis
        print(f"Save Error: {e}")

    return analysis.model_dump()


def unpack_suggestions(raw: str) -> dict:
    """Read the `suggestions` column. Old rows hold a plain list; new rows hold a dict."""
    data = json.loads(raw)
    if isinstance(data, list):
        return {"suggestions": data, "confidence": None, "verdict": "", "summary": "", "risk_factors": []}
    return {
        "suggestions": data.get("items", []),
        "confidence": data.get("confidence"),
        "verdict": data.get("verdict", ""),
        "summary": data.get("summary", ""),
        "risk_factors": data.get("risk_factors", []),
    }


@app.get("/api/history/{username}")
async def get_history(username: str):
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            statement = select(Decision).where(Decision.username == username).order_by(Decision.id.desc())
            results = session.exec(statement).all()
            
            return [{
                "id": r.id,
                "prompt": r.prompt,
                "risk_percentage": r.risk_percentage,
                "worst_case": r.worst_case,
                "likely_case": r.likely_case,
                "healthy_outcome": r.healthy_outcome,
                **unpack_suggestions(r.suggestions),
                "timestamp": r.timestamp
            } for r in results]
    except Exception as e:
        print(f"History Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))