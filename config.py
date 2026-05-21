from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Iterable


@dataclass(frozen=True)
class AppConfig:
    db_path: str = "/var/lib/smartpark/smartpark.db"
    log_level: str = "INFO"

    # Performance tuning
    opencv_threads: int = 2
    cpu_affinity: str = ""

    # Camera settings
    entry_camera_id: int = 0
    exit_camera_id: int = 1
    rtsp_cam_1: str = "rtsp://user:pass@192.168.1.10/stream"
    rtsp_cam_2: str = "rtsp://user:pass@192.168.1.11/stream"
    rtsp_fps: int = 5
    rtsp_buffer_size: int = 1
    rtsp_backend: str = "ffmpeg"

    # Trigger and capture
    burst_frames: int = 5
    buffer_maxlen: int = 3

    # Feature flags
    enable_cameras: bool = True
    enable_alpr: bool = False
    enable_occupancy: bool = False
    enable_gpio: bool = False
    enable_display: bool = False

    # ALPR
    alpr_min_confidence: float = 0.80
    alpr_model_path: str = "/var/lib/smartpark/models/alpr_yolov8n.pt"
    allow_open_without_alpr: bool = False

    # Barrier control
    servo_open_us: int = 2000
    servo_close_us: int = 1000
    servo_hz: int = 50
    barrier_hold_s: float = 5.0
    barrier_entry_pin: int = 18
    barrier_exit_pin: int = 19

    # Presence sensors
    entry_trigger_pin: int = 23
    exit_trigger_pin: int = 24
    trigger_active_high: bool = True

    # LED status (entry and exit)
    entry_led_red_pin: int = 5
    entry_led_green_pin: int = 6
    entry_led_blue_pin: int = 13
    exit_led_red_pin: int = 16
    exit_led_green_pin: int = 20
    exit_led_blue_pin: int = 21

    # Buzzer
    buzzer_pin: int = 12

    # Display
    display_update_s: int = 10

    # Occupancy
    occupancy_model_path: str = "/var/lib/smartpark/models/occupancy_yolov8n.pt"
    occupancy_spot_ids: tuple[str, ...] = ()

    # Dataset playback (offline testing)
    dataset_path: str = ""
    dataset_csv: str = ""
    dataset_shuffle: bool = True
    dataset_loop: bool = True
    dataset_step_s: float = 1.0
    dataset_batch: int = 16

    # Flask dashboard
    dashboard_host: str = "0.0.0.0"
    dashboard_port: int = 8080

    # Dashboard streaming
    stream_width: int = 640
    stream_height: int = 360
    stream_fps: int = 5


def load_config() -> AppConfig:
    return AppConfig(
        db_path=os.getenv("SMARTPARK_DB_PATH", AppConfig.db_path),
        log_level=os.getenv("SMARTPARK_LOG_LEVEL", AppConfig.log_level),
        opencv_threads=int(os.getenv("SMARTPARK_OPENCV_THREADS", AppConfig.opencv_threads)),
        cpu_affinity=os.getenv("SMARTPARK_CPU_AFFINITY", AppConfig.cpu_affinity),
        rtsp_cam_1=os.getenv("SMARTPARK_RTSP_1", AppConfig.rtsp_cam_1),
        rtsp_cam_2=os.getenv("SMARTPARK_RTSP_2", AppConfig.rtsp_cam_2),
        rtsp_buffer_size=int(os.getenv("SMARTPARK_RTSP_BUFFER", AppConfig.rtsp_buffer_size)),
        rtsp_backend=os.getenv("SMARTPARK_RTSP_BACKEND", AppConfig.rtsp_backend),
        enable_cameras=_env_bool("SMARTPARK_ENABLE_CAMERAS", AppConfig.enable_cameras),
        enable_alpr=_env_bool("SMARTPARK_ENABLE_ALPR", AppConfig.enable_alpr),
        enable_occupancy=_env_bool("SMARTPARK_ENABLE_OCCUPANCY", AppConfig.enable_occupancy),
        enable_gpio=_env_bool("SMARTPARK_ENABLE_GPIO", AppConfig.enable_gpio),
        enable_display=_env_bool("SMARTPARK_ENABLE_DISPLAY", AppConfig.enable_display),
        alpr_model_path=os.getenv("SMARTPARK_ALPR_MODEL", AppConfig.alpr_model_path),
        allow_open_without_alpr=_env_bool(
            "SMARTPARK_ALLOW_OPEN_NO_ALPR", AppConfig.allow_open_without_alpr
        ),
        occupancy_model_path=os.getenv(
            "SMARTPARK_OCCUPANCY_MODEL", AppConfig.occupancy_model_path
        ),
        occupancy_spot_ids=_env_csv("SMARTPARK_SPOT_IDS", AppConfig.occupancy_spot_ids),
        dataset_path=os.getenv("SMARTPARK_DATASET_PATH", AppConfig.dataset_path),
        dataset_csv=os.getenv("SMARTPARK_DATASET_CSV", AppConfig.dataset_csv),
        dataset_shuffle=_env_bool("SMARTPARK_DATASET_SHUFFLE", AppConfig.dataset_shuffle),
        dataset_loop=_env_bool("SMARTPARK_DATASET_LOOP", AppConfig.dataset_loop),
        dataset_step_s=float(os.getenv("SMARTPARK_DATASET_STEP_S", AppConfig.dataset_step_s)),
        dataset_batch=int(os.getenv("SMARTPARK_DATASET_BATCH", AppConfig.dataset_batch)),
        barrier_entry_pin=int(os.getenv("SMARTPARK_BARRIER_ENTRY_PIN", AppConfig.barrier_entry_pin)),
        barrier_exit_pin=int(os.getenv("SMARTPARK_BARRIER_EXIT_PIN", AppConfig.barrier_exit_pin)),
        entry_trigger_pin=int(os.getenv("SMARTPARK_ENTRY_TRIGGER_PIN", AppConfig.entry_trigger_pin)),
        exit_trigger_pin=int(os.getenv("SMARTPARK_EXIT_TRIGGER_PIN", AppConfig.exit_trigger_pin)),
        trigger_active_high=_env_bool(
            "SMARTPARK_TRIGGER_ACTIVE_HIGH", AppConfig.trigger_active_high
        ),
        entry_led_red_pin=int(os.getenv("SMARTPARK_ENTRY_LED_R", AppConfig.entry_led_red_pin)),
        entry_led_green_pin=int(os.getenv("SMARTPARK_ENTRY_LED_G", AppConfig.entry_led_green_pin)),
        entry_led_blue_pin=int(os.getenv("SMARTPARK_ENTRY_LED_B", AppConfig.entry_led_blue_pin)),
        exit_led_red_pin=int(os.getenv("SMARTPARK_EXIT_LED_R", AppConfig.exit_led_red_pin)),
        exit_led_green_pin=int(os.getenv("SMARTPARK_EXIT_LED_G", AppConfig.exit_led_green_pin)),
        exit_led_blue_pin=int(os.getenv("SMARTPARK_EXIT_LED_B", AppConfig.exit_led_blue_pin)),
        buzzer_pin=int(os.getenv("SMARTPARK_BUZZER_PIN", AppConfig.buzzer_pin)),
        stream_width=int(os.getenv("SMARTPARK_STREAM_WIDTH", AppConfig.stream_width)),
        stream_height=int(os.getenv("SMARTPARK_STREAM_HEIGHT", AppConfig.stream_height)),
        stream_fps=int(os.getenv("SMARTPARK_STREAM_FPS", AppConfig.stream_fps)),
    )


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_csv(name: str, default: Iterable[str]) -> tuple[str, ...]:
    raw = os.getenv(name)
    if raw is None:
        return tuple(default)
    items = [item.strip() for item in raw.split(",") if item.strip()]
    return tuple(items)
