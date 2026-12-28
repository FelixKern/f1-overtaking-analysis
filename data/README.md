# Datenübersicht

Stand: 27.12.2026. Beschreibt nur Aufbau und Qualität der Daten. Saisons und Überholmanöver wurden nicht verglichen.

## Auf einen Blick

| | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| Rennen | 22 | 22 | 24 | 24 | 23 |
| Runden, Positionen, Stopps, Ergebnis | Jolpica | Jolpica | Jolpica | Jolpica | Jolpica |
| Safety Car, VSC, Rot | FastF1 | OpenF1 | OpenF1 | OpenF1 | OpenF1 |

- 115 Grands Prix, ohne Sprints und abgesagte Rennen.
- Ordner: `raw/jolpica/`, `raw/fastf1/`, `raw/openf1/`. Herunterladen: siehe [README](../README.md) im Hauptordner.
- Dateinamen bei FastF1 und OpenF1: `JJJJ_RR_<tabelle>.csv`, z. B. `2026_12_laps.csv` = 12. Rennen 2026 (Zandvoort).

## Jolpica (2022–2026): Hauptquelle

Datenbank-Dump vom 11.12.2026 mit 18 Tabellen (`formula_one_<tabelle>.csv`), zurück bis 1950. Für die Analyse nötig:

| Tabelle | Wichtige Spalten | Wofür |
|---|---|---|
| `lap` | `id`, `session_entry_id`, `number`, `position`, `time` | Position jedes Autos am Ende jeder Runde |
| `pitstop` | `lap_id`, `session_entry_id` | Runde, in der ein Auto in die Box fährt |
| `sessionentry` | `id`, `session_id`, `round_entry_id`, `laps_completed`, `status` | ein Auto in einer Sitzung, mit Ergebnis |
| `session` | `id`, `round_id`, `type`, `scheduled_laps`, `is_cancelled` | `type == "R"` ist der Grand Prix, `SR` der Sprint |
| `round` | `id`, `number`, `season_id`, `circuit_id`, `is_cancelled` | Rennnummer und Strecke |
| `season` | `id`, `year` | Jahr |
| `circuit` | `id`, `reference`, `locality` | Strecke |
| `roundentry` | `id`, `car_number` | Startnummer, nur für den Abgleich mit OpenF1/FastF1 |

`status`: 0 im Ziel, 1 überrundet im Ziel, 10 Unfall, 11 Ausfall, 20 disqualifiziert, 30 nicht gestartet.

Geprüft für alle 115 Rennen: 127.963 Auto-Runden, keine fehlende Runde, keine fehlende oder doppelte Position. Bei Disqualifizierten ist `laps_completed` leer, ihre Runden sind aber vorhanden. Saudi-Arabien 2026 steht als abgesagt darin und muss herausgefiltert werden. `session.completed_laps` fehlt 2022.

## Zusammenführen

```text
lap ── pitstop            (lap.id = pitstop.lap_id)
 └─ sessionentry          (session_entry_id)
     └─ session           (session_id, type == "R", nicht abgesagt)
         └─ round         (round_id) ── season, circuit
             └─ Safety Car / VSC / Rot   (Jahr + Rennnummer + Runde)
```

- Schlüssel zu FastF1 und OpenF1 ist **Jahr + Rennnummer**. Das passt in allen 115 Rennen. Das Datum nicht verwenden: Las Vegas 2024 steht bei Jolpica auf dem 23.11., bei OpenF1 auf dem 24.11. (UTC).
- OpenF1: `start_lap` bis `end_lap` aus `track_status` sind die betroffenen Runden des Führenden.
- FastF1 2022: `track_status.Time` zuerst in die Runde des Führenden umrechnen (frühestes `Sector3SessionTime` je Runde).
- Getestet: Nach dem Anhängen der Phasen bleiben es 127.963 Zeilen, ohne Dubletten.

## OpenF1 (2023–2026)

Pro Rennen fünf Dateien. Alle Uhrzeiten sind UTC, alle Dauern Sekunden. Fahrer stehen nur als Startnummer darin.

### `laps`: eine Zeile pro Fahrer und Runde (104.280 Zeilen)

| Spalte | Bedeutung | leer |
|---|---|---|
| `driver_number`, `lap_number` | Schlüssel | 0 % |
| `date_start` | Beginn der Runde | 0,1 % |
| `duration_sector_1` / `_2` / `_3` | Sektorzeiten | 0,7 / 0,3 / 0,4 % |
| `lap_duration` | Rundenzeit; enthält bei roter Flagge die Standzeit (bis 2.626 s) | 0,3 % |
| `is_pit_out_lap` | Runde beginnt in der Box; auch beim Neustart nach roter Flagge | 0 % |
| `i1_speed`, `i2_speed`, `st_speed` | Tempo an Messpunkten, km/h | 15,3 / 1,2 / 8,2 % |

Es gibt **keine Position** und **keine Markierung der Runde, in der ein Auto in die Box fährt**. Meist ist es die Runde vor `is_pit_out_lap`.

### `position`: eine Zeile pro Positionsänderung (46.539 Zeilen)

`date`, `driver_number`, `position`. Kein Rundenbezug: Für den Stand am Rundenende nimmt man je Fahrer den letzten Eintrag bis zum Rundenende (`date_start` + `lap_duration`). Die Einträge beginnen schon vor dem Start, und vereinzelt kommt Position 23 bei 22 Autos vor.

### `race_control`: Meldungen der Rennleitung (10.458 Zeilen)

`date`, `lap_number`, `category`, `flag`, `scope` (Track, Sector, Driver), `sector`, `driver_number`, `message`. `qualifying_phase` ist immer leer. Viele Zeilen sind blaue Flaggen oder Untersuchungen.

Rote Flaggen stehen 2023–2025 in `flag`, 2026 nur in `message`.

### `session_result`: Endergebnis (1.903 Zeilen)

`position`, `driver_number`, `number_of_laps`, `points`, `dnf`, `dns`, `dsq`, `duration`, `gap_to_leader`.

- `position` ist bei 244 Zeilen leer, fast immer wegen Ausfall, Nichtstart oder Disqualifikation.
- Disqualifizierte haben auch keine `number_of_laps`.
- `gap_to_leader` mischt Sekunden und Text wie `+2 LAPS`.
- Strafen sind eingerechnet, deshalb kann das Ergebnis vom letzten Stand in `position` abweichen.

### `track_status`: Phasen ohne normales Rennen (136 Zeilen)

`status` (SC, VSC, RED), `start`, `start_lap`, `end`, `end_lap`. **Selbst abgeleitet** aus `race_control` durch `scripts/fetch_openf1.py`, keine Rohdaten. Eine leere Datei heißt: keine solche Phase. Die Runden sind die der Meldung; einzelne Autos können eine Runde versetzt sein.

## FastF1 (2022)

Pro Rennen drei Dateien. „Sitzungszeit“ sind Sekunden seit Beginn der Aufzeichnung, nicht seit Rennstart.

### `laps`: eine Zeile pro Fahrer und Runde (23.577 Zeilen)

| Spalte | Bedeutung | leer |
|---|---|---|
| `Driver`, `DriverNumber`, `Team` | Fahrer | 0 % |
| `LapNumber` | Runde | 0 % |
| `Position` | Position am Rundenende; leer meist in der letzten, nicht beendeten Runde | 0,2 % |
| `LapTime` | Rundenzeit; fehlt vor allem unter Safety Car | 2,2 % |
| `Sector1SessionTime` … `Sector3SessionTime` | Sitzungszeit am **Ende** des Sektors, **keine Sektordauer** | 2,4 / 0,2 / 0,3 % |
| `PitInTime`, `PitOutTime` | Sitzungszeit bei Boxeneinfahrt und -ausfahrt; nur bei Stopps gefüllt | 96,5 % |
| `TrackStatus` | Alle Codes, die in der Runde galten, aneinandergehängt: `124` = 1, 2 und 4. Als Text einlesen. | 0 % |
| `Compound`, `Stint` | Reifen, Stint | 1,4 / 0 % |

### `track_status`: eine Zeile pro Statuswechsel (306 Zeilen)

`Time` (Sitzungszeit), `Status`, `Message`. Codes: 1 frei, 2 Gelb, 4 Safety Car, 5 Rot, 6 VSC, 7 VSC endet.

### `rcm`: Meldungen der Rennleitung (1.998 Zeilen)

Wie `race_control`, aber mit anderen Spaltennamen (`Time`, `Lap`, `Flag`, `Message`, …). `Time` ist hier UTC-Uhrzeit, keine Sitzungszeit.

## Unterschiede zwischen den Quellen

| | FastF1 2022 | OpenF1 2023–2026 |
|---|---|---|
| Position | pro Runde | pro Änderung, mit Uhrzeit |
| Sektoren | Zeitpunkt am Sektorende | Dauer |
| Status | Codes in Sitzungszeit | Phasen in UTC mit Runden |
| Gelbe Flaggen | im Status enthalten | nur in `race_control` |
| Boxenstopp | Ein- und Ausfahrt | nur Runde nach dem Stopp |
| Fahrer | Kürzel und Nummer | nur Nummer |

## Streckenabdeckung

21 der 23 Rennen 2026 haben Vergleichsrennen. Die Zahlen sind die Rennnummern der Saison, Klammern heißen: laut `prereg.md` wegen anderem Layout ausgeschlossen.

| Strecke | `circuit_key` | 2022 | 2023 | 2024 | 2025 | 2026 | nutzbar 2022–25 |
|---|---|---|---|---|---|---|---|
| Melbourne | 10 | 3 | 3 | 3 | 1 | 1 | 4 |
| Shanghai | 49 | – | – | 5 | 2 | 2 | 2 |
| Suzuka | 46 | 18 | 16 | 4 | 3 | 3 | 4 |
| Miami | 151 | 5 | 5 | 6 | 6 | 4 | 4 |
| Montréal | 23 | 9 | 8 | 9 | 10 | 5 | 4 |
| Monaco | 22 | 7 | 6 | 8 | 8 | 6 | 4 |
| Barcelona | 15 | (6) | 7 | 10 | 9 | 7 | 3 |
| Spielberg | 19 | 11 | 9 | 11 | 11 | 8 | 4 |
| Silverstone | 2 | 10 | 10 | 12 | 12 | 9 | 4 |
| Spa-Francorchamps | 7 | 14 | 12 | 14 | 13 | 10 | 4 |
| Budapest | 4 | 13 | 11 | 13 | 14 | 11 | 4 |
| Zandvoort | 55 | 15 | 13 | 15 | 15 | 12 | 4 |
| Monza | 39 | 16 | 14 | 16 | 16 | 13 | 4 |
| Madrid | 153 | – | – | – | – | 14 | 0 |
| Baku | 144 | 8 | 4 | 17 | 17 | 15 | 4 |
| Kuala Lumpur (Sepang) | 12 | – | – | – | – | 16 | 0 |
| Marina Bay | 61 | (17) | 15 | 18 | 18 | 17 | 3 |
| Austin | 9 | 19 | 18 | 19 | 19 | 18 | 4 |
| Mexico City | 65 | 20 | 19 | 20 | 20 | 19 | 4 |
| São Paulo | 14 | 21 | 20 | 21 | 21 | 20 | 4 |
| Las Vegas | 152 | – | 21 | 22 | 22 | 21 | 3 |
| Lusail | 150 | – | 17 | 23 | 23 | 22 | 3 |
| Yas Marina | 70 | 22 | 22 | 24 | 24 | 23 | 4 |

Zusammen 78 Vergleichsrennen. Die Jolpica-Daten sind für alle vollständig. Nicht in der Tabelle, weil 2026 dort nicht gefahren wurde: Sakhir, Jeddah, Imola und Le Castellet.

## Bekannte Lücken

Sie betreffen bis auf Suzuka nur `laps` von OpenF1, nicht Jolpica.

| Rennen | Befund |
|---|---|
| Miami 2025 (OpenF1) | Runden 2–24 fehlen bei allen 19 Fahrern in `laps`, Runde 25 bei 9 davon; in Jolpica vollständig, `track_status` ist nicht betroffen |
| Monza 2023 | Runde 51 fehlt bei 7 Fahrern |
| Lusail 2026 | Runde 22 fehlt bei 8 Fahrern |
| Melbourne 2023 | Sektor 3 fehlt in 7,4 % der Runden, meist um die roten Flaggen |
| Las Vegas 2024 | In 17 Runden weicht die Sektorsumme rund 0,5 s von der Rundenzeit ab |
| Suzuka 2022 | Nur 28 von 53 Runden gefahren, knapp über der Ausschlussgrenze |

## Stolperfallen

1. **Startnummern sind nicht eindeutig.** Die 1 ist 2022–2025 Verstappen, 2026 Norris. Die 3 ist bis 2024 Ricciardo, 2026 Verstappen. Immer Jahr und Nummer zusammen verwenden.
2. **Ortsnamen wechseln:** Monaco/Monte Carlo, Miami/Miami Gardens, Yas Island/Yas Marina. Strecken über `circuit_id` aus Jolpica zuordnen, nicht über den Namen.
3. **Rennnummern** sind bei OpenF1 nach Datum vergeben. Sie stimmen für 2023–2026 mit Jolpica überein.
4. **Eine Runde zu viel (OpenF1, FastF1):** Manche Fahrer haben in `laps` eine Zeile mehr als Runden im Ergebnis, meist die nicht beendete Ausfallrunde.
5. **Neustarts sind nicht einheitlich markiert.** Runden hinter dem Safety Car nach einer roten Flagge fehlen in `track_status` meist (z. B. Suzuka 2022), in Monaco 2022 sind sie enthalten. Ebenso fehlen die Runden vor dem stehenden Start in Kuala Lumpur 2026.
