"""Download race data (laps, positions, race control, results) via OpenF1.

Usage:  pip install pandas
        python scripts/fetch_openf1.py 2023 2024 2025 2026

OpenF1 starts in 2023; for 2022 use fetch_fastf1.py.
Grands Prix only: sprints and cancelled races are skipped.
Resumable: files that already exist are not downloaded again.
Exits with code 1 if any race failed (see failed_<year>.csv).
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

API = "https://api.openf1.org/v1/"
OUT = Path(__file__).resolve().parent.parent / "data/raw/openf1"
MIN_INTERVAL = 2.05  # seconds between requests; the free API allows 30 per minute
RETRIES = 5
ENDPOINTS = ("laps", "position", "race_control", "session_result")
RACE_COLS = ["year", "round", "session_key", "circuit_key", "circuit_short_name",
             "location", "country_name", "date_start"]

_last_request = 0.0


def get(endpoint: str, **params) -> list[dict]:
    """One rate-limited request; retries on 429, server and network errors."""
    global _last_request
    url = f"{API}{endpoint}?{urllib.parse.urlencode(params)}"
    for attempt in range(1, RETRIES + 1):
        time.sleep(max(0.0, MIN_INTERVAL - (time.monotonic() - _last_request)))
        _last_request = time.monotonic()
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = json.load(r)
            if not isinstance(data, list) or not data:
                raise ValueError(f"no data for {url}")
            return data
        except urllib.error.HTTPError as e:
            if (e.code != 429 and e.code < 500) or attempt == RETRIES:
                raise RuntimeError(f"HTTP {e.code} for {url}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == RETRIES:
                raise RuntimeError(f"{e} for {url}") from e
        time.sleep(10 * attempt)
    raise AssertionError("unreachable")


def write_csv(df: pd.DataFrame, path: Path) -> None:
    """Write via a temp file, so an aborted run never leaves half a CSV."""
    tmp = path.with_suffix(".tmp")
    df.to_csv(tmp, index=False)
    tmp.replace(path)


def track_status(rcm: pd.DataFrame) -> pd.DataFrame:
    """SC, VSC and red flag periods, derived from the race control messages.

    Red flags are marked in `flag` in some seasons (e.g. 2023), but only in the
    message text in others (2026, `flag` is empty), so both are checked.
    TRACK CLEAR is sent while the race is still suspended, so a red flag ends
    only when the session is started again. SC/VSC end with TRACK CLEAR (or a
    red flag). Messages after the chequered flag are ignored.
    """
    periods, current = [], None
    rcm = rcm.sort_values("date", key=lambda s: pd.to_datetime(s, format="ISO8601"),
                          kind="stable")

    def close(row):
        periods.append({**current, "end": row["date"], "end_lap": row["lap_number"]})

    for _, row in rcm.iterrows():
        msg = str(row["message"]).upper()
        status = None
        if row["flag"] == "RED" or msg.startswith("RED FLAG"):
            status = "RED"
        elif row["category"] == "SafetyCar" and "DEPLOYED" in msg:
            status = "VSC" if "VSC" in msg or "VIRTUAL" in msg else "SC"

        if status and current and current["status"] == status == "RED":
            continue  # same suspension, reported twice
        if status:
            if current:
                close(row)
            current = {"status": status, "start": row["date"],
                       "start_lap": row["lap_number"]}
        elif current:
            if current["status"] == "RED":
                over = "SESSION STARTED" in msg
            else:
                over = row["scope"] == "Track" and row["flag"] in ("CLEAR", "GREEN")
            if over or row["flag"] == "CHEQUERED":
                close(row)
                current = None
        if row["flag"] == "CHEQUERED":
            break
    if current:
        periods.append({**current, "end": None, "end_lap": None})
    return pd.DataFrame(periods, columns=["status", "start", "start_lap", "end", "end_lap"])


def fetch_race(year: int, rnd: int, session_key: int) -> None:
    files = {e: OUT / f"{year}_{rnd:02d}_{e}.csv" for e in ENDPOINTS}
    for endpoint, path in files.items():
        if not path.exists():
            df = pd.DataFrame(get(endpoint, session_key=session_key))
            # mini-sector colour codes: lists, not needed here
            df = df.drop(columns=[c for c in df if c.startswith("segments_")])
            write_csv(df, path)
    write_csv(track_status(pd.read_csv(files["race_control"])),
              OUT / f"{year}_{rnd:02d}_track_status.csv")


def fetch_year(year: int) -> tuple[int, int]:
    sessions = pd.DataFrame(get("sessions", year=year, session_name="Race"))
    ended = pd.to_datetime(sessions["date_end"], format="ISO8601", utc=True)
    sessions = sessions[ended < pd.Timestamp.now(tz="UTC")]
    if "is_cancelled" in sessions:
        sessions = sessions[~sessions["is_cancelled"].fillna(False).astype(bool)]
    races = sessions.sort_values("date_start").reset_index(drop=True)
    races["round"] = races.index + 1  # OpenF1 has no round number: order by date

    failed = []
    for race in races.itertuples():
        try:
            fetch_race(year, race.round, race.session_key)
            print(f"ok    {year} R{race.round:02d} {race.location}", flush=True)
        except Exception as e:  # one broken race: log it, go on with the next
            print(f"FAIL  {year} R{race.round:02d} {race.location}: {e}", flush=True)
            failed.append({"year": year, "round": race.round, "error": str(e)})
    write_csv(races[RACE_COLS], OUT / f"races_{year}.csv")
    write_csv(pd.DataFrame(failed, columns=["year", "round", "error"]),
              OUT / f"failed_{year}.csv")
    (OUT / f"MANIFEST_{year}.txt").write_text(
        f"source {API}\nlast run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC\n"
        f"races ok {len(races) - len(failed)}, failed {len(failed)}\n")
    return len(races), len(failed)


def main(years: list[int]) -> int:
    if min(years) < 2023:
        print("OpenF1 has no data before 2023; use fetch_fastf1.py for 2022.")
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    any_failed = False
    for year in years:
        total, failed = fetch_year(year)
        print(f"{year}: {total - failed} of {total} races ok")
        any_failed |= failed > 0 or total == 0
    return int(any_failed)


if __name__ == "__main__":
    sys.exit(main([int(y) for y in sys.argv[1:]] or [2023, 2024, 2025, 2026]))
