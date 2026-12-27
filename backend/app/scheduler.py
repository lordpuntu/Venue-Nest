"""APScheduler background worker for automatic booking expiry.

Uses a cross-process file lock so duplicate scheduler jobs do not run when Flask
is deployed with multiple workers.
"""
import atexit
import logging
import os
import tempfile

logger = logging.getLogger(__name__)
_lock_file_handle = None
_scheduler = None


def _acquire_scheduler_lock() -> bool:
    global _lock_file_handle
    lock_path = os.path.join(tempfile.gettempdir(), "venuenest_expiry_scheduler.lock")
    try:
        fh = open(lock_path, "a+")
        if os.name == "nt":
            import msvcrt

            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        _lock_file_handle = fh
        return True
    except OSError:
        return False


def start_expiry_scheduler(app) -> bool:
    """Start the background expiry scheduler once per host if enabled."""
    global _scheduler
    if not app.config.get("EXPIRY_SCHEDULER_ENABLED", True):
        return False
    if app.config.get("TESTING", False):
        return False
    if _scheduler is not None:
        return False

    if not _acquire_scheduler_lock():
        logger.info("Booking expiry scheduler lock held by another worker; skipping duplicate start.")
        return False

    try:
        from apscheduler.schedulers.background import BackgroundScheduler
    except ImportError:
        logger.warning("APScheduler is not installed. Run `pip install -r backend/requirements.txt`.")
        return False

    from app.services.expiry_service import expire_unpaid_bookings

    interval = max(10, int(app.config.get("EXPIRY_SCHEDULER_INTERVAL_SECONDS", 60)))

    def _job():
        with app.app_context():
            try:
                count = expire_unpaid_bookings()
                if count:
                    logger.info("Expired %d unpaid booking(s).", count)
            except Exception as exc:
                logger.exception("Error during automatic booking expiry job: %s", exc)

    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(_job, "interval", seconds=interval, id="venuenest_expire_unpaid_bookings", replace_existing=True)
    scheduler.start()
    _scheduler = scheduler
    atexit.register(lambda: scheduler.shutdown(wait=False))
    logger.info("Started booking expiry scheduler (interval=%ds).", interval)
    return True
