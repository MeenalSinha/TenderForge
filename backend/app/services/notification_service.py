"""Persistent Notification & Human Task SLA Service (Phase 12)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import HumanTask, Notification


class NotificationService:
    """Manages persistent tenant-scoped notifications."""

    @staticmethod
    def create_notification(
        db: Session,
        organization_id: str,
        title: str,
        message: str,
        category: str = "workflow",
        severity: str = "info",
        workspace_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Notification:
        notif = Notification(
            organization_id=organization_id,
            workspace_id=workspace_id,
            user_id=user_id,
            category=category,
            severity=severity,
            title=title,
            message=message,
        )
        db.add(notif)
        db.commit()
        db.refresh(notif)
        return notif

    @staticmethod
    def list_notifications(
        db: Session,
        organization_id: str,
        unread_only: bool = False,
        limit: int = 50,
    ) -> List[Notification]:
        q = db.query(Notification).filter(Notification.organization_id == organization_id)
        if unread_only:
            q = q.filter(Notification.is_read.is_(False))
        return q.order_by(Notification.created_at.desc()).limit(limit).all()

    @staticmethod
    def mark_read(db: Session, notification_id: str, organization_id: str) -> Notification:
        notif = (
            db.query(Notification)
            .filter(
                Notification.id == notification_id,
                Notification.organization_id == organization_id,
            )
            .first()
        )
        if not notif:
            raise ValueError("Notification not found.")
        notif.is_read = True
        notif.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notif)
        return notif


class HumanTaskService:
    """Manages human-owned workflow tasks and SLA escalations."""

    @staticmethod
    def create_task(
        db: Session,
        organization_id: str,
        task_type: str,
        title: str,
        description: Optional[str] = None,
        tender_id: Optional[str] = None,
        assigned_user_id: Optional[str] = None,
        due_at: Optional[datetime] = None,
    ) -> HumanTask:
        task = HumanTask(
            organization_id=organization_id,
            tender_id=tender_id,
            task_type=task_type,
            title=title,
            description=description,
            assigned_user_id=assigned_user_id,
            due_at=due_at,
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def complete_task(db: Session, task_id: str, organization_id: str) -> HumanTask:
        task = (
            db.query(HumanTask)
            .filter(HumanTask.id == task_id, HumanTask.organization_id == organization_id)
            .first()
        )
        if not task:
            raise ValueError("Task not found.")
        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def escalate_overdue_tasks(db: Session, organization_id: str) -> List[HumanTask]:
        now = datetime.now(timezone.utc)
        tasks = (
            db.query(HumanTask)
            .filter(
                HumanTask.organization_id == organization_id,
                HumanTask.status.in_(["pending", "in_progress"]),
                HumanTask.due_at.isnot(None),
            )
            .all()
        )
        escalated: List[HumanTask] = []
        for task in tasks:
            due = task.due_at
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            if due < now:
                task.status = "escalated"
                escalated.append(task)
                NotificationService.create_notification(
                    db=db,
                    organization_id=organization_id,
                    title=f"SLA Escalation: {task.title}",
                    message=f"Task '{task.title}' exceeded its due date ({due.isoformat()}).",
                    category="sla_escalation",
                    severity="warning",
                    user_id=task.assigned_user_id,
                )
        if escalated:
            db.commit()
        return escalated
