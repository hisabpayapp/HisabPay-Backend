from typing import List
from fastapi import APIRouter, Depends, HTTPException
from app.models.schemas import SubscriptionCreate, SubscriptionResponse
from app.services.data_store import db
from app.api.deps import get_current_user

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions & Recurring Payments"])


@router.get("", response_model=List[SubscriptionResponse])
def list_subscriptions(current_user: dict = Depends(get_current_user)):
    return db.get_subscriptions(current_user["uid"])


@router.post("", response_model=SubscriptionResponse)
def create_subscription(
    payload: SubscriptionCreate,
    current_user: dict = Depends(get_current_user),
):
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="Subscription amount must be greater than 0.")
    return db.create_subscription(current_user["uid"], payload)


@router.post("/{sub_id}/pay", response_model=SubscriptionResponse)
def mark_subscription_paid(
    sub_id: str,
    current_user: dict = Depends(get_current_user),
):
    res = db.mark_subscription_paid(current_user["uid"], sub_id)
    if not res:
        raise HTTPException(status_code=404, detail="Subscription not found.")
    return res


@router.post("/{sub_id}/toggle", response_model=SubscriptionResponse)
def toggle_subscription_status(
    sub_id: str,
    current_user: dict = Depends(get_current_user),
):
    res = db.toggle_subscription_status(current_user["uid"], sub_id)
    if not res:
        raise HTTPException(status_code=404, detail="Subscription not found.")
    return res


@router.delete("/{sub_id}")
def delete_subscription(
    sub_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not db.delete_subscription(current_user["uid"], sub_id):
        raise HTTPException(status_code=404, detail="Subscription not found.")
    return {"status": "deleted"}
