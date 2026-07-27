import ast
from pathlib import Path

from app.db import Base

BACKEND_ROOT = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_ROOT / "alembic.ini"
MIGRATION_ENV = BACKEND_ROOT / "migrations" / "env.py"
BASELINE_REVISION = (
    BACKEND_ROOT / "migrations" / "versions" / "20260727_0001_baseline.py"
)


def test_declarative_base_is_importable_without_business_tables() -> None:
    assert Base.metadata.tables == {}


def test_alembic_reads_database_url_from_environment_without_credentials() -> None:
    ini_text = ALEMBIC_INI.read_text()
    env_text = MIGRATION_ENV.read_text()

    assert "postgresql://" not in ini_text
    assert "novel_plus_local" not in ini_text
    assert "DATABASE_URL" in env_text
    assert "set_main_option" in env_text


def test_baseline_revision_is_fixed_and_has_empty_upgrade_and_downgrade() -> None:
    revision_text = BASELINE_REVISION.read_text()
    module = ast.parse(revision_text)
    assignments = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in module.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
    }
    functions = {
        node.name: node for node in module.body if isinstance(node, ast.FunctionDef)
    }

    assert assignments["revision"] == "20260727_0001"
    assert assignments["down_revision"] is None
    assert set(functions) >= {"upgrade", "downgrade"}
    assert all(
        len(functions[name].body) == 1 and isinstance(functions[name].body[0], ast.Pass)
        for name in ("upgrade", "downgrade")
    )
