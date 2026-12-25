from i18n import t
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QDoubleSpinBox, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QPlainTextEdit, QProgressDialog, QMessageBox, QAbstractItemView
from assembly import AssemblyCheck
from features import describe

def path_text(paths):
    if not paths:
        return t('Ej kontrollerad')
    words = {'free': t('Fri i mätpunkterna'), 'blocked': t('Blockerad'), 'limit': t('För långt test')}
    return ' / '.join((f"{('−' if p[0] < 0 else '+')}: {words[p[1]]}" for p in paths))

class AssemblyDialog(QDialog):

    def __init__(self, parent, meshes, names, moving, preview):
        super().__init__(parent)
        self.setWindowTitle(t('Automatisk montering – rund axel och hål'))
        self.resize(960, 590)
        self.meshes = meshes
        self.names = names
        self.moving = moving
        self.preview = preview
        self.results = []
        self.chosen = None
        self.target_index = None
        box = QVBoxLayout(self)
        intro = QLabel(t('Rörlig del: {0}. Välj vilken fast del den ska monteras mot. Programmet letar efter runda axel- och hålytor, provar båda riktningarna och kontrollerar vägen in mot alla övriga delar.', names[moving]))
        intro.setWordWrap(True)
        box.addWidget(intro)
        settings = QHBoxLayout()
        box.addLayout(settings)
        self.target = QComboBox()
        for i, name in enumerate(names):
            if i != moving:
                self.target.addItem(name, i)
        self.min_gap = self.spin(0, 3, 0.2, 0.05, ' mm')
        self.max_gap = self.spin(0, 3, 1, 0.1, ' mm')
        self.step = self.spin(0.1, 1, 0.25, 0.05, ' mm')
        for label, w in [(t('Fast referensdel'), self.target), (t('Min. diametralt spel'), self.min_gap), (t('Max. diameterdifferens'), self.max_gap), (t('Mätsteg längs axeln'), self.step)]:
            col = QVBoxLayout()
            col.addWidget(QLabel(label))
            col.addWidget(w)
            settings.addLayout(col)
        self.scan_button = QPushButton(t('Hitta monteringsförslag'))
        self.scan_button.clicked.connect(self.scan)
        box.addWidget(self.scan_button)
        self.summary = QLabel(t('Spel är ett valt geometriskt krav, inte en garanterad skrivartolerans.'))
        self.summary.setWordWrap(True)
        box.addWidget(self.summary)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([t('Rörlig yta'), t('Fast yta'), t('Diam. spel (min.)'), t('Överlapp'), t('Insättningsväg')])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for i in [0, 1, 4]:
            self.table.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self.detail)
        box.addWidget(self.table, 1)
        self.detail_text = QPlainTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(155)
        box.addWidget(self.detail_text)
        actions = QHBoxLayout()
        box.addLayout(actions)
        self.preview_button = QPushButton(t('Förhandsvisa i 3D'))
        self.preview_button.clicked.connect(self.show_preview)
        actions.addWidget(self.preview_button)
        self.apply_button = QPushButton(t('Använd valt förslag'))
        self.apply_button.clicked.connect(self.apply)
        actions.addWidget(self.apply_button)
        cancel = QPushButton(t('Avbryt'))
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        self.preview_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        self.target.currentIndexChanged.connect(self.invalidate)
        for w in [self.min_gap, self.max_gap, self.step]:
            w.valueChanged.connect(self.invalidate)

    @staticmethod
    def spin(lo, hi, val, step, suffix):
        w = QDoubleSpinBox()
        w.setRange(lo, hi)
        w.setDecimals(2)
        w.setValue(val)
        w.setSingleStep(step)
        w.setSuffix(suffix)
        return w

    def invalidate(self, *_):
        self.results = []
        self.table.setRowCount(0)
        self.detail_text.clear()
        self.summary.setText(t('Inställningarna ändrades. Hitta nya monteringsförslag.'))
        self.preview_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        self.preview(None)

    def scan(self):
        self.invalidate()
        self.target_index = self.target.currentData()
        self.scan_button.setEnabled(False)
        progress = QProgressDialog(t('Kontrollerar runda ytor och insättningsvägar…'), t('Avbryt'), 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.show()
        QApplication.processEvents()

        def update(k, n):
            progress.setMaximum(n)
            progress.setValue(k)
            progress.setLabelText(t('Testar ytpar {0} av {1}…', k + 1, n))
            QApplication.processEvents()
            return not progress.wasCanceled()
        try:
            check = AssemblyCheck(self.meshes, self.moving, self.target_index, self.names)
            a, b, self.results, cancelled = check.search(self.min_gap.value(), self.max_gap.value(), self.step.value(), update)
            if progress.wasCanceled() or cancelled:
                self.results = []
                self.summary.setText(t('Sökning avbruten. Inget resultat används.'))
                return
            self.summary.setText(t('Hittade {0} runda ytor på rörlig del, {1} på fast del. {2} kandidater testade (högst 12 ytpar). ', len(a), len(b), len(self.results)) + (t('Välj en rad nedan.') if self.results else t('Inga passande ytpar inom angivna gränser. D-formade eller ofullständiga ytor kan inte identifieras ännu.')))
            self.table.setRowCount(len(self.results))
            for i, p in enumerate(self.results):
                available = p.insertable and p.match.conservative >= self.min_gap.value()
                state = t('Fri, spel OK') if available else t('Fri, litet spel') if p.insertable else t('Slutkollision') if p.overlap > 1e-06 else t('Ej verifierad väg')
                vals = [describe(p.match.moving), describe(p.match.fixed), t('{0:.3f} mm', p.match.conservative), t('{0:.6f} mm³', p.overlap), state]
                for j, v in enumerate(vals):
                    self.table.setItem(i, j, QTableWidgetItem(v))
            if self.results:
                self.table.selectRow(0)
                self.detail()
        except Exception as e:
            self.summary.setText(t('Analysen avbröts: ') + str(e))
            self.results = []
        finally:
            progress.close()
            self.scan_button.setEnabled(True)

    def selected(self):
        i = self.table.currentRow()
        return self.results[i] if 0 <= i < len(self.results) else None

    def detail(self):
        p = self.selected()
        self.preview_button.setEnabled(p is not None)
        self.apply_button.setEnabled(bool(p and p.insertable and (p.match.conservative >= self.min_gap.value())))
        if p is None:
            self.detail_text.clear()
            return
        c = p.match
        hits = ', '.join((self.names[i] for i in p.hit_parts)) or t('inga')
        self.detail_text.setPlainText(t('Beräknad diameterdifferens: {0:.3f} mm. Konservativt minsta diametralt spel: {1:.3f} mm.\nAxialt ingrepp: {2:.3f} mm. Förskjutning längs axeln: {3:+.3f} mm. Vänd: {4}. Vridning: {5:g}°.\nKollision i slutläge: {6:.6f} mm³ ({7}). Insättning längs den fasta ytans axel: {8}.\nMätsteg {9:g} mm, endast raka rörelser. Kontroll mellan mätpunkterna och verkliga utskriftstoleranser ingår inte.', c.nominal, c.conservative, c.engaged, p.offset, t('ja') if p.flipped else t('nej'), p.twist, p.overlap, hits, path_text(p.paths), self.step.value()))

    def show_preview(self):
        p = self.selected()
        if p:
            try:
                self.preview(p)
            except Exception as e:
                QMessageBox.warning(self, t('Förhandsvisning avbruten'), str(e))

    def apply(self):
        p = self.selected()
        if not p or not p.insertable or p.match.conservative < self.min_gap.value():
            return
        self.chosen = p
        self.accept()
