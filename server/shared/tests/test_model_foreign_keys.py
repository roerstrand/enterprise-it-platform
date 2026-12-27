import os
import subprocess
import sys

import pytest

RESOLVE_FOREIGN_KEYS = """
import importlib, sys
from shared.database.base import Base
importlib.import_module(sys.argv[1])
for table in Base.metadata.tables.values():
    for foreign_key in table.foreign_keys:
        foreign_key.column
"""

@pytest.mark.parametrize(
    "server_module",
    [
        "services.user.grpc_api.user_server",
        "services.cmdb.grpc_api.cmdb_server",
        "services.incident.grpc_api.incident_server",
        "services.audit.grpc_api.audit_server",
    ],
)
def test_server_loads_every_table_its_foreign_keys_point_to(server_module):
    environment = os.environ | {"DATABASE_URL": "postgresql+asyncpg://user:password@localhost/test", "PYTHONPATH": "."}

    result = subprocess.run(
        [sys.executable, "-c", RESOLVE_FOREIGN_KEYS, server_module], env=environment, capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
