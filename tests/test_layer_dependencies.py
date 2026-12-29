import ast
from pathlib import Path

import pytest

SERVER_FOLDER = Path(__file__).parents[1]
SERVICES = ["audit", "cmdb", "incident", "user"]


def find_imports(folder):
    files = [file for file in (SERVER_FOLDER / folder).rglob("*.py") if "tests" not in file.parts]
    assert files, f"No Python files in {folder}"
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                yield from ((file.name, alias.name) for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                yield file.name, node.module
                yield from ((file.name, f"{node.module}.{alias.name}") for alias in node.names)


def find_forbidden_imports(folder, forbidden_packages):
    return [
        (file, module)
        for file, module in find_imports(folder)
        if any(module == package or module.startswith(f"{package}.") for package in forbidden_packages)
    ]


@pytest.mark.parametrize("service", SERVICES)
def test_business_layer_uses_neither_grpc_nor_sql(service):
    forbidden_packages = ["grpc", "sqlalchemy", "shared.protos", "shared.database", f"services.{service}.grpc_api"]

    assert find_forbidden_imports(f"services/{service}/bll", forbidden_packages) == []


@pytest.mark.parametrize("service", SERVICES)
def test_data_layer_does_not_use_the_layers_above(service):
    forbidden_packages = ["grpc", "shared.protos", f"services.{service}.grpc_api", f"services.{service}.bll"]

    assert find_forbidden_imports(f"services/{service}/dal", forbidden_packages) == []


@pytest.mark.parametrize("service", SERVICES)
def test_service_does_not_import_the_gateway_or_another_service(service):
    other_services = [f"services.{other}" for other in SERVICES if other != service]

    assert find_forbidden_imports(f"services/{service}", ["gateway", *other_services]) == []


def test_gateway_does_not_import_services_or_the_database():
    assert find_forbidden_imports("gateway", ["services", "shared.database", "sqlalchemy"]) == []


def test_shared_code_does_not_import_the_gateway():
    assert find_forbidden_imports("shared", ["gateway"]) == []
