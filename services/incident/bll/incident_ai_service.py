import asyncio

class IncidentAiService:
    def __init__(self, database_context, incident_repository, incident_update_repository, language_model, get_ci):
        self._database_context = database_context
        self._incident_repository = incident_repository
        self._incident_update_repository = incident_update_repository
        self._language_model = language_model
        self._get_ci = get_ci

    async def store_summary_and_severity(self, incident):
        ci_context = await self._read_ci_context(incident.ci_id)
        summary = await asyncio.to_thread(
            self._language_model.generate_incident_summary, incident.title, incident.description, *ci_context
        )
        suggested_severity = await asyncio.to_thread(
            self._language_model.classify_incident_severity, incident.title, incident.description, *ci_context
        )

        async with self._database_context() as db:
            if suggested_severity:
                await self._incident_repository.update_incident_ai_suggested_severity(
                    db, incident.id, suggested_severity
                )
            if summary:
                await self._incident_repository.update_incident_ai_summary(db, incident.id, summary)
            else:
                await self._incident_repository.mark_incident_ai_summary_failed(db, incident.id)

    async def store_suggested_status(self, incident):
        ci_context = await self._read_ci_context(incident.ci_id)
        async with self._database_context() as db:
            updates = await self._incident_update_repository.get_updates_for_incident_from_db(db, incident.id)

        suggested_status = await asyncio.to_thread(
            self._language_model.classify_incident_status,
            incident.title,
            incident.description,
            [update.text for update in updates],
            *ci_context,
        )

        if suggested_status:
            async with self._database_context() as db:
                await self._incident_repository.update_incident_ai_suggested_status(db, incident.id, suggested_status)

    async def _read_ci_context(self, ci_id: int):
        ci = await self._get_ci(ci_id)
        return (ci.name, ci.environment, ci.owner_name) if ci else (None, None, None)
