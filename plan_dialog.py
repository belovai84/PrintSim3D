from i18n import t
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QDoubleSpinBox, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QProgressDialog, QAbstractItemView
from planner import plan_assembly

class PlanDialog(QDialog):

    def __init__(self, parent, meshes, names, anchor):
        super().__init__(parent)
        self.setWindowTitle(t('Monteringsordning – flera delar'))
        self.resize(880, 460)
        self.meshes = meshes
        self.names = names
        self.plan = None
        self.action = None
        layout = QVBoxLayout(self)
        intro = QLabel(t('Välj basdelen som redan sitter fast. Övriga delar behandlas som om de ligger utanför monteringen tills deras tur kommer. Programmet provar runda axel/hål-par och kontrollerar raka insättningsvägar mot redan monterade delar.'))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        top = QHBoxLayout()
        layout.addLayout(top)
        self.anchor = QComboBox()
        self.anchor.addItems(names)
        self.anchor.setCurrentIndex(anchor)
        self.gap = self.spin(0, 3, 0.2, 0.05)
        self.max_gap = self.spin(0, 3, 1, 0.1)
        self.step = self.spin(0.1, 1, 0.25, 0.05)
        for title, w in [(t('Fast basdel'), self.anchor), (t('Min. diametralt spel'), self.gap), (t('Max. diameterdifferens'), self.max_gap), (t('Mätsteg'), self.step)]:
            c = QVBoxLayout()
            c.addWidget(QLabel(title))
            c.addWidget(w)
            top.addLayout(c)
        self.search = QPushButton(t('Hitta monteringsordning'))
        self.search.clicked.connect(self.scan)
        layout.addWidget(self.search)
        self.summary = QLabel(t('Inga delar flyttas utan ditt godkännande. Högst 8 delar och 36 referenskontroller per sökning.'))
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([t('Steg'), t('Del'), t('Monteras mot'), t('Minsta spel'), t('Insättningsväg')])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for i in [1, 2, 4]:
            self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        self.note = QLabel(t('En sökbegränsning eller ofullständig plan betyder inte att monteringen är omöjlig. Ingen mekanisk funktion eller utskriftstolerans garanteras.'))
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.play = QPushButton(t('Spela monteringsordning'))
        self.play.clicked.connect(lambda: self.choose('play'))
        row.addWidget(self.play)
        self.apply = QPushButton(t('Montera direkt'))
        self.apply.clicked.connect(lambda: self.choose('apply'))
        row.addWidget(self.apply)
        cancel = QPushButton(t('Avbryt'))
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        self.play.setEnabled(False)
        self.apply.setEnabled(False)
        self.anchor.currentIndexChanged.connect(self.invalidate)
        for w in [self.gap, self.max_gap, self.step]:
            w.valueChanged.connect(self.invalidate)

    def spin(self, lo, hi, val, step):
        w = QDoubleSpinBox()
        w.setRange(lo, hi)
        w.setDecimals(2)
        w.setValue(val)
        w.setSingleStep(step)
        w.setSuffix(' mm')
        return w

    def invalidate(self, *_):
        self.plan = None
        self.table.setRowCount(0)
        self.play.setEnabled(False)
        self.apply.setEnabled(False)
        self.summary.setText(t('Hitta monteringsordning med de aktuella inställningarna.'))

    def scan(self):
        self.invalidate()
        self.search.setEnabled(False)
        prog = QProgressDialog(t('Hittar monteringsordning…'), t('Avbryt'), 0, 36, self)
        prog.setWindowModality(Qt.WindowModality.WindowModal)
        prog.setMinimumDuration(0)
        prog.setAutoClose(False)
        prog.setAutoReset(False)
        prog.show()
        QApplication.processEvents()

        def progress(k, n):
            prog.setMaximum(n)
            prog.setValue(k)
            prog.setLabelText(t('Undersöker monteringsordning ({0}/{1} referenskontroller)…', k, n))
            QApplication.processEvents()
            return not prog.wasCanceled()
        try:
            p = plan_assembly(self.meshes, self.anchor.currentIndex(), self.gap.value(), self.max_gap.value(), self.step.value(), progress=progress)
            if p.cancelled or prog.wasCanceled():
                self.summary.setText(t('Sökning avbruten. Inga delar flyttades.'))
                return
            self.plan = p
            self.table.setRowCount(1 + len(p.steps))
            self.row(0, [t('Bas'), self.names[p.anchor], t('Fast'), '–', '–'])
            for k, s in enumerate(p.steps, 1):
                self.row(k, [str(k), self.names[s.moving], self.names[s.target], t('{0:.3f} mm', s.clearance), t('{0:.2f} mm / {1} mätpunkter', abs(s.start), s.samples)])
            prefix = t('Komplett förslag') if p.complete else t('OFULLSTÄNDIG PLAN – inga automatiska förändringar')
            self.summary.setText(t('{0}: {1}/{2} delar, {3} referenskontroller.', prefix, len(p.installed), p.count, p.attempts) + (t(' Sökgräns nådd.') if p.limited else '') + (t(' Återstår: ') + ', '.join((self.names[i] for i in p.unplaced)) if p.unplaced else t(' Slutpositionen kontrollerad utan volymöverlapp.')))
            self.play.setEnabled(bool(p.steps))
            self.apply.setEnabled(p.complete)
        except Exception as e:
            self.summary.setText(t('Sökning avbruten: ') + str(e))
        finally:
            prog.close()
            self.search.setEnabled(True)

    def row(self, i, values):
        for j, s in enumerate(values):
            self.table.setItem(i, j, QTableWidgetItem(s))

    def choose(self, action):
        if self.plan and (action == 'play' and self.plan.steps or (action == 'apply' and self.plan.complete)):
            self.action = action
            self.accept()
