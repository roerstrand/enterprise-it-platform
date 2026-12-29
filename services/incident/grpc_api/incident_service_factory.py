from shared.database.database import get_db_context
from shared.clients.audit_event_recorder import record_audit_event
from services.incident.ai import foundry_client
from services.incident.bll.incident_ai_service import IncidentAiService
from services.incident.bll.incident_service import IncidentService
from services.incident.clients.cmdb_lookup_client import get_affected_ci
from services.incident.clients.user_lookup_client import get_user_name
from services.incident.dal import incident_change_link_repository, incident_repository, incident_update_repository

def create_incident_ai_service() -> IncidentAiService:
    return IncidentAiService(
        get_db_context, incident_repository, incident_update_repository, foundry_client, get_affected_ci
    )

def create_incident_service() -> IncidentService:
    return IncidentService(
        get_db_context,
        incident_repository,
        incident_update_repository,
        incident_change_link_repository,
        create_incident_ai_service(),
        get_affected_ci,
        get_user_name,
        record_audit_event,
    )
