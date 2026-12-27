from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from services.incident.dal.models.incident_update_model import IncidentUpdateModel

async def create_incident_update_in_db(db: AsyncSession, incident_id: int, text: str, author_user_id: int | None = None):
    update = IncidentUpdateModel(incident_id=incident_id, text=text, author_user_id=author_user_id)
    db.add(update)
    await db.commit()
    return update

async def get_updates_for_incident_from_db(db: AsyncSession, incident_id: int):
    result = await db.execute(
        select(IncidentUpdateModel).where(IncidentUpdateModel.incident_id == incident_id).order_by(IncidentUpdateModel.id)
    )
    return result.scalars().all()

