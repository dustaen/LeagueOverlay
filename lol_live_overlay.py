"""Live-Overlay fuer League of Legends.

Liest waehrend eines laufenden Spiels Level, Gold, K/D/A und Creep Score aus der
Riot Live Client Data API und zeigt sie in einem rahmenlosen Fenster an, das
über dem Spiel liegt.


Bedienung:
    Linke Maustaste gedrueckt halten   Fenster verschieben
    Rechte Maustaste oder Escape       beenden

Start:
    python lol_live_overlay.py
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk

import requests
import urllib3


urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://127.0.0.1:2999/liveclientdata"
REQUEST_TIMEOUT = 1.0
POLL_INTERVAL_SECONDS = 1.0
UI_REFRESH_MS = 200

BACKGROUND = "#101014"
FOREGROUND = "#f0f0f0"
ACCENT = "#c8aa6e"
MUTED = "#8a8a92"


def player_name(entry: dict) -> str | None:
   
    return entry.get("riotId") or entry.get("summonerName")


class LiveClient:
    #Kapselt Abfragen gegen Live Client Data API

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.verify = False

    def _get(self, path: str):
        response = self._session.get(
            f"{BASE_URL}/{path}", timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        return response.json()

    def fetch_stats(self) -> dict:
        
        try:
            active = self._get("activeplayer")
            players = self._get("playerlist")
        except requests.exceptions.RequestException:
            # Kein laufendes Spiel oder Client noch nicht bereit.
            return {"status": "waiting"}
        except ValueError:
            # Antwort war kein gueltiges JSON.
            return {"status": "error", "message": "Ungueltige Antwort der API"}

        own_name = player_name(active)
        if own_name is None:
            return {"status": "error", "message": "Spielername nicht gefunden"}

        for entry in players:
            if player_name(entry) != own_name:
                continue

            scores = entry.get("scores", {})
            return {
                "status": "ok",
                "name": own_name,
                "level": entry.get("level", 0),
                "gold": int(active.get("currentGold", 0)),
                "kills": scores.get("kills", 0),
                "deaths": scores.get("deaths", 0),
                "assists": scores.get("assists", 0),
                "creep_score": scores.get("creepScore", 0),
            }

        return {"status": "error", "message": "Eigener Spieler nicht in der Liste"}


class StatsPoller(threading.Thread):
    # API im Hintergrund abfragen, Fenster bleibt reaktiv

    def __init__(self, results: queue.Queue, stop_event: threading.Event) -> None:
        super().__init__(daemon=True)
        self._client = LiveClient()
        self._results = results
        self._stop = stop_event

    def run(self) -> None:
        while not self._stop.is_set():
            stats = self._client.fetch_stats()

            # Nur aktueller Stand, ältere verwerfen
            
            try:
                self._results.get_nowait()
            except queue.Empty:
                pass
            self._results.put(stats)

            self._stop.wait(POLL_INTERVAL_SECONDS)


class Overlay:
    # Rahmenloses Fenster, das immer im Vordergrund bleibt

    def __init__(self) -> None:
        self._results: queue.Queue = queue.Queue(maxsize=1)
        self._stop = threading.Event()
        self._drag_offset = (0, 0)

        self.root = tk.Tk()
        self.root.title("LoL Live Stats")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.85)
        self.root.configure(bg=BACKGROUND)
        self.root.geometry("+40+40")

        self._build_widgets()
        self._bind_events()

        StatsPoller(self._results, self._stop).start()
        self.root.after(UI_REFRESH_MS, self._refresh)

    def _build_widgets(self) -> None:
        frame = tk.Frame(self.root, bg=BACKGROUND, padx=14, pady=10)
        frame.pack()

        self.name_label = tk.Label(
            frame,
            text="Warte auf Spiel ...",
            font=("Segoe UI", 11, "bold"),
            fg=ACCENT,
            bg=BACKGROUND,
            anchor="w",
        )
        self.name_label.pack(anchor="w")

        self.stats_label = tk.Label(
            frame,
            text="",
            font=("Consolas", 11),
            fg=FOREGROUND,
            bg=BACKGROUND,
            justify="left",
            anchor="w",
        )
        self.stats_label.pack(anchor="w", pady=(4, 0))

        self.hint_label = tk.Label(
            frame,
            text="ziehen mit links  |  schliessen mit Escape",
            font=("Segoe UI", 8),
            fg=MUTED,
            bg=BACKGROUND,
            anchor="w",
        )
        self.hint_label.pack(anchor="w", pady=(6, 0))

    def _bind_events(self) -> None:
        for widget in (self.root, self.name_label, self.stats_label, self.hint_label):
            widget.bind("<Button-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._drag)
            widget.bind("<Button-3>", lambda _event: self.close())
        self.root.bind("<Escape>", lambda _event: self.close())

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_offset = (event.x_root - self.root.winfo_x(),
                             event.y_root - self.root.winfo_y())

    def _drag(self, event: tk.Event) -> None:
        offset_x, offset_y = self._drag_offset
        self.root.geometry(f"+{event.x_root - offset_x}+{event.y_root - offset_y}")

    def _refresh(self) -> None:
        try:
            stats = self._results.get_nowait()
        except queue.Empty:
            stats = None

        if stats is not None:
            self._render(stats)

        self.root.after(UI_REFRESH_MS, self._refresh)

    def _render(self, stats: dict) -> None:
        status = stats["status"]

        if status == "waiting":
            self.name_label.config(text="Warte auf Spiel ...", fg=MUTED)
            self.stats_label.config(text="")
            return

        if status == "error":
            self.name_label.config(text="Fehler", fg="#d16a6a")
            self.stats_label.config(text=stats["message"])
            return

        self.name_label.config(text=stats["name"], fg=ACCENT)
        self.stats_label.config(
            text=(
                f"Level {stats['level']}   Gold {stats['gold']}\n"
                f"{stats['kills']} / {stats['deaths']} / {stats['assists']}"
                f"   CS {stats['creep_score']}"
            )
        )

    def close(self) -> None:
        self._stop.set()
        self.root.destroy()

    def run(self) -> None:
        try:
            self.root.mainloop()
        finally:
            self._stop.set()


if __name__ == "__main__":
    Overlay().run()