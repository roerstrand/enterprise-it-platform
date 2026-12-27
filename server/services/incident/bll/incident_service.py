import asyncio
from datetime import datetime

from services.incident.bll.dtos.incident_dtos import AffectedCiDto, IncidentDto, IncidentPageDto
from services.incident.bll.incident_errors import IncidentNotFound, InvalidSuggestedSeverity
from services.incident.bll.incident_lifecycle import InvalidSeverity, validate_severity, validate_transition
from services.incident.bll.sla import compute_sla_timestamps

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 100

class IncidentService:
    def __init__(
        self,
        database_context,
        incident_repository,
        incident_update_repository,
        incident_change_link_repository,
        incident_ai_service,
        get_affected_ci,
        get_user_name,
        record_audit_event,
    ):
        self._database_context = database_context
        self._incident_repository = incident_repository
        self._incident_update_repository = incident_update_repository
        self._incident_change_link_repository = incident_change_link_repository
        self._incident_ai_service = incident_ai_service
        self._get_affected_ci = get_affected_ci
        self._get_user_name = get_user_name
        self._record_audit_event = record_audit_event
        self._background_tasks: set[asyncio.Task] = set()

    async def create_incident(
        self,
        title: str,
        description: str,
        severity: str,
        ci_id: int,
        actor_user_id: int | None,
        actor_email: str | None,
    ) -> IncidentDto:
        severity = validate_severity(severity)
        async with self._database_context() as db:
            incident = IncidentDto.from_model(
                await self._incident_repository.create_incident_in_db(db, title, description, severity, ci_id)
            )

        await self._record_audit_event(
            actor_user_id,
            actor_email,
            "incident.created",
            "incident",
            incident.id,
            before=None,
            after={
                "title": incident.title,
                "severity": incident.severity,
                "ci_id": incident.ci_id,
                "status": incident.status,
            },
        )
        self._run_in_background(self._incident_ai_service.store_summary_and_severity(incident))
        return incident

    async def get_incident(self, incident_id: int) -> IncidentDto:
        async with self._database_context() as db:
            return IncidentDto.from_model(await self._load_incident(db, incident_id))

    async def get_incident_with_ci(self, incident_id: int) -> tuple[IncidentDto, AffectedCiDto | None]:
        incident = await self.get_incident(incident_id)
        return incident, await self._get_affected_ci(incident.ci_id)

    async def list_incidents(
        self,
        status: str | None = None,
        severity: str | None = None,
        assignee_user_id: int | None = None,
        unassigned_only: bool = False,
        ci_id: int | None = None,
        search: str | None = None,
        created_after: datetime | None = None,
        created_before: datetime | None = None,
        sla_state: str | None = None,
        sort_by: str | None = None,
        sort_dir: str | None = None,
        page: int = 1,
        page_size: int = 0,
    ) -> IncidentPageDto:
        page = page if page > 0 else 1
        page_size = min(page_size, MAX_PAGE_SIZE) if page_size > 0 else DEFAULT_PAGE_SIZE
        offset = (page - 1) * page_size

        async with self._database_context() as db:
            models, total_count = await self._incident_repository.list_incidents_filtered_from_db(
                db,
                status=status,
                severity=severity,
                assignee_user_id=assignee_user_id,
                unassigned_only=unassigned_only,
                ci_id=ci_id,
                search=search,
                created_after=created_after,
                created_before=created_before,
                sort_by=sort_by or "created_at",
                sort_dir=sort_dir or "desc",
                limit=None if sla_state else page_size,
                offset=0 if sla_state else offset,
            )
            incidents = [IncidentDto.from_model(model) for model in models]

        if sla_state:
            matching = [incident for incident in incidents if incident.sla["state"] == sla_state]
            total_count = len(matching)
            incidents = matching[offset : offset + page_size]
        return IncidentPageDto(incidents, total_count, page, page_size)

    async def add_update(
        self, incident_id: int, text: str, actor_user_id: int | None, actor_email: str | None
    ) -> IncidentDto:
        async with self._database_context() as db:
            model = await self._load_incident(db, incident_id)
            await self._incident_update_repository.create_incident_update_in_db(db, incident_id, text, actor_user_id)
            incident = IncidentDto.from_model(model)

        await self._record_audit_event(
            actor_user_id,
            actor_email,
            "incident.update_added",
            "incident",
            incident.id,
            before=None,
            after={"text": text},
        )
        self._run_in_background(self._incident_ai_service.store_suggested_status(incident))
        return incident

    async def list_updates(self, incident_id: int):
        async with self._database_context() as db:
            return await self._incident_update_repository.get_updates_for_incident_from_db(db, incident_id)

    async def update_incident(
        self,
        incident_id: int,
        title: str,
        description: str,
        severity: str,
        ci_id: int,
        actor_user_id: int | None,
        actor_email: str | None,
    ) -> IncidentDto:
        severity = validate_severity(severity)
        async with self._database_context() as db:
            before = self._content_snapshot(await self._load_incident(db, incident_id))
            incident = self._to_dto(
                await self._incident_repository.update_incident_in_db(
                    db, incident_id, title, description, severity, ci_id
                ),
                incident_id,
            )

        await self._record_audit_event(
            actor_user_id,
            actor_email,
            "incident.updated",
            "incident",
            incident.id,
            before=before,
            after=self._content_snapshot(incident),
        )
        return incident

    async def update_status(
        self, incident_id: int, status: str, actor_user_id: int | None, actor_email: str | None
    ) -> IncidentDto:
        async with self._database_context() as db:
            model = await self._load_incident(db, incident_id)
            before_status, incident = await self._save_status(db, model, status)
        return await self._record_change("status", before_status, incident, actor_user_id, actor_email)

    async def accept_suggested_status(
        self, incident_id: int, actor_user_id: int | None, actor_email: str | None
    ) -> IncidentDto:
        async with self._database_context() as db:
            model = await self._load_incident(db, incident_id)
            before_status, incident = await self._save_status(db, model, (model.ai_suggested_status or "").lower())
        return await self._record_change("status", before_status, incident, actor_user_id, actor_email)

    async def update_severity(
        self, incident_id: int, severity: str, actor_user_id: int | None, actor_email: str | None
    ) -> IncidentDto:
        severity = validate_severity(severity)
        async with self._database_context() as db:
            model = await self._load_incident(db, incident_id)
            before_severity, incident = await self._save_severity(db, model, severity)
        return await self._record_change("severity", before_severity, incident, actor_user_id, actor_email)

    async def accept_suggested_severity(
        self, incident_id: int, actor_user_id: int | None, actor_email: str | None
    ) -> IncidentDto:
        async with self._database_context() as db:
            model = await self._load_incident(db, incident_id)
            try:
                severity = validate_severity(model.ai_suggested_severity or "")
            except InvalidSeverity as error:
                raise InvalidSuggestedSeverity(str(error))
            before_severity, incident = await self._save_severity(db, model, severity)
        return await self._record_change("severity", before_severity, incident, actor_user_id, actor_email)

    async def assign_incident(
        self,
        incident_id: int,
        assignee_user_id: int | None,
        actor_user_id: int | None,
        actor_email: str | None,
    ) -> IncidentDto:
        assignee_name = None if assignee_user_id is None else await self._get_user_name(assignee_user_id)

        async with self._database_context() as db:
            before_assignee = (await self._load_incident(db, incident_id)).assignee_user_id
            model = await self._incident_repository.update_incident_assignee_in_db(db, incident_id, assignee_user_id)
            incident = self._to_dto(model, incident_id)

            if assignee_user_id is None:
                action, note = "incident.unassigned", "Unassigned"
            elif before_assignee is None:
                action, note = "incident.assigned", f"Assigned to {assignee_name}"
            else:
                action, note = "incident.reassigned", f"Reassigned to {assignee_name}"
            await self._incident_update_repository.create_incident_update_in_db(db, incident_id, note, actor_user_id)

        if before_assignee != assignee_user_id:
            await self._record_audit_event(
                actor_user_id,
                actor_email,
                action,
                "incident",
                incident.id,
                before={"assignee_user_id": before_assignee},
                after={"assignee_user_id": assignee_user_id},
            )
        return incident

    async def link_change(
        self, incident_id: int, change_id: int, actor_user_id: int | None, actor_email: str | None
    ):
        async with self._database_context() as db:
            await self._load_incident(db, incident_id)
            created = await self._incident_change_link_repository.link_change_in_db(
                db, incident_id, change_id, actor_user_id
            )

        if created:
            await self._record_audit_event(
                actor_user_id,
                actor_email,
                "incident.change_linked",
                "incident",
                incident_id,
                before=None,
                after={"change_id": change_id},
            )

    async def unlink_change(
        self, incident_id: int, change_id: int, actor_user_id: int | None, actor_email: str | None
    ):
        async with self._database_context() as db:
            removed = await self._incident_change_link_repository.unlink_change_in_db(db, incident_id, change_id)

        if removed:
            await self._record_audit_event(
                actor_user_id,
                actor_email,
                "incident.change_unlinked",
                "incident",
                incident_id,
                before={"change_id": change_id},
                after=None,
            )

    async def list_change_ids(self, incident_id: int) -> list[int]:
        async with self._database_context() as db:
            return await self._incident_change_link_repository.get_change_ids_for_incident(db, incident_id)

    async def list_incident_ids_for_change(self, change_id: int) -> list[int]:
        async with self._database_context() as db:
            return await self._incident_change_link_repository.get_incident_ids_for_change(db, change_id)

    async def delete_incident(self, incident_id: int, actor_user_id: int | None, actor_email: str | None):
        async with self._database_context() as db:
            incident = await self._load_incident(db, incident_id)
            before = {"title": incident.title, "status": incident.status, "severity": incident.severity}
            if not await self._incident_repository.delete_incident_from_db(db, incident_id):
                raise IncidentNotFound(incident_id)

        await self._record_audit_event(
            actor_user_id, actor_email, "incident.deleted", "incident", incident_id, before=before, after=None
        )

    async def _load_incident(self, db, incident_id: int):
        incident = await self._incident_repository.get_incident_by_id_from_db(db, incident_id)
        if not incident:
            raise IncidentNotFound(incident_id)
        return incident

    async def _save_status(self, db, model, requested_status: str) -> tuple[str, IncidentDto]:
        before_status = model.status
        status = validate_transition(before_status, requested_status)
        first_response_at, resolved_at = compute_sla_timestamps(status, model.first_response_at, model.resolved_at)
        saved = await self._incident_repository.update_incident_status_in_db(
            db, model.id, status, first_response_at, resolved_at
        )
        return before_status, self._to_dto(saved, model.id)

    async def _save_severity(self, db, model, severity: str) -> tuple[str, IncidentDto]:
        before_severity = model.severity
        saved = await self._incident_repository.update_incident_severity_in_db(db, model.id, severity)
        return before_severity, self._to_dto(saved, model.id)

    async def _record_change(
        self, field: str, before_value: str, incident: IncidentDto, actor_user_id: int | None, actor_email: str | None
    ) -> IncidentDto:
        after_value = getattr(incident, field)
        if after_value != before_value:
            await self._record_audit_event(
                actor_user_id,
                actor_email,
                f"incident.{field}_changed",
                "incident",
                incident.id,
                before={field: before_value},
                after={field: after_value},
            )
        return incident

    def _run_in_background(self, work):
        task = asyncio.create_task(work)
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    @staticmethod
    def _to_dto(model, incident_id: int) -> IncidentDto:
        if not model:
            raise IncidentNotFound(incident_id)
        return IncidentDto.from_model(model)

    @staticmethod
    def _content_snapshot(incident) -> dict:
        return {
            "title": incident.title,
            "description": incident.description,
            "severity": incident.severity,
            "ci_id": incident.ci_id,
        }
