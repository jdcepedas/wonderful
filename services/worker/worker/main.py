import argparse
import asyncio
import logging
import os
import sys

from worker.ingest import run_ingest

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MariaCare bulk ingest worker.")
    parser.add_argument("--dry-run", action="store_true", help="Parse only; no DB writes.")
    parser.add_argument("--limit", type=int, default=None, help="Max rows to load (testing).")
    parser.add_argument(
        "--truncate",
        action="store_true",
        help="DELETE all providers before loading (full refresh).",
    )
    parser.add_argument(
        "--dump-path",
        default=os.environ.get("MARIACARE_DUMP_PATH"),
        help="Path to JSON array file (default MARIACARE_DUMP_PATH).",
    )
    parser.add_argument(
        "--dump-url",
        default=os.environ.get("MARIACARE_DUMP_URL"),
        help="URL to JSON array (default MARIACARE_DUMP_URL).",
    )
    args = parser.parse_args(argv)

    if not args.dump_path and not args.dump_url:
        log.error("Provide --dump-path / MARIACARE_DUMP_PATH or --dump-url / MARIACARE_DUMP_URL")
        return 1

    dsn = os.environ.get("DATABASE_URL")
    if not args.dry_run and not dsn:
        log.error("DATABASE_URL is required unless --dry-run")
        return 1

    model = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    async def _go() -> int:
        return await run_ingest(
            dsn or "",
            dump_path=args.dump_path,
            dump_url=args.dump_url,
            dry_run=args.dry_run,
            limit=args.limit,
            truncate=args.truncate,
            embedding_model=model,
        )

    try:
        n = asyncio.run(_go())
    except Exception:
        log.exception("Ingest failed")
        return 1

    log.info("Ingest finished (%s rows)", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
