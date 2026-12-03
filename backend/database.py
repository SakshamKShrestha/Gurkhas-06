import sqlite3
import json
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "green_guardian.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id TEXT NOT NULL,
                zone_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                temperature REAL NOT NULL,
                humidity REAL NOT NULL,
                soil_moisture REAL NOT NULL,
                leaf_wetness REAL NOT NULL,
                co2 REAL NOT NULL,
                severity TEXT NOT NULL,
                issue_count INTEGER NOT NULL,
                issues TEXT NOT NULL,
                UNIQUE(sensor_id, zone_id, timestamp)
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id TEXT PRIMARY KEY,
                zone_id TEXT NOT NULL,
                parameter TEXT NOT NULL,
                status TEXT NOT NULL,
                data TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS controls (
                zone_id TEXT NOT NULL,
                parameter TEXT NOT NULL,
                target REAL NOT NULL,
                PRIMARY KEY (zone_id, parameter)
            );

            CREATE INDEX IF NOT EXISTS idx_zone_history
            ON sensor_readings(zone_id, timestamp);
        """)


def save_reading(reading):
    with get_connection() as connection:
        connection.execute("""
            INSERT OR IGNORE INTO sensor_readings (
                sensor_id, zone_id, timestamp,
                temperature, humidity, soil_moisture,
                leaf_wetness, co2, severity,
                issue_count, issues
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            reading["sensor_id"],
            reading["zone_id"],
            reading["timestamp"],
            reading["temperature"],
            reading["humidity"],
            reading["soil_moisture"],
            reading["leaf_wetness"],
            reading["co2"],
            reading["severity"],
            reading["issue_count"],
            json.dumps(reading["issues"])
        ))


def decode_reading(row):
    reading = dict(row)
    reading["issues"] = json.loads(reading["issues"])
    reading.pop("id", None)
    return reading


def get_zone_history(zone_id, limit=100):
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT * FROM sensor_readings
            WHERE zone_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (zone_id, limit)).fetchall()

    return [decode_reading(row) for row in rows]


def load_latest_readings():
    from backend.config import ZONES

    latest = {}

    for zone_id in ZONES:
        history = get_zone_history(zone_id, 1)

        if history:
            latest[zone_id] = history[0]

    return latest


def save_alert(alert):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO alerts (
                id, zone_id, parameter, status, data
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                status = excluded.status,
                data = excluded.data
        """, (
            alert["id"],
            alert["zone_id"],
            alert["parameter"],
            alert["status"],
            json.dumps(alert)
        ))


def load_alerts():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT data FROM alerts"
        ).fetchall()

    return [json.loads(row["data"]) for row in rows]


def save_control(zone_id, parameter, target):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO controls (
                zone_id, parameter, target
            )
            VALUES (?, ?, ?)
            ON CONFLICT(zone_id, parameter)
            DO UPDATE SET target = excluded.target
        """, (zone_id, parameter, target))


def load_controls():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM controls"
        ).fetchall()

    return [dict(row) for row in rows]

def initialize_inspections():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS inspections (
                id TEXT PRIMARY KEY,
                zone_id TEXT NOT NULL,
                status TEXT NOT NULL,
                data TEXT NOT NULL
            )
        """)


def save_inspection(inspection):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO inspections (
                id, zone_id, status, data
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                status = excluded.status,
                data = excluded.data
        """, (
            inspection["id"],
            inspection["zone_id"],
            inspection["status"],
            json.dumps(inspection)
        ))


def load_inspections():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT data FROM inspections"
        ).fetchall()

    return [json.loads(row["data"]) for row in rows]