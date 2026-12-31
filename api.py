import io
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pypdf import PdfReader
from langgraph.types import Command

from skillgap_ai import graph, MAX_CV_LENGTH
from agents.session_registry import SessionRegistry, SessionUnavailable
from starlette.concurrency import run_in_threadpool

sessions = SessionRegistry(delete=lambda token: graph.checkpointer.delete_thread(token))


app = FastAPI(
    title="SkillGap AI API",
    version="2.0.0",
)


# ==========================================
# Frontend
# ==========================================

FRONTEND_DIR = Path(__file__).parent / "frontend"

@app.middleware("http")
async def private_api_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.mount(
    "/frontend",
    StaticFiles(directory=FRONTEND_DIR),
    name="frontend",
)


@app.get("/")
def home():
    return FileResponse(
        FRONTEND_DIR / "index.html"
    )


# ==========================================
# Request Schemas
# ==========================================

class JobSelectionRequest(BaseModel):
    thread_id: str
    selected_job_index: int



# ==========================================
# Helpers
# ==========================================

def extract_pdf_text(file_bytes: bytes) -> str:
    """
    Extract text from a PDF uploaded by the user.
    """

    try:
        reader = PdfReader(
            io.BytesIO(file_bytes)
        )

        if len(reader.pages) > 20:
            raise HTTPException(status_code=400, detail="CV must contain at most 20 pages.")
        pages = []
        total_length = 0

        for page in reader.pages:
            text = page.extract_text()

            if text:
                total_length += len(text)
                if total_length > MAX_CV_LENGTH:
                    raise HTTPException(status_code=400, detail="CV text exceeds allowed length.")
                pages.append(text)

        return "\n".join(pages).strip()

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=(
                "Could not read the PDF file: "
                f"{type(error).__name__}"
            ),
        )


def get_interrupt_payload(result: dict):
    """
    Extract the Human-in-the-Loop payload returned
    by LangGraph interrupt().
    """

    interrupts = result.get(
        "__interrupt__",
        [],
    )

    if not interrupts:
        return None

    current_interrupt = interrupts[0]

    return getattr(
        current_interrupt,
        "value",
        current_interrupt,
    )


# ==========================================
# Health Check
# ==========================================

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "SkillGap AI",
    }


# ==========================================
# Start Analysis
# ==========================================

@app.post("/api/start")
async def start_analysis(
    cv: UploadFile = File(...),
    target_role: str = Form(...),
    location: str = Form(...),
    provider_consent: bool = Form(False),
):
    """
    Start SkillGap AI.

    Runs:
    - Profile Analyzer
    - Job Scout
    - Supervisor
    - Job Validation

    Then pauses at Human-in-the-Loop
    and returns jobs to the frontend.
    """

    # --------------------------------------
    # Validate file
    # --------------------------------------

    filename = (
        cv.filename or ""
    ).lower()

    if not filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail=(
                "Only PDF CV files are supported "
                "in the current demo."
            ),
        )

    if not provider_consent:
        raise HTTPException(status_code=400, detail="Consent to external AI processing is required.")
    if not 1 <= len(target_role.strip()) <= 160 or not 1 <= len(location.strip()) <= 160:
        raise HTTPException(status_code=400, detail="Invalid role or location.")

    try:
        file_bytes = await cv.read(10 * 1024 * 1024 + 1)
    finally:
        await cv.close()

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded CV is empty.",
        )

    # 10 MB limit
    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="CV file exceeds 10 MB.",
        )

    # --------------------------------------
    # PDF → text
    # --------------------------------------

    cv_text = await run_in_threadpool(extract_pdf_text, file_bytes)

    if not cv_text:
        raise HTTPException(
            status_code=400,
            detail=(
                "No readable text was found "
                "inside the PDF."
            ),
        )

    # --------------------------------------
    # Create LangGraph thread
    # --------------------------------------

    try:
        thread_id = sessions.create()
    except SessionUnavailable:
        raise HTTPException(status_code=503, detail="Analysis capacity reached. Try again later.")

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    initial_state = {
        "cv_text": cv_text,
        "target_role": target_role.strip(),
        "location": location.strip(),
        "execution_logs": [],
    }

    # --------------------------------------
    # Run graph until interrupt
    # --------------------------------------

    try:
        result = await run_in_threadpool(graph.invoke, initial_state, config=config)

    except Exception as error:
        sessions.release(thread_id)
        raise HTTPException(
            status_code=500,
            detail=(
                "SkillGap workflow failed: "
                f"{type(error).__name__}"
            ),
        )

    # --------------------------------------
    # Controlled failure
    # --------------------------------------

    if result.get("error_message"):
        sessions.release(thread_id)
        raise HTTPException(status_code=400, detail="Analysis could not be validated.")

    # --------------------------------------
    # Human-in-the-Loop
    # --------------------------------------

    interrupt_payload = (
        get_interrupt_payload(result)
    )

    if interrupt_payload:
        sessions.release(thread_id, keep=True)
        return {
            "status":
                "waiting_for_job_selection",

            "thread_id":
                thread_id,

            "limited_results":
                interrupt_payload.get(
                    "limited_results",
                    False,
                ),

            "jobs":
                interrupt_payload.get(
                    "jobs",
                    [],
                ),

            "execution_logs":
                result.get(
                    "execution_logs",
                    [],
                ),
        }

    # Never return the full graph state (which contains raw CV text).
    sessions.release(thread_id)

    raise HTTPException(
        status_code=500,
        detail=(
            "Workflow did not return job selection "
            "or a final result."
        ),
    )


# ==========================================
# Resume After Job Selection
# ==========================================

@app.post("/api/select-job")
def select_job(
    request: JobSelectionRequest,
):
    """
    Resume the same LangGraph execution after
    the user selects a job.

    Runs the remaining workflow:
    Requirements → Gap Analyzer →
    Career Coach → Supervisor → Final Report
    """

    try:
        sessions.claim(request.thread_id)
    except SessionUnavailable:
        raise HTTPException(status_code=404, detail="Analysis session unavailable.")
    config = {
        "configurable": {
            "thread_id":
                request.thread_id,
        }
    }

    try:
        result = graph.invoke(
            Command(
                resume=request.selected_job_index
            ),
            config=config,
        )

    except Exception as error:
        sessions.release(request.thread_id)
        raise HTTPException(
            status_code=500,
            detail=(
                "Could not resume SkillGap workflow: "
                f"{type(error).__name__}"
            ),
        )

    # --------------------------------------
    # Invalid selection may interrupt again
    # --------------------------------------

    interrupt_payload = (
        get_interrupt_payload(result)
    )

    if interrupt_payload:
        sessions.release(request.thread_id, keep=True)
        return {
            "status":
                "waiting_for_job_selection",

            "thread_id":
                request.thread_id,

            "limited_results":
                interrupt_payload.get(
                    "limited_results",
                    False,
                ),

            "jobs":
                interrupt_payload.get(
                    "jobs",
                    [],
                ),

            "message":
                "Please select a valid job number.",

            "execution_logs":
                result.get(
                    "execution_logs",
                    [],
                ),
        }

    # --------------------------------------
    # Controlled failure
    # --------------------------------------

    sessions.release(request.thread_id)
    if result.get("error_message"):
        raise HTTPException(status_code=400, detail="Analysis could not be validated.")

    # --------------------------------------
    # Final response for frontend
    # --------------------------------------

    return {
        "status": "completed",

        "thread_id":
            request.thread_id,

        "selected_job":
            result.get(
                "selected_job",
                {},
            ),

        "candidate_profile":
            result.get(
                "candidate_profile",
                {},
            ),

        "job_requirements":
            result.get(
                "job_requirements",
                {},
            ),

        "gap_analysis":
            result.get(
                "gap_analysis",
                {},
            ),

        "recommendations":
            result.get(
                "recommendations",
                {},
            ),

        "final_report":
            result.get(
                "final_report",
                "",
            ),

        "execution_logs":
            result.get(
                "execution_logs",
                [],
            ),
    }


# ==========================================
# Run
# ==========================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )