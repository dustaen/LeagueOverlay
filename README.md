# League Overlay

Zeigt während eines laufenden Spiels Level, Gold, K/D/A und Creep Score
in einem rahmenlosen Fenster über League of Legends an.

Die Daten kommen aus der Riot Live Client Data API, die lokal auf
127.0.0.1:2999 läuft, sobald ein Spiel gestartet ist. Ein API-Key wird
nicht benötigt.

## Installation

    pip install -r requirements.txt

## Start

    python lol_live_overlay.py

League muss im randlosen Fenstermodus laufen, sonst liegt das Overlay
hinter dem Spiel. Verschieben mit der linken Maustaste, schließen mit Escape.