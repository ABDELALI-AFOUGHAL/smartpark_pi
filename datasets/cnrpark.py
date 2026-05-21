from __future__ import annotations

import csv
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from smartpark_pi.occupancy.occupancy import SpotStatus


@dataclass(frozen=True)
class PatchSample:
    path: Path
    spot_id: str
    occupied: bool


class CNRParkDataset:
    def __init__(
        self,
        root: str,
        csv_path: Optional[str] = None,
        shuffle: bool = True,
    ) -> None:
        self._root = Path(root)
        self._csv_path = Path(csv_path) if csv_path else None
        self._samples = self._load_samples()
        if shuffle:
            random.shuffle(self._samples)

    @property
    def samples(self) -> list[PatchSample]:
        return list(self._samples)

    @property
    def spot_ids(self) -> tuple[str, ...]:
        return tuple(sorted({sample.spot_id for sample in self._samples}))

    def playback(self, batch_size: int = 16, loop: bool = True) -> "DatasetPlayback":
        return DatasetPlayback(self._samples, batch_size=batch_size, loop=loop)

    def _load_samples(self) -> list[PatchSample]:
        if self._csv_path and self._csv_path.exists():
            samples = self._load_from_csv(self._csv_path)
            if samples:
                return samples
        return self._scan_for_patches()

    def _load_from_csv(self, path: Path) -> list[PatchSample]:
        samples: list[PatchSample] = []
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                path_value = _pick_column(row, ("path", "file", "filename", "patch", "image"))
                label_value = _pick_column(row, ("class", "label", "occupied", "status"))
                if not path_value or label_value is None:
                    continue
                occupied = _label_to_bool(label_value)
                if occupied is None:
                    continue
                patch_path = (self._root / path_value).resolve()
                spot_id = _spot_id_from_path(patch_path)
                samples.append(PatchSample(path=patch_path, spot_id=spot_id, occupied=occupied))
        return samples

    def _scan_for_patches(self) -> list[PatchSample]:
        samples: list[PatchSample] = []
        for patch_path in self._root.rglob("*.jpg"):
            label = _label_from_path(patch_path)
            if label is None:
                continue
            spot_id = _spot_id_from_path(patch_path)
            samples.append(PatchSample(path=patch_path, spot_id=spot_id, occupied=label))
        return samples


class DatasetPlayback:
    def __init__(self, samples: Iterable[PatchSample], batch_size: int, loop: bool) -> None:
        self._samples = list(samples)
        self._batch_size = max(1, batch_size)
        self._loop = loop
        self._index = 0
        self._state = {sample.spot_id: False for sample in self._samples}

    @property
    def spot_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._state.keys()))

    def step(self) -> list[SpotStatus]:
        if not self._samples:
            return []
        for _ in range(self._batch_size):
            if self._index >= len(self._samples):
                if not self._loop:
                    break
                self._index = 0
            sample = self._samples[self._index]
            self._state[sample.spot_id] = sample.occupied
            self._index += 1
        return [SpotStatus(spot_id=spot_id, occupied=occupied) for spot_id, occupied in self._state.items()]


def _pick_column(row: dict[str, str], names: Iterable[str]) -> Optional[str]:
    for name in names:
        for key in row:
            if key.lower().strip() == name:
                return row[key]
    return None


def _label_to_bool(value: str) -> Optional[bool]:
    raw = value.strip().lower()
    if raw in {"busy", "occupied", "1", "true", "yes"}:
        return True
    if raw in {"free", "empty", "0", "false", "no"}:
        return False
    return None


def _label_from_path(path: Path) -> Optional[bool]:
    parts = {part.lower() for part in path.parts}
    if "busy" in parts or "occupied" in parts:
        return True
    if "free" in parts or "empty" in parts:
        return False
    return None


def _spot_id_from_path(path: Path) -> str:
    camera = _extract_camera_id(path)
    slot = _extract_slot_id(path)
    if camera and slot:
        return f"{camera}_{slot}"
    if slot:
        return slot
    return path.stem


def _extract_camera_id(path: Path) -> Optional[str]:
    for part in path.parts:
        match = re.match(r"camera(\d+)", part, re.IGNORECASE)
        if match:
            return f"C{match.group(1)}"
        if part in {"A", "B"}:
            return part
    return None


def _extract_slot_id(path: Path) -> Optional[str]:
    match = re.search(r"_(\d+)\.jpg$", path.name, re.IGNORECASE)
    if match:
        return match.group(1)
    return None
