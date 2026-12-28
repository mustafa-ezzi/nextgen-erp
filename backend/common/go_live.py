"""Production readiness checks for Phase 10 go-live."""

from django.conf import settings

from projects.r2 import r2_configured

AUTOMATED_TESTS_LABEL = "common.test_go_live_flows"
AUTOMATED_TESTS_COMMAND = f"python manage.py test {AUTOMATED_TESTS_LABEL}"


def _status_counts(checks):
    summary = {"pass": 0, "warn": 0, "fail": 0}
    for row in checks:
        key = row.get("status") or "warn"
        if key in summary:
            summary[key] += 1
    return summary


def build_readiness_report():
    checks = []

    def add(check_id, label, status, detail=""):
        checks.append(
            {
                "id": check_id,
                "label": label,
                "status": status,
                "detail": detail or "",
            }
        )

    if settings.DEBUG:
        add(
            "debug",
            "DEBUG disabled in production",
            "warn",
            "DEBUG is on. Set DEBUG=false on Railway before go-live.",
        )
    else:
        add("debug", "DEBUG disabled in production", "pass")

    secret = (getattr(settings, "SECRET_KEY", None) or "").strip()
    if not secret:
        add("secret_key", "SECRET_KEY is set", "fail", "SECRET_KEY is empty.")
    elif "insecure" in secret.lower() and not settings.DEBUG:
        add(
            "secret_key",
            "SECRET_KEY is set",
            "fail",
            "Replace the dev-only SECRET_KEY before production.",
        )
    else:
        add("secret_key", "SECRET_KEY is set", "pass")

    hosts = list(getattr(settings, "ALLOWED_HOSTS", None) or [])
    if not hosts:
        add("allowed_hosts", "ALLOWED_HOSTS configured", "fail", "No hosts configured.")
    elif hosts == ["*"] and not settings.DEBUG:
        add(
            "allowed_hosts",
            "ALLOWED_HOSTS configured",
            "warn",
            "Wildcard hosts work but listing Railway domains is safer.",
        )
    else:
        add("allowed_hosts", "ALLOWED_HOSTS configured", "pass", ", ".join(hosts[:5]))

    engine = settings.DATABASES.get("default", {}).get("ENGINE", "")
    if "sqlite" in engine:
        add(
            "database",
            "PostgreSQL database",
            "warn",
            "SQLite is fine for local dev; use Railway Postgres in production.",
        )
    elif "postgresql" in engine:
        add("database", "PostgreSQL database", "pass")
    else:
        add("database", "Database engine", "warn", engine or "unknown")

    cors = list(getattr(settings, "CORS_ALLOWED_ORIGINS", None) or [])
    if cors:
        add("cors", "CORS origins", "pass", f"{len(cors)} origin(s) configured")
    else:
        add(
            "cors",
            "CORS origins",
            "warn",
            "Set CORS_ALLOWED_ORIGINS to your frontend URL.",
        )

    if r2_configured():
        add("r2", "Project site photos (Cloudflare R2)", "pass")
    else:
        add(
            "r2",
            "Project site photos (Cloudflare R2)",
            "warn",
            "Set R2_ACCOUNT_ID, keys, bucket, and R2_PUBLIC_URL for live photo upload.",
        )

    portal_sms = (getattr(settings, "PORTAL_SMS_WEBHOOK_URL", None) or "").strip()
    if portal_sms:
        add("portal_sms", "Client portal SMS OTP", "pass")
    else:
        add(
            "portal_sms",
            "Client portal SMS OTP",
            "warn",
            "Optional. Without PORTAL_SMS_WEBHOOK_URL, OTP is only logged when DEBUG=true.",
        )

    add(
        "https",
        "Serve app over HTTPS",
        "pass" if not settings.DEBUG else "warn",
        "Confirm Railway/custom domain uses TLS in production.",
    )

    flows = [
        {
            "id": "flow_1",
            "title": "Project → purchase → GRN → issue → costing",
            "automated_test": f"{AUTOMATED_TESTS_LABEL}.GoLiveFlow1Tests",
        },
        {
            "id": "flow_2",
            "title": "Enquiry → quotation → order → project → client portal",
            "automated_test": f"{AUTOMATED_TESTS_LABEL}.GoLiveFlow2Tests",
        },
        {
            "id": "flow_3",
            "title": "Payment request → approval → voucher → reports",
            "automated_test": f"{AUTOMATED_TESTS_LABEL}.GoLiveFlow3Tests",
        },
    ]

    return {
        "checks": checks,
        "summary": _status_counts(checks),
        "flows": flows,
        "automated_tests_command": AUTOMATED_TESTS_COMMAND,
    }