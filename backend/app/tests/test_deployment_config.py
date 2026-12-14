from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[3]

def test_render_blueprint_is_valid_yaml():
    config=yaml.safe_load((ROOT/"render.yaml").read_text())
    assert len(config["services"]) == 2
    assert {service["name"] for service in config["services"]} == {"pataplug-api","pataplug-web"}

def test_sql_migrations_have_real_line_endings_and_security_guards():
    migrations=sorted((ROOT/"supabase"/"migrations").glob("*.sql"))
    assert len(migrations) >= 9
    for migration in migrations:
        assert "\\n" not in migration.read_text(), f"Literal escaped newline in {migration.name}"
    hardening=(ROOT/"supabase/migrations/202612140007_security_hardening.sql").read_text()
    assert "guard_profile_role" in hardening
    assert "guard_payment_state" in hardening
    assert "payments_owner_read" in hardening
