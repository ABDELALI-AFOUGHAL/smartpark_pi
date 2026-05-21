from __future__ import annotations

import logging
import threading
import time
from datetime import datetime
from typing import Optional

from smartpark_pi.acquisition.base import Frame
from smartpark_pi.acquisition.frame_buffer import FrameBuffer
from smartpark_pi.acquisition.frame_selector import select_best_frame
from smartpark_pi.acquisition.picamera2_source import PiCamera2Source
from smartpark_pi.acquisition.rtsp_source import RTSPSource
from smartpark_pi.acquisition.trigger import GPIOTrigger, MockTrigger, Trigger
from smartpark_pi.alpr.detector import PlateDetector
from smartpark_pi.alpr.ocr import PlateOCR
from smartpark_pi.alpr.pipeline import ALPRPipeline, AlprResult
from smartpark_pi.config import AppConfig
from smartpark_pi.control.barrier import BarrierController
from smartpark_pi.control.buzzer import Buzzer
from smartpark_pi.control.display import MatrixDisplay
from smartpark_pi.control.leds import LedController
from smartpark_pi.datasets.cnrpark import CNRParkDataset, DatasetPlayback
from smartpark_pi.db.repository import ParkingRepository
from smartpark_pi.occupancy.occupancy import OccupancyEstimator


LOG = logging.getLogger("smartpark.runtime")


class Orchestrator:
    def __init__(self, config: AppConfig, repo: ParkingRepository) -> None:
        self._config = config
        self._repo = repo
        self._running = False
        self._threads: list[threading.Thread] = []

        self._entry_source = (
            PiCamera2Source(config.entry_camera_id, "entry") if config.enable_cameras else None
        )
        self._exit_source = (
            PiCamera2Source(config.exit_camera_id, "exit") if config.enable_cameras else None
        )

        self._entry_trigger: Trigger = MockTrigger()
        self._exit_trigger: Trigger = MockTrigger()

        self._entry_barrier: Optional[BarrierController] = None
        self._exit_barrier: Optional[BarrierController] = None
        self._entry_led: Optional[LedController] = None
        self._exit_led: Optional[LedController] = None
        self._buzzer: Optional[Buzzer] = None
        self._display: Optional[MatrixDisplay] = None

        self._alpr: Optional[ALPRPipeline] = None
        self._alpr_failed = False
        self._occupancy: Optional[OccupancyEstimator] = None
        self._occupancy_failed = False
        self._dataset: Optional[DatasetPlayback] = None
        self._dataset_failed = False
        self._dataset_spot_ids: tuple[str, ...] = ()

        self._available_spots = 0

        self._rtsp_buffers = [
            FrameBuffer(config.buffer_maxlen),
            FrameBuffer(config.buffer_maxlen),
        ]
        self._rtsp_sources = [
            RTSPSource(
                config.rtsp_cam_1,
                "rtsp_1",
                self._rtsp_buffers[0],
                fps=config.rtsp_fps,
                backend=config.rtsp_backend,
                buffer_size=config.rtsp_buffer_size,
            ),
            RTSPSource(
                config.rtsp_cam_2,
                "rtsp_2",
                self._rtsp_buffers[1],
                fps=config.rtsp_fps,
                backend=config.rtsp_backend,
                buffer_size=config.rtsp_buffer_size,
            ),
        ]

    def start(self) -> None:
        if self._running:
            return
        self._running = True

        self._setup_gpio()
        self._setup_sources()

        if self._entry_source:
            self._threads.append(threading.Thread(target=self._entry_loop, daemon=True))
        if self._exit_source:
            self._threads.append(threading.Thread(target=self._exit_loop, daemon=True))
        if self._config.enable_occupancy:
            self._threads.append(threading.Thread(target=self._occupancy_loop, daemon=True))

        for thread in self._threads:
            thread.start()

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False

        for source in self._rtsp_sources:
            source.stop()
        if self._entry_source:
            self._entry_source.stop()
        if self._exit_source:
            self._exit_source.stop()

        for thread in self._threads:
            thread.join(timeout=2)
        self._threads.clear()

        if self._entry_barrier:
            self._entry_barrier.close()
        if self._exit_barrier:
            self._exit_barrier.close()

    def _setup_gpio(self) -> None:
        if not self._config.enable_gpio:
            return

        self._entry_trigger = GPIOTrigger(
            self._config.entry_trigger_pin,
            active_high=self._config.trigger_active_high,
        )
        self._exit_trigger = GPIOTrigger(
            self._config.exit_trigger_pin,
            active_high=self._config.trigger_active_high,
        )
        self._entry_barrier = BarrierController(self._config.barrier_entry_pin)
        self._exit_barrier = BarrierController(self._config.barrier_exit_pin)
        self._entry_led = LedController(
            self._config.entry_led_red_pin,
            self._config.entry_led_green_pin,
            self._config.entry_led_blue_pin,
        )
        self._exit_led = LedController(
            self._config.exit_led_red_pin,
            self._config.exit_led_green_pin,
            self._config.exit_led_blue_pin,
        )
        self._buzzer = Buzzer(self._config.buzzer_pin)

        try:
            self._entry_trigger.connect()
            self._exit_trigger.connect()
            self._entry_barrier.connect()
            self._exit_barrier.connect()
            self._entry_led.connect()
            self._exit_led.connect()
            self._buzzer.connect()
        except Exception as exc:
            LOG.warning("GPIO setup failed: %s", exc)

        if self._config.enable_display:
            self._display = MatrixDisplay()
            try:
                self._display.connect()
            except Exception as exc:
                LOG.warning("Display setup failed: %s", exc)
                self._display = None

    def _setup_sources(self) -> None:
        if self._entry_source:
            try:
                self._entry_source.start()
            except Exception as exc:
                LOG.warning("Entry camera failed: %s", exc)
                self._entry_source = None
        if self._exit_source:
            try:
                self._exit_source.start()
            except Exception as exc:
                LOG.warning("Exit camera failed: %s", exc)
                self._exit_source = None

        if self._config.enable_occupancy:
            for source in self._rtsp_sources:
                source.start()

    def _entry_loop(self) -> None:
        if not self._entry_source:
            return
        while self._running:
            if not self._entry_trigger.wait_for_trigger(0.5):
                continue
            frame = self._capture_best(self._entry_source)
            if not frame:
                continue
            result = self._run_alpr(frame)
            authorized = self._authorize(result)
            self._signal_access(self._entry_led, authorized)
            if authorized and self._entry_barrier:
                self._entry_barrier.open_for(
                    self._config.servo_open_us,
                    self._config.servo_close_us,
                    self._config.barrier_hold_s,
                    hz=self._config.servo_hz,
                )
            if authorized and result and result.plate:
                self._repo.create_session(result.plate, _now_iso())
            self._beep(authorized)

    def _exit_loop(self) -> None:
        if not self._exit_source:
            return
        while self._running:
            if not self._exit_trigger.wait_for_trigger(0.5):
                continue
            frame = self._capture_best(self._exit_source)
            if not frame:
                continue
            result = self._run_alpr(frame)
            authorized = self._authorize(result)
            self._signal_access(self._exit_led, authorized)
            if authorized and self._exit_barrier:
                self._exit_barrier.open_for(
                    self._config.servo_open_us,
                    self._config.servo_close_us,
                    self._config.barrier_hold_s,
                    hz=self._config.servo_hz,
                )
            if authorized and result and result.plate:
                session_id = self._repo.find_open_session_id(result.plate)
                if session_id is not None:
                    self._repo.close_session(session_id, _now_iso(), 0.0)
            self._beep(authorized)

    def _occupancy_loop(self) -> None:
        if self._config.dataset_path:
            self._dataset_loop()
            return

        total_spots = len(self._config.occupancy_spot_ids)
        if total_spots == 0:
            LOG.info("Occupancy disabled: no spot IDs configured")
            return

        while self._running:
            frame = self._latest_rtsp_frame()
            if frame is None:
                time.sleep(0.5)
                continue
            statuses = self._run_occupancy(frame)
            occupied = sum(1 for status in statuses if status.occupied)
            self._available_spots = max(0, total_spots - occupied)
            if self._display:
                try:
                    self._display.show_places(self._available_spots)
                except Exception as exc:
                    LOG.warning("Display update failed: %s", exc)
            time.sleep(self._config.display_update_s)

    def _capture_best(self, source: PiCamera2Source) -> Optional[Frame]:
        frames = []
        for _ in range(self._config.burst_frames):
            frame = source.read()
            if frame is not None:
                frames.append(frame)
            time.sleep(0.05)
        return select_best_frame(frames)

    def _run_alpr(self, frame) -> Optional[AlprResult]:
        if not self._config.enable_alpr:
            return None
        if self._alpr_failed:
            return None
        if not self._alpr:
            try:
                detector = PlateDetector(self._config.alpr_model_path)
                detector.load()
                ocr = PlateOCR()
                ocr.load()
                self._alpr = ALPRPipeline(detector, ocr)
            except Exception as exc:
                LOG.warning("ALPR init failed: %s", exc)
                self._alpr_failed = True
                return None
        try:
            known = self._repo.list_recent_plates(500)
            return self._alpr.run(frame, known)
        except Exception as exc:
            LOG.warning("ALPR failed: %s", exc)
            return None

    def _run_occupancy(self, frame) -> list:
        if not self._config.enable_occupancy:
            return []
        if self._occupancy_failed:
            return []
        if not self._occupancy:
            try:
                estimator = OccupancyEstimator(self._config.occupancy_model_path)
                estimator.load()
                self._occupancy = estimator
            except Exception as exc:
                LOG.warning("Occupancy init failed: %s", exc)
                self._occupancy_failed = True
                return []
        try:
            return self._occupancy.classify(frame.image, self._config.occupancy_spot_ids)
        except Exception as exc:
            LOG.warning("Occupancy failed: %s", exc)
            return []

    def _dataset_loop(self) -> None:
        if self._dataset_failed:
            return
        if not self._dataset:
            try:
                dataset = CNRParkDataset(
                    self._config.dataset_path,
                    csv_path=self._config.dataset_csv or None,
                    shuffle=self._config.dataset_shuffle,
                )
                self._dataset = dataset.playback(
                    batch_size=self._config.dataset_batch,
                    loop=self._config.dataset_loop,
                )
                self._dataset_spot_ids = self._dataset.spot_ids
            except Exception as exc:
                LOG.warning("Dataset init failed: %s", exc)
                self._dataset_failed = True
                return

        total_spots = len(self._dataset_spot_ids)
        if total_spots == 0:
            LOG.info("Dataset playback has no spot IDs")
            return

        while self._running:
            statuses = self._dataset.step()
            occupied = sum(1 for status in statuses if status.occupied)
            self._available_spots = max(0, total_spots - occupied)
            if self._display:
                try:
                    self._display.show_places(self._available_spots)
                except Exception as exc:
                    LOG.warning("Display update failed: %s", exc)
            time.sleep(self._config.dataset_step_s)

    def _authorize(self, result: Optional[AlprResult]) -> bool:
        if not result:
            if not self._config.allow_open_without_alpr:
                return False
        else:
            if not result.plate:
                return False
            if result.confidence < self._config.alpr_min_confidence:
                return False
        if self._config.enable_occupancy and self._available_spots <= 0:
            return False
        return True

    def _signal_access(self, led: Optional[LedController], authorized: bool) -> None:
        if not led:
            return
        try:
            if authorized:
                led.set_color(False, True, False)
            else:
                led.set_color(True, False, False)
        except Exception as exc:
            LOG.warning("LED update failed: %s", exc)

    def _beep(self, authorized: bool) -> None:
        if not self._buzzer:
            return
        try:
            if authorized:
                self._buzzer.beep(0.2)
            else:
                self._buzzer.beep(0.05)
        except Exception as exc:
            LOG.warning("Buzzer failed: %s", exc)

    def _latest_rtsp_frame(self) -> Optional[Frame]:
        frames = [buf.latest() for buf in self._rtsp_buffers]
        candidates = [frame for frame in frames if frame is not None]
        if not candidates:
            return None
        return max(candidates, key=lambda frame: frame.ts)


def _now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")
