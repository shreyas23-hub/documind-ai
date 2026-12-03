#!/usr/bin/env python3
"""Validate required deployment env files without printing secret values."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

def read_env(path: Path) -> dict[str, str]:
    values = {}
    if not path.exists():
        raise ValueError(f"Missing file: {path.relative_to(ROOT)}")
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values

def main() -> int:
    try:
        compose = read_env(ROOT / ".env.production")
        backend = read_env(ROOT / "backend" / ".env.production")
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    required = {
        "compose": (compose, ["APP_DOMAIN", "NEXT_PUBLIC_SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_ANON_KEY", "NEXT_PUBLIC_API_BASE_URL"]),
        "backend": (backend, ["APP_ENV", "CORS_ORIGINS", "TRUSTED_HOSTS", "DATABASE_URL", "SUPABASE_URL", "SUPABASE_JWKS_URL", "SUPABASE_JWT_ISSUER", "SUPABASE_ANON_KEY", "DOCUMENT_TEXT_ENCRYPTION_KEY"]),
    }
    failures = []
    for label, (values, keys) in required.items():
        for key in keys:
            value = values.get(key, "")
            if not value or any(marker in value for marker in ("YOUR_", "example.com", "GENERATE_A_", "PASSWORD", "DB_HOST")):
                failures.append(f"{label}: {key} is missing or still a placeholder")
    if backend.get("APP_ENV") != "production":
        failures.append("backend: APP_ENV must be production")
    if compose.get("NEXT_PUBLIC_API_BASE_URL", "").startswith("http://"):
        failures.append("compose: NEXT_PUBLIC_API_BASE_URL must use HTTPS")
    if compose.get("APP_DOMAIN") and compose.get("APP_DOMAIN") not in backend.get("TRUSTED_HOSTS", "").split(","):
        failures.append("backend: TRUSTED_HOSTS must include APP_DOMAIN")
    if failures:
        print("Production environment check failed:")
        for item in failures:
            print(f"- {item}")
        return 1
    print("Production environment files passed basic placeholder checks.")
    print("This does not validate credentials, connectivity, permissions, backups or security.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
