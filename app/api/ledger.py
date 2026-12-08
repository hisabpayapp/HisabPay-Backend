from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from app.models.schemas import DashboardKPISummary, ContactResponse, WhoOwesMeResponse
from app.services.data_store import db
from app.services.ledger_engine import LedgerCalculationEngine
from app.api.deps import get_current_user

router = APIRouter(prefix="/ledger", tags=["Ledger Calculations & KPIs"])

@router.get("/summary", response_model=DashboardKPISummary)
def get_ledger_summary(current_user: dict = Depends(get_current_user)):
    user_id = current_user["uid"]
    contacts = db.get_contacts(user_id)
    transactions = db.get_transactions(user_id)

    kpis = LedgerCalculationEngine.calculate_dashboard_kpis(contacts, transactions)
    return kpis

@router.get("/who-owes-me", response_model=WhoOwesMeResponse)
def get_who_owes_me(
    timeframe: str = Query("all", pattern="^(all|today|week|month|year|custom)$"),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Dedicated Who Owes Me analytics engine.
    Computes top debtors, creditors, overdue loans, and recently settled accounts.
    """
    user_id = current_user["uid"]
    contacts = db.get_contacts(user_id)
    transactions = db.get_transactions(user_id)

    res = LedgerCalculationEngine.calculate_who_owes_me(
        contacts=contacts,
        transactions=transactions,
        timeframe=timeframe,
        start_date=start_date,
        end_date=end_date
    )
    return res

@router.get("/outstanding")
def get_outstanding_ledger(current_user: dict = Depends(get_current_user)):
    user_id = current_user["uid"]
    contacts = db.get_contacts(user_id)
    transactions = db.get_transactions(user_id)

    kpis = LedgerCalculationEngine.calculate_dashboard_kpis(contacts, transactions)

    receivables = [c for c in kpis.friends_with_pending if c.amount_owed_to_user > 0]
    payables = [c for c in kpis.friends_with_pending if c.amount_owed_by_user > 0]

    return {
        "total_receivable": kpis.total_receivable,
        "total_payable": kpis.total_payable,
        "net_balance": round(kpis.total_receivable - kpis.total_payable, 2),
        "receivables": receivables,
        "payables": payables
    }
