"""Staged RSS measurement for Render memory audit (Task 13.16.1)."""
import os, sys, time, json
import psutil

proc = psutil.Process()

def rss(tag):
    m = proc.memory_info()
    print(f"{tag:35s} RSS={m.rss/1e6:8.1f} MB  peak={getattr(proc,'_peak',0)/1e6:8.1f} MB", flush=True)
    return m.rss

rss("1. python startup")
import gradio  # noqa
rss("2a. + gradio import")
from app.dashboard import build_dashboard  # noqa
rss("2b. + app imports")
demo = build_dashboard()
rss("3. dashboard build")
from app import data, models, experiments  # noqa
rss("4a. + module imports")
data.athletes(); data.medallists(); data.medals(); data.medals_total()
data.events(); data.nocs(); data.schedules(); data.venues()
data.venue_coordinates()
rss("4b. + datasets loaded")
X, err = models.build_features(age=22, height=165, gender="Female",
    country_code="USA", discipline="Artistic Gymnastics",
    function="Athlete", n_events=3)
assert err is None
r = models.predict("b", X)
rss(f"5. model B predict p={r['probability']:.3f}")
t = time.time(); rA = models.predict("a", X)
rss(f"6+7. model A load+predict p={rA['probability']:.3f} ({time.time()-t:.1f}s)")
for i in range(5):
    models.predict("a", X)
rss("8. +5 repeated model A predicts")
# peak via children? use ru_maxrss equivalent on windows: peak working set
print("peak_wset MB:", proc.memory_info().peak_wset/1e6 if hasattr(proc.memory_info(),'peak_wset') else 'n/a')
