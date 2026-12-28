from django.core.management.base import BaseCommand

from common.go_live import AUTOMATED_TESTS_COMMAND, build_readiness_report


class Command(BaseCommand):
    help = "Print NextGen ERP go-live readiness checks (Phase 10)."

    def handle(self, *args, **options):
        report = build_readiness_report()
        summary = report["summary"]
        self.stdout.write("NextGen ERP — go-live readiness")
        self.stdout.write(
            f"Checks: {summary['pass']} pass, {summary['warn']} warn, {summary['fail']} fail"
        )
        self.stdout.write("")
        for row in report["checks"]:
            icon = {"pass": "OK", "warn": "WARN", "fail": "FAIL"}.get(row["status"], "?")
            line = f"[{icon}] {row['label']}"
            if row.get("detail"):
                line = f"{line} — {row['detail']}"
            self.stdout.write(line)
        self.stdout.write("")
        self.stdout.write("Automated UAT flows:")
        for flow in report["flows"]:
            self.stdout.write(f"  - {flow['title']}")
        self.stdout.write("")
        self.stdout.write(f"Run: {AUTOMATED_TESTS_COMMAND}")
        if summary.get("fail"):
            raise SystemExit(1)