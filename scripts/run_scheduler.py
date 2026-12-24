"""Local/production foreground scheduler; supervise this process externally."""
import argparse
from pathlib import Path
import signal
import sys
import threading
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.scheduler import mark_worker_stopped, scheduler_tick


def main():
    parser = argparse.ArgumentParser(description="Run scheduled billing through the shared bounded engine.")
    parser.add_argument("--workspace", help="Limit the worker to one company; default scans all registered companies.")
    parser.add_argument("--interval-seconds", type=int, default=60)
    parser.add_argument("--max-batches", type=int, default=10)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--ticks", type=int, help="Stop after this many actual timer ticks (verification/supervised batch).")
    parser.add_argument("--subscription-id", type=uuid.UUID, help="Only with --once: verify one synthetic subscription.")
    args = parser.parse_args()
    if not 10 <= args.interval_seconds <= 86400 or not 1 <= args.max_batches <= 100:
        parser.error("Use 10–86400 seconds and 1–100 batches.")
    if args.subscription_id and not args.once:
        parser.error("A scoped verification requires --once.")
    if args.ticks is not None and args.ticks < 1:
        parser.error("--ticks must be positive.")
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    from app.services.workspaces import active_workspace_factories
    ticks, owned = 0, {}
    while not stop.is_set():
        failed = False
        try:
            jobs = active_workspace_factories(slug=args.workspace, legacy_only=bool(args.subscription_id and not args.workspace))
        except ValueError:
            parser.error("Company workspace not found.")
        except Exception:
            print("Workspace registry unavailable; check database readiness and migrations.", flush=True)
            if args.once:
                return 1
            stop.wait(args.interval_seconds)
            continue
        for slug, factory in jobs:
            if stop.is_set():
                break
            try:
                result = scheduler_tick(args.interval_seconds, args.max_batches, subscription_id=args.subscription_id,
                                        session_factory=factory)
                if result.get("last_run_id"):
                    owned[slug] = (result["last_run_id"], factory)
                failed |= result["state"] == "FAILED"
                print({"workspace": slug, **result}, flush=True)
            except Exception:
                failed = True
                print({"workspace": slug, "state": "FAILED", "safe_error_code": "WORKSPACE_TICK_FAILED"}, flush=True)
        ticks += 1
        if args.once or (args.ticks is not None and ticks >= args.ticks):
            for run_id, factory in owned.values():
                mark_worker_stopped(run_id, session_factory=factory)
            return int(failed)
        stop.wait(args.interval_seconds)
    for run_id, factory in owned.values():
        mark_worker_stopped(run_id, session_factory=factory)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
