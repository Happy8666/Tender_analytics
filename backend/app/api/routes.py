# backend/app/api/routes.py
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_session
from app.services.search_orchestrator import orchestrator
from app.agents.analysis_agent import analysis_agent

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    conversation_history: Optional[list] = None
    filters: Optional[dict] = None


class ClarificationRequest(BaseModel):
    original_query: str
    clarification_response: str
    original_intent: dict
    conversation_history: Optional[list] = None


class ContractorVerifyRequest(BaseModel):
    inn: Optional[str] = None
    name: Optional[str] = None


@router.post("/search")
async def search_contractors(
    request: SearchRequest,
    session: AsyncSession = Depends(get_session)
):
    """Синхронный поиск (для простых случаев)"""
    results = []
    async for event in orchestrator.process_query(
        request.query,
        request.conversation_history,
        stream=False
    ):
        if event["type"] == "result":
            return event["data"]
        elif event["type"] == "clarification_needed":
            return {
                "status": "clarification_needed",
                "questions": event["questions"],
                "message": event["message"]
            }
        elif event["type"] == "no_results":
            return {
                "status": "no_results",
                "message": event["message"],
                "suggestions": event.get("suggestions", [])
            }

    return {"status": "error", "message": "Unexpected end of processing"}


@router.post("/search/clarify")
async def clarify_search(request: ClarificationRequest):
    """Обработка ответа на уточняющий вопрос"""
    results = []
    async for event in orchestrator.process_clarification(
        request.original_query,
        request.clarification_response,
        request.original_intent,
        request.conversation_history
    ):
        if event["type"] == "result":
            return event["data"]

    return {"status": "error"}


@router.post("/contractor/verify")
async def verify_contractor(request: ContractorVerifyRequest):
    """Проверка конкретного контрагента"""
    from app.agents.search_agent import search_agent

    results = await search_agent._search_specific_company(
        name=request.name or "",
        inn=request.inn
    )

    if not results:
        raise HTTPException(404, "Контрагент не найден")

    analysis = await analysis_agent.analyze_contractor(results[0])
    results[0]["analysis"] = analysis

    return results[0]


@router.post("/contractor/report")
async def generate_report(request: ContractorVerifyRequest):
    """Генерация полного отчёта по контрагенту"""
    from app.agents.search_agent import search_agent

    results = await search_agent._search_specific_company(
        name=request.name or "",
        inn=request.inn
    )

    if not results:
        raise HTTPException(404, "Контрагент не найден")

    report = await analysis_agent.generate_due_diligence_report(results[0])

    return {"report": report, "contractor": results[0]}


@router.post("/contractor/compare")
async def compare_contractors(contractors: list[ContractorVerifyRequest]):
    """Сравнение нескольких контрагентов"""
    from app.agents.search_agent import search_agent

    all_data = []
    for c in contractors:
        results = await search_agent._search_specific_company(
            name=c.name or "",
            inn=c.inn
        )
        if results:
            all_data.append(results[0])

    if len(all_data) < 2:
        raise HTTPException(400, "Нужно минимум 2 контрагента для сравнения")

    comparison = await analysis_agent.compare_contractors(all_data)
    return comparison