"""
API Router Aggregator
Combines all route modules into a single router.
"""

from fastapi import APIRouter

from src.api.upload import router as upload_router
from src.api.screen import router as screen_router
from src.api.candidates import router as candidates_router
from src.api.chat import router as chat_router
from src.api.report import router as report_router
from src.api.questions import router as questions_router

api_router = APIRouter()

api_router.include_router(upload_router, tags=["Upload"])
api_router.include_router(screen_router, tags=["Screening"])
api_router.include_router(candidates_router, tags=["Candidates"])
api_router.include_router(chat_router, tags=["Chat"])
api_router.include_router(report_router, tags=["Reports"])
api_router.include_router(questions_router, tags=["Interview Questions"])
