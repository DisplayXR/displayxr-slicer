"""Eye pairs per second on the CT chest while the camera turns, with the eyes at
the size the runtime wants and at full size (lean on / off), switched live.
Writes tests/speed.out.txt and probe/speed_*.png."""
import os, time, traceback
import qt, slicer, vtk
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "speed.out.txt"); open(OUT, "w").close()
PROBE = os.path.join(os.path.dirname(HERE), "probe"); os.makedirs(PROBE, exist_ok=True)
def log(*a):
    with open(OUT, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
import DisplayXR as D
lg = D.DisplayXRLogic.instance()
def grab(name):
    f = vtk.vtkWindowToImageFilter(); f.SetInput(lg.vp.rw); f.ReadFrontBufferOff(); f.ShouldRerenderOff(); f.Update()
    w = vtk.vtkPNGWriter(); w.SetFileName(os.path.join(PROBE, name)); w.SetInputConnection(f.GetOutputPort()); w.Write()
turn = qt.QTimer(); turn.setInterval(16); turn.timeout.connect(lambda: lg.referenceCamera().Azimuth(1))
def leg(lean, moving, seconds, done):
    vp = lg.vp; vp.lean = lean
    if moving: turn.start()
    def begin():
        t, n = time.time(), vp.pairs
        def end():
            turn.stop()
            vols = [vp._main_renderer().GetVolumes().GetItemAsObject(i).GetVisibility() for i in range(vp._main_renderer().GetVolumes().GetNumberOfItems())]
            log("lean %-5s %-7s %.1f pairs/s | eye %s | drawn %d | volumes visible %s | %s" % (lean, "turning" if moving else "still", (vp.pairs - n) / (time.time() - t),
                vp.last_pair[0].shape[1::-1], vp.drawn(), vols, vp.status()))
            vp.save_eyes(os.path.join(PROBE, "speed_%s_%s.png" % (lean, moving))); grab("speed_view_%s_%s.png" % (lean, moving)); done()
        qt.QTimer.singleShot(int(seconds * 1000), end)
    qt.QTimer.singleShot(700, begin)
legs = [(False, True), (True, True), (False, True), (True, True), (True, False)]
def nxt():
    if legs: leg(*legs.pop(0), 4, nxt)
    else:
        lg.stop(); log("stopped", lg.active, repr(lg.error))
        v = lg.threeDWidget().threeDView().renderWindow().GetRenderers().GetFirstRenderer().GetVolumes()
        log("volume visible after stop", v.GetItemAsObject(0).GetVisibility()); slicer.app.exit(0)
def go():
    try:
        mw = slicer.util.mainWindow(); mw.showMaximized()
        lg.medicalLayout(); lg.loadSample("CTChest", "CT-Chest-Contrast-Enhanced"); slicer.util.selectModule("DisplayXR")
        lg.start(); log("start", lg.active, repr(lg.error)); qt.QTimer.singleShot(3000, nxt)
    except Exception: log("FAIL", traceback.format_exc())
qt.QTimer.singleShot(1000, go)
