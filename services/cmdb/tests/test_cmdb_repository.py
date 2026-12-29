import asyncio
from unittest.mock import AsyncMock, MagicMock

from services.cmdb.dal.models.ci_model import ConfigurationItemModel
from services.cmdb.dal.cmdb_repository import update_ci_in_db


def test_update_ci_keeps_owner():
    ci = ConfigurationItemModel(
        id=1, name="web-01", ci_type="server", environment="staging", owner_team_id=3, owner_user_id=1
    )
    query_result = MagicMock()
    query_result.scalars.return_value.first.return_value = ci
    db = AsyncMock()
    db.execute.return_value = query_result

    asyncio.run(update_ci_in_db(db, 1, "web-02", "server", "production"))

    assert (ci.name, ci.environment) == ("web-02", "production")
    assert (ci.owner_team_id, ci.owner_user_id) == (3, 1)
