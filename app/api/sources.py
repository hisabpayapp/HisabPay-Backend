from typing import List
from fastapi import APIRouter, HTTPException, status, Depends
from app.models.schemas import DataSourceItem, DataSourceCreate
from app.services.data_store import db
from app.api.deps import get_current_user

router = APIRouter(prefix="/sources", tags=["Multi-Account Financial Data Sources"])

@router.get("", response_model=List[DataSourceItem])
def get_data_sources(current_user: dict = Depends(get_current_user)):
    user_id = current_user["uid"]
    return db.get_data_sources(user_id)

@router.post("", response_model=DataSourceItem, status_code=status.HTTP_201_CREATED)
def add_data_source(payload: DataSourceCreate, current_user: dict = Depends(get_current_user)):
    user_id = current_user["uid"]
    return db.create_data_source(user_id, payload)

@router.post("/{source_id}/sync", response_model=DataSourceItem)
def sync_data_source(source_id: str, current_user: dict = Depends(get_current_user)):
    user_id = current_user["uid"]
    synced = db.sync_data_source(user_id, source_id)
    if not synced:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data source not found.")
    return synced
