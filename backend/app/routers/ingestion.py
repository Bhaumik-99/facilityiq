from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import IngestionBatch
from app.services.ingestion import _serialize_batch, commit_ingestion_batch, ingest_uploaded_file
from app.services.sample_files import build_sample_excel

router = APIRouter(prefix="/api/ingestion", tags=["ingestion"])


@router.post("/upload")
async def upload_files(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")
    results = []
    for f in files:
        content = await f.read()
        try:
            res = ingest_uploaded_file(db, filename=f.filename or "upload.xlsx", content=content)
            results.append(res)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"batches": results}


@router.post("/batches/{batch_id}/commit")
def commit_batch(batch_id: str, db: Session = Depends(get_db)):
    try:
        return commit_ingestion_batch(db, batch_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/batches")
def list_batches(db: Session = Depends(get_db)):
    rows = db.query(IngestionBatch).order_by(IngestionBatch.created_at.desc()).limit(25).all()
    return {"batches": [_serialize_batch(b) for b in rows]}


@router.get("/samples/{sample_type}")
def download_sample_file(sample_type: str):
    if sample_type not in {"complaints", "expenses", "energy"}:
        raise HTTPException(status_code=404, detail="Sample type must be complaints, expenses, or energy.")
    filename, data = build_sample_excel(sample_type)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
