from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.base import Base

class ConfigurationItemModel(Base):
    __tablename__ = "configuration_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    ci_type: Mapped[str]
    environment: Mapped[str]
    owner_team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    owner_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))


