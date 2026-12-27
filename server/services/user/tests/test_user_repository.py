import asyncio

from services.user.dal.user_repository import get_all_users_from_db

class StatementRecorder:
    def __init__(self):
        self.statement = None

    async def execute(self, statement):
        self.statement = statement
        return self

    def scalars(self):
        return self

    def all(self):
        return []

def test_get_all_users_is_ordered_by_id():
    database = StatementRecorder()

    asyncio.run(get_all_users_from_db(database))

    assert str(database.statement).endswith("ORDER BY users.id")
