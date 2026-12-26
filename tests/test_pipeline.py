import base64
import json
import re
import sqlite3
import unittest
import zlib
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import pandas as pd

from src.pipeline import ROOT, build_db, clean, source


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = source()
        cls.rides, cls.audit = clean(cls.raw)
        cls.db = sqlite3.connect(':memory:')
        build_db(cls.db, cls.rides)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_source_reconciles(self):
        self.assertEqual(self.audit['observed_hours'], 17379)
        self.assertEqual(self.audit['total_rides'], 3292679)
        self.assertEqual(self.audit['absent_slots'], 165)
        self.assertEqual(self.audit['complete_days'], 655)
        self.assertEqual(self.db.execute("SELECT SUM(rides) FROM by_month").fetchone()[0], 3292679)

    def test_duplicate_cleanup(self):
        rows, audit = clean(pd.concat([self.raw, self.raw.iloc[:2]]))
        self.assertEqual(audit['duplicates_removed'], 2)
        pd.testing.assert_frame_equal(rows, self.rides)

    def test_conflict_stops_pipeline(self):
        extra = self.raw.iloc[:1].copy()
        extra['registered'] += 1
        extra['cnt'] += 1
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            clean(pd.concat([self.raw, extra]))

    def test_bad_fields(self):
        for name, val in [('hr', 24), ('casual', -1), ('cnt', 0), ('instant', None),
                          ('registered', 3.5), ('workingday', 1), ('weekday', 0),
                          ('dteday', 'wrong'), ('weathersit', 7)]:
            edited = self.raw.copy()
            edited[name] = edited[name].astype(object)
            edited.loc[0, name] = val
            with self.subTest(name=name), self.assertRaises(ValueError):
                clean(edited)

    def test_complete_days_and_windows(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM eligible').fetchone()[0], 655*24)
        self.assertEqual(self.db.execute('SELECT count(*) FROM candidates').fetchone()[0], 22*3)
        picks = dict(self.db.execute('SELECT segment,start_hour FROM candidates WHERE priority=1'))
        self.assertEqual(picks, {'Workday': 17, 'Weekend or holiday': 12, 'All days': 17})

    def test_scores_against_raw(self):
        d = self.raw
        x = d[(d.yr == 1) & (d.groupby('dteday').hr.transform('size') == 24)]
        fixed = int(x.loc[x.hr.between(17, 19), 'cnt'].sum())
        split = int(x.loc[(x.workingday.eq(1) & x.hr.between(17, 19)) |
                          (x.workingday.eq(0) & x.hr.between(12, 14)), 'cnt'].sum())
        row = self.db.execute("SELECT days,total,fixed,tailored,difference,days_ahead FROM comparison "
                              "WHERE segment='All days'").fetchone()
        self.assertEqual(row, (350, int(x.cnt.sum()), fixed, split, 39727, 105))

    def test_no_lookahead(self):
        # Even an extreme shift in test-year demand must leave training choices unchanged.
        changed = self.rides.copy()
        mask = (changed.yr == 2012) & (changed.hour == 0)
        changed.loc[mask, ['casual', 'rides']] += 50000
        other = sqlite3.connect(':memory:')
        try:
            build_db(other, changed)
            sql = 'SELECT * FROM candidates ORDER BY segment, priority'
            self.assertEqual(self.db.execute(sql).fetchall(), other.execute(sql).fetchall())
        finally:
            other.close()

    def test_rolling_year_comparison(self):
        rows = self.db.execute("SELECT month,yoy_pct FROM by_month ORDER BY month").fetchall()
        self.assertEqual(len(rows), 24)
        self.assertTrue(all(v is None for _, v in rows[:12]))
        self.assertEqual(rows[12], ('2012-01', 135.21))

    def test_dashboard_grain_and_filters(self):
        html = (ROOT/'reports/dashboard.html').read_text(encoding='utf8')
        data = json.loads(re.search(r'const DATA=(.+);', html).group(1))
        self.assertEqual(data['audit'], self.audit)
        for year in [0, 2011, 2012]:
            for work in [None, 0, 1]:
                rows = [r for r in data['rows'] if (not year or r[0] == year)
                        and (work is None or r[3] == work)]
                d = self.raw if not year else self.raw[self.raw.yr == year-2011]
                d = d if work is None else d[d.workingday == work]
                self.assertEqual(sum(r[5] for r in rows), len(d))
                self.assertEqual(sum(r[6]+r[7] for r in rows), int(d.cnt.sum()))

    def test_powerbi_data_and_bindings(self):
        pbi = ROOT / 'powerbi'
        model = json.loads((pbi/'Spoke.SemanticModel/model.bim').read_text(encoding='utf8'))
        table = model['model']['tables'][0]
        names = {p['name'] for p in table['columns'] + table['measures']}
        m = table['partitions'][0]['source']['expression'][1]
        decoded = json.loads(zlib.decompress(base64.b64decode(m.split('"')[1]), -15))
        self.assertEqual(sum(r[4] for r in decoded), 17379)
        self.assertEqual(sum(r[5]+r[6] for r in decoded), 3292679)
        visuals = list(pbi.rglob('visual.json'))
        self.assertEqual(len(visuals), 8)
        for path in visuals:
            state = json.loads(path.read_text(encoding='utf8'))['visual']['query']['queryState']
            for role in state.values():
                for p in role['projections']:
                    self.assertIn(p['nativeQueryRef'], names)

    def test_excel_export(self):
        with ZipFile(ROOT/'reports/Shift-coverage.xlsx') as file:
            root = ET.fromstring(file.read('xl/worksheets/sheet1.xml'))
            for addr, val in [('H12', 39727), ('E12', 1999170), ('D11', 12), ('F12', 528709),
                              ('G12', 568436), ('H22', 38180)]:
                cell = root.find(f'.//{{*}}c[@r="{addr}"]')
                self.assertIsNotNone(cell.find('{*}f'))
                self.assertEqual(float(cell.find('{*}v').text), val)
            self.assertIn(b'https://doi.org/10.24432/C5W894',
                          file.read('xl/worksheets/_rels/sheet3.xml.rels'))


if __name__ == '__main__':
    unittest.main()
