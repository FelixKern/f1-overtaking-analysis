"""Download race data (laps, track status, race control messages) via FastF1.

Usage:  pip install "fastf1==3.7.*" pandas
        python fetch_fastf1.py 2022

Only for 2022: from 2023 on, use fetch_openf1.py.

Resumable: races that already have all three CSVs are skipped, so the script
can simply be started again after a rate-limit stop or a crash.
"""
import sys
import time
from pathlib import Path

import fastf1
import pandas as pd
from fastf1.req import RateLimitExceededError

CACHE = Path("fastf1_cache")   # add to .gitignore
OUT = Path("data/raw/fastf1")
LAP_COLS = ["Driver", "DriverNumber", "Team", "LapNumber", "Position", "LapTime",
            "Sector1SessionTime", "Sector2SessionTime", "Sector3SessionTime",
            "PitInTime", "PitOutTime", "TrackStatus", "Compound", "Stint"]


def to_seconds(df: pd.DataFrame) -> pd.DataFrame:
    """Timedelta columns -> float seconds, so the CSVs are readable everywhere."""
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_timedelta64_dtype(df[c]):
            df[c] = df[c].dt.total_seconds()
    return df


def fetch_race(year: int, rnd: int) -> dict:
    stem = OUT / f"{year}_{rnd:02d}"
    files = {k: Path(f"{stem}_{k}.csv") for k in ("laps", "track_status", "rcm")}
    session = fastf1.get_session(year, rnd, "R")
    if not all(f.exists() for f in files.values()):
        session.load(laps=True, telemetry=False, weather=False, messages=True)
        laps = session.laps[[c for c in LAP_COLS if c in session.laps.columns]]
        to_seconds(laps).to_csv(files["laps"], index=False)
        to_seconds(session.track_status).to_csv(files["track_status"], index=False)
        to_seconds(session.race_control_messages).to_csv(files["rcm"], index=False)
    ev = session.event
    return {"year": year, "round": rnd, "event": ev["EventName"],
            "location": ev["Location"], "country": ev["Country"],
            "date": ev["EventDate"].date()}


def main(years: list[int]) -> None:
    CACHE.mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(CACHE))
    races, failed = [], []
    for year in years:
        schedule = fastf1.get_event_schedule(year, include_testing=False)
        past = schedule[schedule["EventDate"] < pd.Timestamp.now()]
        for rnd in past["RoundNumber"]:
            while True:
                try:
                    races.append(fetch_race(year, int(rnd)))
                    print(f"ok    {year} R{rnd:02d}")
                    break
                except RateLimitExceededError:
                    print("rate limit hit, waiting 15 min ...")
                    time.sleep(15 * 60)
                except Exception as e:  # missing/broken data for one race: log, go on
                    print(f"FAIL  {year} R{rnd:02d}: {e}")
                    failed.append({"year": year, "round": int(rnd), "error": str(e)})
                    break
    pd.DataFrame(races).to_csv(OUT / "races.csv", index=False)
    pd.DataFrame(failed).to_csv(OUT / "failed.csv", index=False)
    (OUT / "MANIFEST.txt").write_text(
        f"fastf1 {fastf1.__version__}\ndownloaded {pd.Timestamp.now():%Y-%m-%d %H:%M}\n"
        f"years {years}\nraces ok {len(races)}, failed {len(failed)}\n")


if __name__ == "__main__":
    main([int(y) for y in sys.argv[1:]] or [2022])
