from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Vehicle:
    plate: str
    profile: str
    subscription_expires: Optional[str]


class ParkingRepository:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path

    def initialize(self) -> None:
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
            conn.executescript(schema)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path, timeout=5)

    def upsert_vehicle(self, vehicle: Vehicle) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO vehicules(plaque, profil, expiration_abonnement) VALUES (?, ?, ?)"
                " ON CONFLICT(plaque) DO UPDATE SET profil=excluded.profil, expiration_abonnement=excluded.expiration_abonnement",
                (vehicle.plate, vehicle.profile, vehicle.subscription_expires),
            )

    def create_session(self, plate: str, entry_time: str) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO sessions(plaque, heure_entree, statut_paiement) VALUES (?, ?, ?)",
                (plate, entry_time, "pending"),
            )
            return int(cursor.lastrowid)

    def close_session(self, session_id: int, exit_time: str, amount: float) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE sessions SET heure_sortie=?, montant=?, statut_paiement=? WHERE id=?",
                (exit_time, amount, "paid", session_id),
            )

    def list_recent_plates(self, limit: int = 500) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT plaque FROM sessions WHERE plaque IS NOT NULL ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [row[0] for row in rows]

    def find_open_session_id(self, plate: str) -> Optional[int]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM sessions WHERE plaque=? AND heure_sortie IS NULL ORDER BY id DESC LIMIT 1",
                (plate,),
            ).fetchone()
        if not row:
            return None
        return int(row[0])
