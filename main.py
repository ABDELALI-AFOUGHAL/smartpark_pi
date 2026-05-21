from __future__ import annotations

import logging
import threading
import time

from smartpark_pi.config import load_config
from smartpark_pi.db.repository import ParkingRepository
from smartpark_pi.logging_setup import setup_logging
from smartpark_pi.runtime.orchestrator import Orchestrator
from smartpark_pi.supervision.app import create_app
from smartpark_pi.utils.perf import apply_tuning


LOG = logging.getLogger("smartpark")


def main() -> None:
    config = load_config()
    setup_logging(config.log_level)
    apply_tuning(config.opencv_threads, config.cpu_affinity)

    repo = ParkingRepository(config.db_path)
    repo.initialize()

    orchestrator = Orchestrator(config, repo)
    orchestrator.start()

    app = create_app(repo, config)
    thread = threading.Thread(
        target=app.run,
        kwargs={"host": config.dashboard_host, "port": config.dashboard_port},
        daemon=True,
    )
    thread.start()

    LOG.info("SmartPark-Pi started. Dashboard on %s:%s", config.dashboard_host, config.dashboard_port)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        LOG.info("Shutting down")
        orchestrator.stop()


if __name__ == "__main__":
    main()
