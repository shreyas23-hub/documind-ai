from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from app.core.security_middleware import SecurityMiddleware
from app.core.config import get_settings
from app.core.observability import ObservabilityMiddleware, configure_logging
from app.api.routes.health import router as health_router
from app.api.routes.profiles import router as profile_router
from app.api.routes.documents import router as documents_router
from app.api.routes.intelligence import router as intelligence_router
from app.api.routes.legal_corpus import router as legal_corpus_router
from app.api.routes.legal_assistant import router as legal_assistant_router
from app.api.routes.legal_research import router as legal_research_router
from app.api.routes.case_law import router as case_law_router
from app.api.routes.precedent_intelligence import router as precedent_intelligence_router
from app.api.routes.judgment_analysis import router as judgment_analysis_router
from app.api.routes.case_preparation import router as case_preparation_router
from app.api.routes.multilingual import router as multilingual_router
from app.api.routes.voice_assistant import router as voice_assistant_router
from app.api.routes.advocate_workspace import router as advocate_workspace_router
from app.api.routes.payments import router as payments_router
from app.api.routes.admin import router as admin_router

configure_logging()
settings = get_settings()
app = FastAPI(
    title="DocuMind AI API",
    version="1.0.0-phase29",
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "PATCH", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(ObservabilityMiddleware)
app.add_middleware(
    SecurityMiddleware,
    max_body_bytes=settings.request_body_limit_bytes,
    general_limit=settings.rate_limit_per_minute,
    auth_limit=settings.auth_rate_limit_per_minute,
)
if settings.allowed_hosts:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)

app.include_router(health_router)
app.include_router(profile_router)
app.include_router(documents_router)
app.include_router(intelligence_router)
app.include_router(legal_corpus_router)
app.include_router(legal_assistant_router)
app.include_router(legal_research_router)
app.include_router(case_law_router)
app.include_router(precedent_intelligence_router)
app.include_router(judgment_analysis_router)
app.include_router(case_preparation_router)
app.include_router(multilingual_router)
app.include_router(voice_assistant_router)
app.include_router(advocate_workspace_router)
app.include_router(payments_router)
app.include_router(admin_router)


@app.get("/", tags=["system"])
def root():
    return {"message": "DocuMind AI API foundation", "phase": 29}
