"""Persistent Notifications & Human Task API Routes (Phase 12)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import resolve_organization, resolve_tender
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.models import HumanTask
from backend.app.infrastructure.database.session import get_db
from backend.app.services.notification_service import HumanTaskService, NotificationService

router = APIRouter(tags=["Notifications & Human Tasks"])


class CreateTaskRequest(BaseModel):
    task_type: str
    title: str
    description: Optional[str] = None
    tender_id: Optional[str] = None
    assigned_user_id: Optional[str] = None
    due_at: Optional[datetime] = None


@router.get("/notifications")
def list_notifications(
    unread_only: bool = Query(False),
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
) -> Dict[str, Any]:
    org_id = principal.org_id
    items = NotificationService.list_notifications(db, org_id, unread_only=unread_only)
    return {
        "status": "success",
        "count": len(items),
        "notifications": [
            {
                "id": n.id,
                "category": n.category,
                "severity": n.severity,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
) -> Dict[str, Any]:
    try:
        n = NotificationService.mark_read(db, notification_id, principal.org_id)
        return {"status": "success", "id": n.id, "is_read": n.is_read}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_human_task(
    payload: CreateTaskRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    resolve_organization(db, principal, principal.org_id)
    if payload.tender_id:
        resolve_tender(db, principal, payload.tender_id)
    task = HumanTaskService.create_task(
        db=db,
        organization_id=principal.org_id,
        task_type=payload.task_type,
        title=payload.title,
        description=payload.description,
        tender_id=payload.tender_id,
        assigned_user_id=payload.assigned_user_id,
        due_at=payload.due_at,
    )
    return {"status": "success", "id": task.id, "task_status": task.status}


@router.get("/tasks")
def list_human_tasks(
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
) -> Dict[str, Any]:
    tasks = (
        db.query(HumanTask)
        .filter(HumanTask.organization_id == principal.org_id)
        .order_by(HumanTask.created_at.desc())
        .all()
    )
    return {
        "status": "success",
        "tasks": [
            {
                "id": t.id,
                "task_type": t.task_type,
                "title": t.title,
                "status": t.status,
                "tender_id": t.tender_id,
                "assigned_user_id": t.assigned_user_id,
                "due_at": t.due_at.isoformat() if t.due_at else None,
            }
            for t in tasks
        ],
    }


@router.post("/tasks/{task_id}/complete")
def complete_human_task(
    task_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.REVIEWER)),
) -> Dict[str, Any]:
    try:
        t = HumanTaskService.complete_task(db, task_id, principal.org_id)
        return {"status": "success", "id": t.id, "task_status": t.status}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
