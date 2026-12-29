import asyncio

from shared.database.database import get_db_context
from services.incident.dal.incident_repository import get_all_incidents_from_db
from services.incident.grpc_api.incident_service_factory import create_incident_ai_service

# Engangsscript: CreateIncident triggar AI-jobbet bara vid skapandet, ingen retroaktiv
# koersling finns. Det haer kor samma logik (IncidentAiService.store_summary_and_severity) mot alla
# incidenter som aldrig fick en lyckad summary (status "pending" fran start, eller
# "failed" fran tidigare forsok innan Foundry Local var uppe).

async def main():
    async with get_db_context() as db:
        incidents = await get_all_incidents_from_db(db)

    targets = [i for i in incidents if i.ai_summary_status != "ready"]
    print(f"{len(targets)} av {len(incidents)} incidenter saknar en lyckad AI-summary.")

    incident_ai_service = create_incident_ai_service()
    for incident in targets:
        print(f"  #{incident.id} '{incident.title}' (status: {incident.ai_summary_status}) ...", end=" ")
        await incident_ai_service.store_summary_and_severity(incident)
        print("klart")

    print("Backfill klar.")

if __name__ == "__main__":
    asyncio.run(main())
