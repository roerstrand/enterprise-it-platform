from dataclasses import dataclass
from datetime import datetime

from services.incident.bll.sla import compute_sla

@dataclass(frozen=True)
class IncidentDto:
    id: int
    title: str
    description: str
    status: str
    severity: str
    ci_id: int
    ai_summary: str | None
    ai_summary_status: str
    ai_suggested_severity: str | None
    ai_suggested_status: str | None
    created_at: datetime
    updated_at: datetime
    assignee_user_id: int | None
    first_response_at: datetime | None
    resolved_at: datetime | None
    sla: dict

    @classmethod
    def from_model(cls, incident):
        return cls(
            id=incident.id,
            title=incident.title,
            description=incident.description,
            status=incident.status,
            severity=incident.severity,
            ci_id=incident.ci_id,
            ai_summary=incident.ai_summary,
            ai_summary_status=incident.ai_summary_status,
            ai_suggested_severity=incident.ai_suggested_severity,
            ai_suggested_status=incident.ai_suggested_status,
            created_at=incident.created_at,
            updated_at=incident.updated_at,
            assignee_user_id=incident.assignee_user_id,
            first_response_at=incident.first_response_at,
            resolved_at=incident.resolved_at,
            sla=compute_sla(
                incident.created_at,
                incident.severity,
                incident.first_response_at,
                incident.resolved_at,
                incident.status,
            ),
        )

@dataclass(frozen=True)
class IncidentPageDto:
    incidents: list[IncidentDto]
    total_count: int
    page: int
    page_size: int

@dataclass(frozen=True)
class AffectedCiDto:
    name: str
    environment: str
    ci_type: str
    owner_name: str
    owner_email: str
