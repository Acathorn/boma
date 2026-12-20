"""Entry point for every Boma container: python -m boma <serve NAME|ctl ...|probe|demo-agent|idle>."""

from __future__ import annotations

import logging
import os
import signal
import sys


def _env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        sys.exit(f"missing environment variable {name}")
    return value


def build_service(name: str):
    from .auth import Registry, read_token

    registry = Registry.from_file(_env("BOMA_REGISTRY_FILE", "/run/secrets/registry"))
    data_dir = _env("BOMA_DATA_DIR", "/data")
    if name == "logsvc":
        from .logsvc import EventLog, build_app
        return build_app(EventLog(os.path.join(data_dir, "events.jsonl")), registry)

    from .logsvc import LogClient
    log = LogClient(_env("BOMA_LOG_URL", "http://logsvc:8080"),
                    read_token(_env("BOMA_TOKEN_FILE", f"/run/secrets/token_{name}")))
    if name in ("whatsapp", "gmail"):
        from .services.messaging import build_app
        return build_app(name, data_dir, registry, log)
    if name == "sheets":
        from .services.sheets import build_app, load_schema
        return build_app(data_dir, load_schema(_env("BOMA_SHEETS_SCHEMA", "/app/config/sheets.yaml")), registry, log)
    if name == "approvals":
        from .services.approvals import build_app
        return build_app(data_dir, registry, log)
    if name == "proxy":
        from .proxy import build_app
        return build_app(registry, log, _env("BOMA_UPSTREAM_URL", "https://api.anthropic.com"),
                         os.environ.get("BOMA_API_KEY_FILE"), _env("BOMA_PROXY_MODE", "off"))
    sys.exit(f"unknown service {name!r}")


def main(argv: list[str]) -> int:
    logging.basicConfig(level=os.environ.get("BOMA_LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    if not argv:
        sys.exit("usage: python -m boma <serve NAME | ctl ... | probe | demo-agent | idle>")
    cmd, rest = argv[0], argv[1:]
    if cmd == "serve" and len(rest) == 1:
        app = build_service(rest[0])
        server = app.make_server(_env("BOMA_HOST", "0.0.0.0"), int(_env("BOMA_PORT", "8080")))
        logging.getLogger("boma").info("%s listening on %s", rest[0], server.server_address)
        server.serve_forever()
        return 0
    if cmd == "ctl":
        from .ctl.cli import main as ctl_main
        return ctl_main(rest)
    if cmd == "probe":
        from .probe import main as probe_main
        return probe_main(skip_egress="--skip-egress" in rest)
    if cmd == "demo-agent":
        from .demo_agent import DemoAgent
        DemoAgent.from_env().run_forever()
        return 0
    if cmd == "idle":  # ctl container: waits for `docker compose exec`
        signal.pause()
        return 0
    sys.exit(f"unknown command {cmd!r}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
