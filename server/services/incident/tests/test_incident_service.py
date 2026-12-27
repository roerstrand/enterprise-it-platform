import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from services.incident.bll.incident_errors import AssigneeNotFound, IncidentNotFound, InvalidSuggestedSeverity
from services.incident.bll.incident_lifecycle import InvalidSeverity, InvalidStatusTransition
from services.incident.bll.incident_service import IncidentService

ACTOR = {"actor_user_id": 1, "actor_email": "admin@test.com"}

@asynccontextmanager
async def database_context():
    yield object()

def build_incident(incident_id=1, **changes):
    now = datetime.now(timezone.utc)
    values = {
        "id": incident_id,
        "title": "Checkout fails",
        "description": "500 errors",
        "status": "open",
        "severity": "low",
        "ci_id": 3,
        "ai_summary": None,
        "ai_summary_status": "pending",
        "ai_suggested_severity": None,
        "ai_suggested_status": None,
        "created_at": now,
        "updated_at": now,
        "assignee_user_id": None,
        "first_response_at": None,
        "resolved_at": None,
    }
    return SimpleNamespace(**(values | changes))

class InMemoryIncidentRepository:
    def __init__(self, *incidents):
        self.incidents = {incident.id: incident for incident in incidents}
        self.list_arguments = None

    async def create_incident_in_db(self, db, title, description, severity, ci_id):
        incident = build_incident(len(self.incidents) + 1, title=title, severity=severity, ci_id=ci_id)
        self.incidents[incident.id] = incident
        return incident

    async def get_incident_by_id_from_db(self, db, incident_id):
        return self.incidents.get(incident_id)

    async def list_incidents_filtered_from_db(self, db, **arguments):
        self.list_arguments = arguments
        return list(self.incidents.values()), len(self.incidents)

    async def update_incident_status_in_db(self, db, incident_id, status, first_response_at, resolved_at):
        incident = self.incidents[incident_id]
        incident.status, incident.first_response_at, incident.resolved_at = status, first_response_at, resolved_at
        return incident

    async def update_incident_severity_in_db(self, db, incident_id, severity):
        self.incidents[incident_id].severity = severity
        return self.incidents[incident_id]

    async def update_incident_assignee_in_db(self, db, incident_id, assignee_user_id):
        self.incidents[incident_id].assignee_user_id = assignee_user_id
        return self.incidents[incident_id]

class InMemoryIncidentUpdateRepository:
    def __init__(self):
        self.texts = []

    async def create_incident_update_in_db(self, db, incident_id, text, author_user_id):
        self.texts.append(text)

class RecordingAiService:
    def __init__(self):
        self.started = []

    async def store_summary_and_severity(self, incident):
        self.started.append(("summary", incident.id))

    async def store_suggested_status(self, incident):
        self.started.append(("status", incident.id))

class Harness:
    def __init__(self, *incidents):
        self.repository = InMemoryIncidentRepository(*incidents)
        self.updates = InMemoryIncidentUpdateRepository()
        self.ai_service = RecordingAiService()
        self.audited = []
        self.service = IncidentService(
            database_context,
            self.repository,
            self.updates,
            None,
            self.ai_service,
            self.get_ci,
            self.get_user_name,
            self.record,
        )

    async def get_ci(self, ci_id):
        return None

    async def get_user_name(self, user_id):
        if user_id == 99:
            raise AssigneeNotFound(user_id)
        return f"User {user_id}"

    async def record(self, actor_user_id, actor_email, action, entity_type, entity_id, before=None, after=None):
        self.audited.append((action, before, after))

    def run(self, call):
        async def run_and_let_background_work_finish():
            result = await call
            await asyncio.sleep(0)
            return result

        return asyncio.run(run_and_let_background_work_finish())

def test_create_incident_records_it_and_starts_the_summary():
    harness = Harness()

    incident = harness.run(harness.service.create_incident("Checkout fails", "500 errors", "HIGH", 3, **ACTOR))

    assert incident.severity == "high"
    assert [action for action, _, _ in harness.audited] == ["incident.created"]
    assert harness.ai_service.started == [("summary", 1)]

def test_create_incident_with_unknown_severity_saves_nothing():
    harness = Harness()

    with pytest.raises(InvalidSeverity):
        harness.run(harness.service.create_incident("Checkout fails", "500 errors", "urgent", 3, **ACTOR))
    assert harness.repository.incidents == {}

def test_add_update_to_missing_incident_saves_nothing():
    harness = Harness()

    with pytest.raises(IncidentNotFound, match="Incident 99 not found"):
        harness.run(harness.service.add_update(99, "Restarted", **ACTOR))
    assert harness.updates.texts == []

def test_update_status_sets_the_first_response_time_once():
    harness = Harness(build_incident())

    harness.run(harness.service.update_status(1, "in_progress", **ACTOR))
    first_response_at = harness.repository.incidents[1].first_response_at
    harness.run(harness.service.update_status(1, "in_progress", **ACTOR))

    assert first_response_at is not None
    assert harness.repository.incidents[1].first_response_at == first_response_at
    assert harness.audited == [("incident.status_changed", {"status": "open"}, {"status": "in_progress"})]

def test_update_status_that_skips_a_step_is_rejected():
    harness = Harness(build_incident())

    with pytest.raises(InvalidStatusTransition):
        harness.run(harness.service.update_status(1, "closed", **ACTOR))
    assert harness.repository.incidents[1].status == "open"

def test_accept_suggested_status_also_sets_the_first_response_time():
    harness = Harness(build_incident(ai_suggested_status="IN_PROGRESS"))

    assert harness.run(harness.service.accept_suggested_status(1, **ACTOR)).status == "in_progress"
    assert harness.repository.incidents[1].first_response_at is not None

def test_accept_suggested_severity_uses_the_suggestion():
    harness = Harness(build_incident(ai_suggested_severity="HIGH"))

    assert harness.run(harness.service.accept_suggested_severity(1, **ACTOR)).severity == "high"

def test_accept_suggested_severity_without_suggestion_is_rejected():
    harness = Harness(build_incident())

    with pytest.raises(InvalidSuggestedSeverity):
        harness.run(harness.service.accept_suggested_severity(1, **ACTOR))

def test_assign_incident_writes_history_for_every_change():
    harness = Harness(build_incident())

    for assignee_user_id in (4, 5, None):
        harness.run(harness.service.assign_incident(1, assignee_user_id, **ACTOR))

    assert harness.updates.texts == ["Assigned to User 4", "Reassigned to User 5", "Unassigned"]
    assert [action for action, _, _ in harness.audited] == [
        "incident.assigned",
        "incident.reassigned",
        "incident.unassigned",
    ]

def test_assign_incident_to_unknown_user_is_rejected():
    harness = Harness(build_incident())

    with pytest.raises(AssigneeNotFound):
        harness.run(harness.service.assign_incident(1, 99, **ACTOR))
    assert harness.repository.incidents[1].assignee_user_id is None

def test_list_incidents_limits_the_page_size_to_100():
    harness = Harness(build_incident())

    page = harness.run(harness.service.list_incidents(page=2, page_size=500))

    assert (page.page, page.page_size) == (2, 100)
    assert (harness.repository.list_arguments["limit"], harness.repository.list_arguments["offset"]) == (100, 100)

def test_list_incidents_by_sla_state_pages_after_the_filter():
    long_ago = datetime.now(timezone.utc) - timedelta(days=30)
    harness = Harness(
        build_incident(1, created_at=long_ago), build_incident(2), build_incident(3, created_at=long_ago)
    )

    page = harness.run(harness.service.list_incidents(sla_state="breached", page=2, page_size=1))

    assert [incident.id for incident in page.incidents] == [3]
    assert page.total_count == 2
    assert harness.repository.list_arguments["limit"] is None

def test_get_incident_with_ci_returns_the_incident_when_cmdb_is_down():
    harness = Harness(build_incident())

    incident, ci = harness.run(harness.service.get_incident_with_ci(1))

    assert (incident.id, ci) == (1, None)
