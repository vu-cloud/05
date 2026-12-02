from fastapi import FastAPI

from drafts_router import router as drafts_router

app = FastAPI(title="Follow-up Composer")
app.include_router(drafts_router)
