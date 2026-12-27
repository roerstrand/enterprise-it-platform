DEFAULT_EVENT_LIMIT = 200

class AuditService:
    def __init__(self, database_context, audit_repository):
        self._database_context = database_context
        self._audit_repository = audit_repository

    async def record_audit_event(
        self,
        actor_user_id: int | None,
        actor_email: str | None,
        action: str,
        entity_type: str,
        entity_id: str,
        before_json: str | None,
        after_json: str | None,
    ):
        async with self._database_context() as db:
            await self._audit_repository.create_audit_event_in_db(
                db,
                actor_user_id=actor_user_id,
                actor_email=actor_email,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                before_json=before_json,
                after_json=after_json,
            )

    async def list_audit_events(
        self,
        entity_type: str | None = None,
        entity_id: str | None = None,
        action: str | None = None,
        limit: int | None = None,
    ):
        async with self._database_context() as db:
            return await self._audit_repository.list_audit_events_from_db(
                db,
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                limit=limit or DEFAULT_EVENT_LIMIT,
            )
