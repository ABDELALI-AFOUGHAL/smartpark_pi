from __future__ import annotations

import logging
import os


LOG = logging.getLogger("smartpark.perf")


def apply_tuning(opencv_threads: int, cpu_affinity: str) -> None:
    if opencv_threads > 0:
        try:
            import cv2
        except ImportError:
            LOG.warning("OpenCV not available for thread tuning")
        else:
            cv2.setNumThreads(opencv_threads)
            LOG.info("OpenCV threads set to %s", opencv_threads)

    if cpu_affinity:
        try:
            cpus = {int(cpu.strip()) for cpu in cpu_affinity.split(",") if cpu.strip()}
            os.sched_setaffinity(0, cpus)
            LOG.info("CPU affinity set to %s", sorted(cpus))
        except (ValueError, OSError) as exc:
            LOG.warning("CPU affinity not applied: %s", exc)
