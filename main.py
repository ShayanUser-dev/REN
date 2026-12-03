"""SHIVA HAIR COMPANY application entry point."""
from __future__ import annotations

import os

from shiva import config
from shiva.app import app


def main() -> None:
    port = int(os.environ.get("PORT", config.PORT))
    try:
        import uvicorn
    except ImportError:
        from shiva.devserver import run

        run(app, "0.0.0.0", port)
        return
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        proxy_headers=config.TRUST_PROXY_HEADERS,
        forwarded_allow_ips="*" if config.TRUST_PROXY_HEADERS else None,
        log_level=os.environ.get("LOG_LEVEL", "info").lower(),
    )


if __name__ == "__main__":
    main()
