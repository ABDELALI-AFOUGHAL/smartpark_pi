from __future__ import annotations

from flask import Flask, Response, jsonify, render_template_string

from smartpark_pi.config import AppConfig
from smartpark_pi.db.repository import ParkingRepository
from smartpark_pi.supervision.streaming import StreamConfig, mjpeg_stream
from smartpark_pi.utils.system_info import system_info


def create_app(repo: ParkingRepository, config: AppConfig) -> Flask:
    app = Flask(__name__)

    stream_map = {
        "rtsp_1": config.rtsp_cam_1,
        "rtsp_2": config.rtsp_cam_2,
    }

    @app.get("/")
    def index() -> str:
        return render_template_string(
            DASHBOARD_HTML,
            stream_entry="/stream/rtsp_1",
            stream_exit="/stream/rtsp_2",
        )

    @app.get("/favicon.ico")
    def favicon() -> tuple[str, int]:
        return "", 204

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        return {"status": "ok"}, 200

    @app.get("/status")
    def status() -> tuple[dict[str, str], int]:
        info = system_info()
        return {"db": "ready", "message": "dashboard online", "system": info.as_dict()}, 200

        @app.get("/stream/<source>")
        def stream(source: str) -> Response:
                url = stream_map.get(source)
                if not url:
                        return Response("", status=404)
                try:
                        config_stream = StreamConfig(
                                url=url,
                                fps=config.stream_fps,
                                backend=config.rtsp_backend,
                                buffer_size=config.rtsp_buffer_size,
                                size=(config.stream_width, config.stream_height),
                        )
                        return Response(
                                mjpeg_stream(config_stream),
                                mimetype="multipart/x-mixed-replace; boundary=frame",
                        )
                except Exception:
                        return Response("", status=503)

    return app


DASHBOARD_HTML = """
<!doctype html>
<html lang="en">
    <head>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>SmartPark-Pi Dashboard</title>
        <style>
            @import url("https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600&family=Instrument+Serif:ital@0;1&display=swap");

            :root {
                --bg: #0c1117;
                --bg-2: #0f1724;
                --card: rgba(18, 28, 44, 0.9);
                --accent: #f9d75b;
                --accent-2: #3fd0c9;
                --text: #e7edf6;
                --muted: #9fb0c6;
                --danger: #ff6b6b;
            }

            * {
                box-sizing: border-box;
            }

            body {
                margin: 0;
                font-family: "Space Grotesk", "Segoe UI", sans-serif;
                color: var(--text);
                background: radial-gradient(circle at 20% 20%, #1a2a43, transparent 45%),
                    radial-gradient(circle at 80% 0%, #1c2f2c, transparent 40%), var(--bg);
                min-height: 100vh;
            }

            header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                padding: 24px 48px 8px;
            }

            header h1 {
                font-family: "Instrument Serif", serif;
                font-weight: 400;
                font-size: 36px;
                letter-spacing: 1px;
                margin: 0;
            }

            header .badge {
                background: var(--accent);
                color: #111;
                padding: 6px 12px;
                border-radius: 999px;
                font-weight: 600;
                font-size: 12px;
                text-transform: uppercase;
            }

            main {
                display: grid;
                grid-template-columns: 2fr 1fr;
                gap: 20px;
                padding: 24px 48px 48px;
            }

            .panel {
                background: var(--card);
                border: 1px solid rgba(255, 255, 255, 0.06);
                border-radius: 20px;
                padding: 20px;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.25);
            }

            .panel h2 {
                margin: 0 0 12px;
                font-size: 18px;
                color: var(--muted);
                text-transform: uppercase;
                letter-spacing: 2px;
            }

            .streams {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
                gap: 16px;
            }

            .stream-card {
                background: var(--bg-2);
                border-radius: 16px;
                padding: 12px;
                position: relative;
                min-height: 220px;
                overflow: hidden;
            }

            .stream-card h3 {
                margin: 4px 0 8px;
                font-size: 16px;
                color: var(--accent-2);
            }

            .stream-card img {
                width: 100%;
                border-radius: 12px;
                border: 1px solid rgba(255, 255, 255, 0.08);
                background: #0b0f15;
            }

            .stream-card .offline {
                position: absolute;
                inset: auto 16px 16px 16px;
                padding: 6px 10px;
                border-radius: 8px;
                background: rgba(255, 107, 107, 0.15);
                color: var(--danger);
                font-size: 12px;
                display: none;
            }

            .stream-card.offline .offline {
                display: inline-block;
            }

            .metrics {
                display: grid;
                gap: 12px;
            }

            .metric {
                display: flex;
                justify-content: space-between;
                padding: 12px 14px;
                border-radius: 12px;
                background: rgba(255, 255, 255, 0.04);
            }

            .metric span {
                color: var(--muted);
            }

            .footer {
                margin-top: 12px;
                font-size: 12px;
                color: var(--muted);
            }

            @media (max-width: 900px) {
                main {
                    grid-template-columns: 1fr;
                    padding: 24px;
                }

                header {
                    flex-direction: column;
                    align-items: flex-start;
                    gap: 8px;
                    padding: 24px;
                }
            }
        </style>
    </head>
    <body>
        <header>
            <div>
                <h1>SmartPark-Pi</h1>
                <div class="footer">Realtime monitoring for parking access</div>
            </div>
            <div class="badge">Live</div>
        </header>

        <main>
            <section class="panel">
                <h2>Live Cameras</h2>
                <div class="streams">
                    <div class="stream-card" id="card-entry">
                        <h3>Entry camera</h3>
                        <img id="stream-entry" src="{{ stream_entry }}" alt="Entry camera" />
                        <div class="offline">Stream offline</div>
                    </div>
                    <div class="stream-card" id="card-exit">
                        <h3>Exit camera</h3>
                        <img id="stream-exit" src="{{ stream_exit }}" alt="Exit camera" />
                        <div class="offline">Stream offline</div>
                    </div>
                </div>
            </section>

            <aside class="panel">
                <h2>System</h2>
                <div class="metrics" id="metrics">
                    <div class="metric"><strong>Status</strong><span id="status">loading</span></div>
                    <div class="metric"><strong>Uptime</strong><span id="uptime">-</span></div>
                    <div class="metric"><strong>Load 1m</strong><span id="load">-</span></div>
                    <div class="metric"><strong>Mem (avail)</strong><span id="mem">-</span></div>
                    <div class="metric"><strong>CPU temp</strong><span id="temp">-</span></div>
                </div>
                <div class="footer" id="updated">Last update: --</div>
            </aside>
        </main>

        <script>
            const statusEl = document.getElementById("status");
            const uptimeEl = document.getElementById("uptime");
            const loadEl = document.getElementById("load");
            const memEl = document.getElementById("mem");
            const tempEl = document.getElementById("temp");
            const updatedEl = document.getElementById("updated");

            async function refreshStatus() {
                try {
                    const res = await fetch("/status");
                    const data = await res.json();
                    statusEl.textContent = data.message || "ok";
                    if (data.system) {
                        uptimeEl.textContent = Math.round(data.system.uptime_s) + " s";
                        loadEl.textContent = data.system.loadavg_1m.toFixed(2);
                        const total = (data.system.mem_total_kb / 1024).toFixed(0);
                        const avail = (data.system.mem_available_kb / 1024).toFixed(0);
                        memEl.textContent = avail + " / " + total + " MB";
                        tempEl.textContent = data.system.cpu_temp_c === null ? "n/a" : data.system.cpu_temp_c.toFixed(1) + " C";
                    }
                    updatedEl.textContent = "Last update: " + new Date().toLocaleTimeString();
                } catch (err) {
                    statusEl.textContent = "offline";
                }
            }

            function watchStream(imgId, cardId) {
                const img = document.getElementById(imgId);
                const card = document.getElementById(cardId);
                img.addEventListener("error", () => card.classList.add("offline"));
                img.addEventListener("load", () => card.classList.remove("offline"));
            }

            watchStream("stream-entry", "card-entry");
            watchStream("stream-exit", "card-exit");
            refreshStatus();
            setInterval(refreshStatus, 2000);
        </script>
    </body>
</html>
"""
