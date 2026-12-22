"""Natural depth against the fixed budget on the CT chest, switched live: glass,
parallax and eye separation for both, orbiting and zooming, then a clean stop.
Writes tests/rig.out.txt and probe/rig_*.png (left | right eye). Run with
DXR_PLUGIN_EXCLUSIVE=sim-display and DXR_DP_SIM_DISPLAY_OUTPUT=sbs."""
import math, os, time, traceback
import qt, slicer
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "rig.out.txt"); open(OUT, "w").close()
PROBE = os.path.join(os.path.dirname(HERE), "probe"); os.makedirs(PROBE, exist_ok=True)
def log(*a):
    with open(OUT, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
import DisplayXR as D
lg = D.DisplayXRLogic.instance()
def report(tag):
    vp = lg.vp
    if vp is None:
        log("FAIL", tag, "no session:", lg.error); return
    d = vp.depth(); a, b = (vp.last_eyes[i].pose for i in range(2))
    sep = math.dist((a.px, a.py, a.pz), (b.px, b.py, b.pz))
    lim = vp.depth_limits()
    log("%-16s %s glass %.0f mm of %.0f..%.0f | front %.3f %% behind %.3f %% of limits %.2f / %.2f | ipd %.3f, eyes %.1f mm apart | pairs %d drawn %d"
        % (tag, lg.rigName, vp.glass, *vp.content, d.front_pct, d.behind_pct, lim[0] * 100, lim[1] * 100, d.ipd_factor, sep, vp.pairs, vp.drawn()))
    log("   ", lg.depthText().replace("\n", " | "))
    vp.save_eyes(os.path.join(PROBE, "rig_%s.png" % tag))
def start():
    lg.medicalLayout(); lg.loadSample("CTChest", "CT-Chest-Contrast-Enhanced"); slicer.util.selectModule("DisplayXR")
    slicer.app.processEvents(); lg.start(); log("started", lg.active, repr(lg.error), lg.rigName, lg.depthPercent)
def cam(f):
    def g():
        c = lg.referenceCamera(); f(c); c.OrthogonalizeViewUp()
    return g
def box(on):
    slicer.modules.displayxr.widgetRepresentation().self().naturalBox.setChecked(on)
steps = [start, lambda: report("natural"), lambda: lg.setDepthPercent(100), lambda: report("natural100"),
         cam(lambda c: c.Azimuth(90)), lambda: report("natural100_side"),
         cam(lambda c: c.Dolly(2.5)), lambda: report("natural100_zoom"), cam(lambda c: (c.Dolly(0.4), c.Azimuth(-90))),
         lambda: box(False), lambda: report("budget"), lambda: box(True), lambda: report("natural_again")]
def run(i=0):
    try:
        if i < len(steps): steps[i]()
        else:
            lg.stop(); log("stopped", lg.active, repr(lg.error)); slicer.app.exit(0); return
    except Exception:
        log("FAIL", traceback.format_exc())
    qt.QTimer.singleShot(6000 if i == 0 else 1500, lambda: run(i + 1))
qt.QTimer.singleShot(1000, run)
