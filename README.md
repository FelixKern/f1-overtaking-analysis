# f1-overtaking-analysis

Wird 2026 unter dem neuen Formel-1-Reglement auf denselben Strecken häufiger überholt als 2022–2025? Hypothesen, Regeln und Tests stehen in [prereg.md](prereg.md).

## Daten herunterladen

Die Rohdaten liegen nicht im Repo, jeder lädt sie selbst. Ein API-Key ist nicht nötig, aber Python 3.12 oder neuer.

**1. Umgebung einrichten** (einmalig, im Projektordner)

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

Unter Windows stattdessen `.venv\Scripts\activate`. Danach:

```bash
pip install -r requirements.txt
```

**2. Jolpica: Runden, Positionen, Boxenstopps, Ergebnisse** (Hauptquelle, unter 1 Minute)

```bash
python scripts/fetch_jolpica.py
```

**3. FastF1: Safety Car, VSC und rote Flaggen 2022** (einige Minuten)

```bash
python scripts/fetch_fastf1.py 2022
```

**4. OpenF1: Safety Car, VSC und rote Flaggen 2023–2026** (etwa 13 Minuten, höchstens 30 Anfragen pro Minute)

```bash
python scripts/fetch_openf1.py 2023 2024 2025 2026
```

Bricht ein Abruf ab, einfach neu starten. Vorhandene Dateien werden übersprungen.

## Hat alles geklappt?

| Skript | Erwartete Ausgabe |
|---|---|
| Jolpica | `ok  Jolpica dump 2026-12-11, SHA256 verified, 18 tables` |
| FastF1 | `races ok 22, failed 0` in `data/raw/fastf1/MANIFEST.txt` |
| OpenF1 | `22 of 22`, `24 of 24`, `24 of 24` und `23 of 23 races ok` |

## Wichtig: alle brauchen denselben Jolpica-Dump

Jolpica bietet frei immer nur den neuesten Stand an, der mindestens 14 Tage alt ist. Wir verwenden den Dump vom **11.12.2026**, SHA256 `b4fc072e765a13570d19c21d75652a28d7d53e140897d357359681d7b60926b3`. Das Skript prüft das.

Meldet es `Jolpica now offers a different dump`, ist unsere Fassung dort nicht mehr verfügbar. Dann:

1. `jolpica-f1-csv.zip` von jemandem aus dem Team geben lassen
2. nach `data/raw/jolpica/` legen
3. das Skript noch einmal starten

## Mehr zu den Daten

Tabellen, Spalten, Verknüpfung und bekannte Lücken: [data/README.md](data/README.md)

Jolpica ist frei nur für nicht-kommerzielle Nutzung.
