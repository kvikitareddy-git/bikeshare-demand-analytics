"""Create the README figure from the holdout data."""
from pathlib import Path
import sqlite3
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
with sqlite3.connect(ROOT / 'build/rides.db') as db:
    df = pd.read_sql_query("""SELECT hour, day_type, avg(rides) AS rides
        FROM eligible WHERE yr=2012 GROUP BY hour, day_type ORDER BY hour""", db)
    picks = dict(db.execute("SELECT segment, start_hour FROM candidates WHERE priority=1"))

ink, teal, orange, bg = '#0c3836', '#067c72', '#cd5718', '#f6f8f4'
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True, facecolor=bg)
fig.subplots_adjust(left=.065, right=.972, top=.715, bottom=.185, wspace=.13)
fig.text(.047,.91,'SPOKE    /    CAPITAL BIKESHARE                                       2012     •     WASHINGTON, DC',
         size=9, color=teal, weight='bold')
fig.text(.046,.799,'When should a three-hour support shift start?', size=22, color=ink, weight='bold')
for ax, key, label, color in zip(axes, ['Workday', 'Weekend or holiday'],
                                 ['Workdays', 'Weekends and holidays'], [teal, orange]):
    data = df[df.day_type == key]
    start = picks[key]
    ax.set_facecolor(bg)
    ax.set_axisbelow(True)
    ax.set_ylim(0,740)
    ax.set_xlim(-.6,23.6)
    ax.set_xticks(range(0,24,3),[f'{x:02}:00' for x in range(0,24,3)])
    ax.set_yticks([0,200,400,600])
    ax.yaxis.set_major_formatter(StrMethodFormatter('{x:.0f}'))
    ax.tick_params(labelsize=9, colors='#45615d', length=0, pad=8)
    ax.grid(axis='y', color='#d8e4e1', lw=.7)
    ax.spines[:].set_visible(False)
    ax.bar(data.hour, data.rides, width=.77, color=[color if start<=h<start+3 else '#b1c9c4' for h in data.hour])
    ax.text(0,1.04,label, transform=ax.transAxes, fontsize=13, color=ink, weight='bold')
    ax.text(1,1.04,f'{start:02}:00 – {start+3:02}:00', transform=ax.transAxes, ha='right',
            fontsize=13, color=color, weight='bold')
fig.text(.047,.045,'Mean rides per hour on 350 complete days. Highlighted shifts were selected using 2011 data.',
         color='#47655e', fontsize=10)
fig.text(.968,.045,'Source  /  UCI Bike Sharing', color='#47655e', fontsize=9, ha='right')
fig.savefig(ROOT / 'reports/coverage.png', dpi=130)
