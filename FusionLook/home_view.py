# Fusion-style home view. Part of the FusionLook add-on.
#
# Each 3D view gets a small house button next to the navigation cube, as in Fusion:
#   click            -> go to this document's home view
#   right-click      -> Go Home / Set Current View as Home / Reset Home
# The same three commands are in the View menu and the 3D view's right-click menu, and the Home key goes home.
#
# The home view is kept per document, inside the .FCStd file (document Meta data), so it travels with the model.
# A document without a saved home view behaves exactly like FreeCAD's own Home (default orientation, fit all).
import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui, QtWidgets

KEY = 'FusionLook_HomeView'
HEADER = '#Inventor V2.1 ascii\n\n'
BUTTON = 'FusionLookHomeButton'
VIEW = 'User parameter:BaseApp/Preferences/View'
CUBE = 'User parameter:BaseApp/Preferences/NaviCube'
_anim = None


# ---- storing the home view in the document --------------------------------------------------------------------
def _pack(cam):
    """Camera text from getCamera(), on one line without the header (document meta data loses line breaks)."""
    lines = [l for l in cam.splitlines() if l.strip() and not l.lstrip().startswith('#')]
    return ' '.join(l.strip() for l in lines)


def saved(doc):
    try: return (doc.Meta or {}).get(KEY, '')
    except Exception: return ''


def _store(doc, value):
    meta = dict(doc.Meta or {})
    if value: meta[KEY] = value
    else: meta.pop(KEY, None)
    doc.Meta = meta


def _view():
    try:
        v = Gui.activeView()
        if v is not None and hasattr(v, 'getCamera'): return v
    except Exception:
        pass
    return None


def set_home(view=None, doc=None):
    view = view or _view()
    if view is None: return False
    doc = doc or App.ActiveDocument
    _store(doc, _pack(view.getCamera()))
    App.Console.PrintMessage('Home view set for %s\n' % doc.Label)
    return True


def reset_home(doc=None):
    doc = doc or App.ActiveDocument
    if doc is not None and saved(doc):
        _store(doc, '')
        App.Console.PrintMessage('Home view reset for %s\n' % doc.Label)


def _default_home(view):
    """FreeCAD's own Home: the default orientation from the preferences, then fit all."""
    orient = App.ParamGet(VIEW).GetString('NewDocumentCameraOrientation', 'Top')
    try: view.viewDefaultOrientation(orient, 0)
    except Exception: view.viewIsometric()
    view.fitAll()


def go_home(view=None, doc=None):
    view = view or _view()
    if view is None: return
    doc = doc or App.ActiveDocument
    home = saved(doc) if doc is not None else ''
    if not home:
        _default_home(view); return
    target = HEADER + home
    if not (App.ParamGet(VIEW).GetBool('UseNavigationAnimations', True) and _animate(view, target)):
        view.setCamera(target)


# ---- smooth move to the home view ---------------------------------------------------------------------------
def _read_camera(text):
    from pivy import coin
    inp = coin.SoInput(); inp.setBuffer(text)
    root = coin.SoDB.readAll(inp)
    if root is None: return None
    for i in range(root.getNumChildren()):
        c = root.getChild(i)
        if c.isOfType(coin.SoCamera.getClassTypeId()): return c
    return None


def _xyz(v):
    return tuple(v.getValue()) if hasattr(v, 'getValue') else tuple(v)


def _animate(view, target, ms=350, frames=18):
    """Glide the camera to the target. Returns False when it cannot (the caller then jumps)."""
    global _anim
    try:
        from pivy import coin
        cam = view.getCameraNode(); goal = _read_camera(target)
        if cam is None or goal is None or cam.getTypeId() != goal.getTypeId(): return False
        height = 'height' if hasattr(cam, 'height') and hasattr(goal, 'height') else None
        p0, p1 = _xyz(cam.position.getValue()), _xyz(goal.position.getValue())
        r0, r1 = cam.orientation.getValue(), goal.orientation.getValue()
        f0, f1 = cam.focalDistance.getValue(), goal.focalDistance.getValue()
        h0, h1 = (cam.height.getValue(), goal.height.getValue()) if height else (0, 0)
        if _anim is not None: _anim.stop()
        step = [0]
        timer = QtCore.QTimer(); timer.setInterval(max(1, ms // frames))

        def tick():
            step[0] += 1
            t = min(1.0, step[0] / float(frames)); t = t * t * (3 - 2 * t)     # ease in and out
            try:
                cam.position.setValue(*[a + (b - a) * t for a, b in zip(p0, p1)])
                cam.orientation.setValue(coin.SbRotation.slerp(r0, r1, t))
                cam.focalDistance.setValue(f0 + (f1 - f0) * t)
                if height: cam.height.setValue(h0 + (h1 - h0) * t)
            except Exception:
                step[0] = frames
            if step[0] >= frames:
                timer.stop()
                try: view.setCamera(target)                 # land exactly on the saved camera
                except Exception: pass
        timer.timeout.connect(tick); _anim = timer; timer.start()
        return True
    except Exception:
        return False


# ---- commands ---------------------------------------------------------------------------------------------------
def _has_view():
    return _view() is not None and App.ActiveDocument is not None


class _GoHome:
    def GetResources(self):
        return {'MenuText': 'Go Home', 'Accel': 'Home', 'Pixmap': _icon_path(),
                'ToolTip': "Go to this document's home view (set it with Set Current View as Home)"}

    def Activated(self): go_home()

    def IsActive(self): return _has_view()


class _SetHome:
    def GetResources(self):
        return {'MenuText': 'Set Current View as Home', 'ToolTip': 'Make the current view the home view of this document (saved with the file)'}

    def Activated(self):
        set_home(); _refresh_tips()

    def IsActive(self): return _has_view()


class _ResetHome:
    def GetResources(self):
        return {'MenuText': 'Reset Home', 'ToolTip': "Forget this document's home view; Home goes back to FreeCAD's default view"}

    def Activated(self):
        reset_home(); _refresh_tips()

    def IsActive(self): return _has_view() and bool(saved(App.ActiveDocument))


class _Manipulator:
    """Put the three commands in the View menu (under Fullscreen) and at the top of the 3D view's right-click menu.
    (FreeCAD 1.1 only finds menu items one level deep, so they cannot go inside the Standard views submenu.)"""

    def modifyMenuBar(self):
        return [{'insert': c, 'menuItem': 'Std_MainFullscreen', 'after': ''}
                for c in ('FusionLook_ResetHome', 'FusionLook_SetHome', 'FusionLook_GoHome', 'Separator')]

    def modifyContextMenu(self, recipient):
        if recipient != 'View': return []
        return [{'insert': c, 'menuItem': 'Std_ViewFitAll'}
                for c in ('FusionLook_GoHome', 'FusionLook_SetHome', 'FusionLook_ResetHome', 'Separator')]


def take_home_key():
    """FreeCAD's own Home command also uses the Home key. Give the key to Go Home instead (only for this session;
    FreeCAD creates the menu entries late, so this is re-run from FusionLook's timer)."""
    try:
        ours = Gui.Command.get('FusionLook_GoHome').getAction() or []
        if not ours: return False
        for a in Gui.Command.get('Std_ViewHome').getAction() or []:
            if a.shortcut().toString() == 'Home': a.setShortcut(QtGui.QKeySequence())
        for a in ours:
            if a.shortcut().toString() != 'Home': a.setShortcut(QtGui.QKeySequence('Home'))
        return True
    except Exception:
        return False


# ---- the house button next to the navigation cube ---------------------------------------------------------------
_icon = None


def _house(size=64, color=QtGui.QColor(225, 230, 238)):
    pm = QtGui.QPixmap(size, size); pm.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pm); p.setRenderHint(QtGui.QPainter.Antialiasing)
    s = size / 24.0
    pen = QtGui.QPen(color, 1.8 * s); pen.setJoinStyle(QtCore.Qt.RoundJoin); pen.setCapStyle(QtCore.Qt.RoundCap)
    p.setPen(pen); p.setBrush(QtCore.Qt.NoBrush)
    roof = QtGui.QPolygonF([QtCore.QPointF(3 * s, 11.5 * s), QtCore.QPointF(12 * s, 3.5 * s), QtCore.QPointF(21 * s, 11.5 * s)])
    p.drawPolyline(roof)
    body = QtGui.QPainterPath()
    body.moveTo(5.5 * s, 10 * s); body.lineTo(5.5 * s, 20.5 * s); body.lineTo(10 * s, 20.5 * s); body.lineTo(10 * s, 15 * s)
    body.lineTo(14 * s, 15 * s); body.lineTo(14 * s, 20.5 * s); body.lineTo(18.5 * s, 20.5 * s); body.lineTo(18.5 * s, 10 * s)
    p.drawPath(body); p.end()
    return pm


def _icon_path():
    """The house icon as a file, for the menu entries."""
    import os
    path = os.path.join(App.getUserAppDataDir(), 'FusionLook', 'home_view.png')
    try:
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _house(64, QtGui.QColor(90, 96, 108)).save(path)
        return path
    except Exception:
        return ''


class _Button(QtWidgets.QToolButton):
    def __init__(self, gview, doc_name, view):
        super().__init__(gview)
        self.doc_name, self.view = doc_name, view
        self.setObjectName(BUTTON); self.setAutoRaise(True); self.setCursor(QtCore.Qt.PointingHandCursor)
        self.setIcon(QtGui.QIcon(_house())); self.setIconSize(QtCore.QSize(18, 18)); self.setFixedSize(26, 26)
        self.setStyleSheet('QToolButton { border: none; border-radius: 5px; background: rgba(30, 35, 44, 110); }'
                           'QToolButton:hover { background: rgba(30, 35, 44, 200); }')
        self.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)
        self.clicked.connect(lambda: go_home(self.view, self._doc()))
        gview.installEventFilter(self)
        self.update_tip(); self.place(); self.show(); self.raise_()

    def _doc(self):
        return App.listDocuments().get(self.doc_name)

    def update_tip(self):
        d = self._doc()
        self.setToolTip('Home (custom home view - right-click to change)' if d is not None and saved(d)
                        else 'Home (right-click > Set Current View as Home to choose your own)')

    def _menu(self, pos):
        d = self._doc()
        m = QtWidgets.QMenu(self)
        m.addAction('Go Home').triggered.connect(lambda checked=False: go_home(self.view, d))
        m.addAction('Set Current View as Home').triggered.connect(lambda checked=False: (set_home(self.view, d), self.update_tip()))
        r = m.addAction('Reset Home'); r.setEnabled(d is not None and bool(saved(d)))
        r.triggered.connect(lambda checked=False: (reset_home(d), self.update_tip()))
        m.exec_(self.mapToGlobal(pos))

    def place(self):
        """Just up and to the left of the navigation cube, wherever its corner and size are set."""
        g = self.parentWidget()
        w, h = g.width(), g.height()
        cp = App.ParamGet(CUBE)
        size = cp.GetInt('CubeSize', 132); corner = cp.GetInt('CornerNaviCube', 1)
        bx = cp.GetInt('OffsetX', 0) + 0.55 * size; by = cp.GetInt('OffsetY', 0) + 0.55 * size
        cx = w - bx if corner in (1, 3) else bx
        cy = by if corner in (0, 1) else h - by
        if not App.ParamGet(VIEW).GetBool('ShowNaviCube', True):
            cx, cy = w - 0.25 * size, 0.25 * size + 6
        x = int(cx - 0.44 * size - self.width() / 2); y = int(cy - 0.42 * size - self.height() / 2)
        self.move(max(2, min(x, w - self.width() - 2)), max(2, min(y, h - self.height() - 2)))

    def eventFilter(self, obj, ev):
        if ev.type() == QtCore.QEvent.Resize: self.place()
        return False


def attach_buttons():
    """Give every 3D view its house button (called from FusionLook's timer, so new views get one too)."""
    n = 0
    for d in list(App.listDocuments().values()):
        try: gd = Gui.getDocument(d.Name)
        except Exception: continue
        for v in gd.mdiViewsOfType('Gui::View3DInventor'):
            try:
                gv = v.graphicsView()
                b = gv.findChild(QtWidgets.QToolButton, BUTTON)
                if b is None: _Button(gv, d.Name, v)
                else: b.update_tip(); b.place()
                n += 1
            except Exception:
                pass
    return n


def _refresh_tips():
    for b in Gui.getMainWindow().findChildren(QtWidgets.QToolButton, BUTTON):
        try: b.update_tip()
        except Exception: pass


def setup():
    """Called once from FusionLook at start-up."""
    Gui.addCommand('FusionLook_GoHome', _GoHome())
    Gui.addCommand('FusionLook_SetHome', _SetHome())
    Gui.addCommand('FusionLook_ResetHome', _ResetHome())
    Gui.addWorkbenchManipulator(_Manipulator())
