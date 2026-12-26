"""Rebuild the local BI mart, audit, SQL extracts and offline dashboard."""
import argparse
import hashlib
import json
import sqlite3
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/hour.csv'
OUT = ROOT / 'reports'
MIRROR = ('https://raw.githubusercontent.com/udacity/deep-learning-v2-pytorch/'
          'master/project-bikesharing/Bike-Sharing-Dataset/hour.csv')
DIGEST = 'e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f'
FIELDS = 'instant dteday yr mnth hr holiday weekday workingday weathersit casual registered cnt'.split()


def source(refresh=False):
    if refresh:
        with urllib.request.urlopen(MIRROR, timeout=45) as response:
            payload = response.read()
    else:
        payload = RAW.read_bytes()
    if hashlib.sha256(payload).hexdigest() != DIGEST:
        raise ValueError('Unrecognized source bytes. Review the source version and line endings.')
    if refresh:
        RAW.write_bytes(payload)
    return pd.read_csv(RAW, usecols=FIELDS)


def clean(raw):
    """Validate fields used for reporting. Reject ambiguous keys or impossible ride splits."""
    frame = raw[FIELDS].copy()
    frame['dteday'] = pd.to_datetime(frame.dteday.astype(str).str.strip(), format='%Y-%m-%d')
    for field in set(FIELDS) - {'dteday'}:
        v = pd.to_numeric(frame[field], errors='raise')
        if v.isna().any() or (v % 1 != 0).any():
            raise ValueError(f'Expected a nonmissing integer in {field}')
        frame[field] = v.astype('int64')
    n = len(frame)
    frame = frame.drop_duplicates().sort_values(['dteday', 'hr']).reset_index(drop=True)
    if frame.empty or frame.dteday.isna().any():
        raise ValueError('Missing dates')
    if frame.duplicated(['dteday', 'hr']).any() or frame.instant.duplicated().any():
        raise ValueError('Conflicting source ID or date and hour')
    for field, low, high in [('hr', 0, 23), ('weathersit', 1, 4), ('holiday', 0, 1),
                             ('workingday', 0, 1), ('yr', 0, 1)]:
        if not frame[field].between(low, high).all():
            raise ValueError(f'Out of range {field}')
    t = frame.dteday.dt
    if not ((t.year == frame.yr + 2011) & (t.month == frame.mnth) &
            ((t.weekday + 1) % 7 == frame.weekday)).all():
        raise ValueError('Inconsistent calendar fields')
    if (frame.groupby('dteday').holiday.nunique() != 1).any() or not (
            frame.workingday == ((t.weekday < 5) & (frame.holiday == 0))).all():
        raise ValueError('Inconsistent day type')
    if (frame[['casual', 'registered']] < 0).any().any() or not (
            frame.casual + frame.registered == frame.cnt).all():
        raise ValueError('Ride totals do not reconcile')
    dates = pd.date_range('2011-01-01', '2012-12-31')
    counts = frame.groupby('dteday').size().reindex(dates, fill_value=0)
    if (counts == 0).any():
        raise ValueError('At least one whole date is missing')
    audit = dict(source_rows=n, duplicates_removed=n-len(frame), observed_hours=len(frame),
                 calendar_slots=len(dates)*24, absent_slots=int((24-counts).sum()),
                 complete_days=int((counts == 24).sum()), partial_days=int((counts < 24).sum()),
                 total_rides=int(frame.cnt.sum()), casual=int(frame.casual.sum()),
                 registered=int(frame.registered.sum()))
    rides = pd.DataFrame(dict(day=t.strftime('%Y-%m-%d'), yr=t.year, hour=frame.hr,
        day_type=frame.workingday.map({1: 'Workday', 0: 'Weekend or holiday'}),
        weather=frame.weathersit.map({1: 'Clear or partly cloudy', 2: 'Mist or cloud',
                                      3: 'Light precipitation', 4: 'Severe weather'}),
        casual=frame.casual, registered=frame.registered, rides=frame.cnt))
    return rides, audit


def build_db(db, rides):
    db.executescript("""
        DROP VIEW IF EXISTS monthly_test;
        DROP VIEW IF EXISTS comparison;
        DROP VIEW IF EXISTS scores;
        DROP VIEW IF EXISTS candidates;
        DROP VIEW IF EXISTS eligible;
        DROP VIEW IF EXISTS hourly_profile;
        DROP VIEW IF EXISTS by_month;
        DROP TABLE IF EXISTS rides;
        CREATE TABLE rides (
            day TEXT NOT NULL, yr INTEGER NOT NULL, hour INTEGER NOT NULL CHECK(hour BETWEEN 0 AND 23),
            day_type TEXT NOT NULL, weather TEXT NOT NULL, casual INTEGER NOT NULL CHECK(casual>=0),
            registered INTEGER NOT NULL CHECK(registered>=0), rides INTEGER NOT NULL,
            PRIMARY KEY (day,hour), CHECK (casual+registered=rides)
        );
    """)
    rides.to_sql('rides', db, if_exists='append', index=False)
    db.executescript((ROOT / 'sql/analysis.sql').read_text(encoding='utf8'))


def export(db, audit):
    OUT.mkdir(exist_ok=True)
    for name in ['by_month', 'hourly_profile', 'candidates', 'comparison', 'monthly_test']:
        df = pd.read_sql_query(f'SELECT * FROM {name}', db)
        df.to_csv(OUT / f'{name}.csv', index=False, lineterminator='\n')
    (OUT / 'quality.json').write_text(json.dumps(audit, indent=2) + '\n', encoding='utf8')
    # A compact numeric extract keeps the downloadable HTML self-contained.
    rows = db.execute("""SELECT yr, CAST(substr(day,6,2) AS INTEGER),
        (CAST(strftime('%w', day) AS INTEGER)+6)%7, day_type='Workday', hour,
        COUNT(*), SUM(casual), SUM(registered)
        FROM rides GROUP BY 1,2,3,4,5 ORDER BY 1,2,3,4,5""").fetchall()
    scores = pd.read_sql_query('SELECT * FROM comparison', db).to_dict('records')
    picks = dict(db.execute('SELECT segment,start_hour FROM candidates WHERE priority=1'))
    web = ROOT / 'dashboard'
    payload = dict(rows=rows, audit=audit, scores=scores, picks=picks)
    html = (web / 'template.html').read_text(encoding='utf8')
    for token, content in [('/*STYLE*/', (web/'style.css').read_text(encoding='utf8')),
                           ('/*DATA*/', json.dumps(payload, separators=(',', ':'))),
                           ('/*SCRIPT*/', (web/'app.js').read_text(encoding='utf8'))]:
        html = html.replace(token, content)
    (OUT / 'dashboard.html').write_text(html, encoding='utf8')
    print(json.dumps(audit, indent=2))
    print(picks)
    print(pd.DataFrame(scores).to_string(index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh', action='store_true', help='Download and verify the original CSV')
    args = parser.parse_args()
    clean_rows, metrics = clean(source(args.refresh))
    build = ROOT / 'build'
    build.mkdir(exist_ok=True)
    clean_rows.to_csv(build / 'rides.csv', index=False)
    with sqlite3.connect(build / 'rides.db') as conn:
        build_db(conn, clean_rows)
        export(conn, metrics)
