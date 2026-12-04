from fastapi import FastAPI, Depends

from app import scheduler
from app.api.health import router as health_router
from app.api.runs import router as runs_router
from app.api.suggestions import router as suggestions_router
from app.api.auth import router as auth_router
from app.api.auth import get_current_user
from app.scheduler import start_scheduler
from app.services.email_sender import send_report_email
from app.services.calculation import calculate_client_hours
from app.models.suggestion import Suggestion
from sqlalchemy import select
from app.db import SessionLocal
from app.models.calculation_run import CalculationRun
import time
from fastapi import Request
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    scheduler.shutdown()

app = FastAPI(
    title="Redmine Regulatory Works Service",
    description="Сервис анализа трудозатрат и подбора регламентных работ",
    version="0.1.0",
    lifespan=lifespan,
)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    print(f"PROFILING: {request.method} {request.url.path} took {process_time:.2f} sec")
    response.headers["X-Process-Time"] = str(process_time)
    return response

app.include_router(health_router)
app.include_router(runs_router)
app.include_router(suggestions_router)
app.include_router(auth_router)

@app.get("/")
def root():
    return {"service": "redmine-regulatory-service", "version": "0.1.0"}

@app.get("/test-scheduler")
def test_scheduler(user: str = Depends(get_current_user)):
    from app.scheduler import scheduled_run
    scheduled_run()
    return {"status": "scheduler executed"}


@app.get("/api/send-report")
def send_manual_report(
    period_year: int = 2026, 
    period_month: int = 10,
    user: str = Depends(get_current_user)
):
    # формирует и отправляет отчет на почту вручную
    db = SessionLocal()
    try:
        # поиск последнего успешного запуска за период
        last_run = db.execute(
            select(CalculationRun)
            .where(CalculationRun.period_year == period_year)
            .where(CalculationRun.period_month == period_month)
            .where(CalculationRun.status == "COMPLETED")
            .order_by(CalculationRun.id.desc())
            .limit(1)
        ).scalar_one_or_none()

        run_id = last_run.id if last_run else None

        # подсчет выработки
        calc_results = calculate_client_hours(db, period_year, period_month)
        clients_data = []
        
        for r in calc_results:
            # взятие предложения только из этого запуска
            if run_id:
                suggestions = db.execute(
                    select(Suggestion)
                    .where(Suggestion.calculation_run_id == run_id)
                    .where(Suggestion.client_id == r["client_id"])
                ).scalars().all()
            else:
                suggestions = []
            
            clients_data.append({
                "name": r["client_name"],
                "planned_hours": r["planned_hours"],
                "actual_hours": r["actual_hours"],
                "deficit_hours": r["deficit_hours"],
                "below_threshold": r["below_threshold"],
                "suggestions": [
                    {
                        "title": s.title, 
                        "estimated_hours": s.estimated_hours, 
                        "reason": s.reason,
                        "source": s.source,
                        "description": s.description,
                    }
                    for s in suggestions
                ],
            })
        
        success = send_report_email(period_year, period_month, clients_data)
        return {"status": "sent" if success else "failed"}
    finally:
        db.close()