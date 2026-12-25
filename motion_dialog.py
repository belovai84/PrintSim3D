from i18n import t
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit, QDialogButtonBox, QHeaderView, QMessageBox, QAbstractItemView, QPushButton, QInputDialog
from simulation import Joint, suggested_axis, sample_angles
import numpy as np
from features import detect
from gears import identify, external_ratio
from gear_network import candidates, propagate

class MotionDialog(QDialog):

    def __init__(self, parent, names, meshes, driver):
        super().__init__(parent)
        self.setWindowTitle(t('Rotationssimulering'))
        self.resize(900, 420)
        self.names = names
        self.meshes = meshes
        self.driver = driver
        self.gears = {}
        layout = QVBoxLayout(self)
        label = QLabel(t('Den markerade delen är motorn (1×). Övriga delar står still om utväxlingen är 0. Sätt t.ex. −0,5 för ett hjul som ska rotera åt motsatt håll med halva hastigheten. Axlar och centrum är förslag – kontrollera dem.'))
        label.setWordWrap(True)
        layout.addWidget(label)
        self.table = QTableWidget(len(names), 4)
        self.table.setHorizontalHeaderLabels([t('Del'), t('Utväxling'), t('Axel'), t('Rotationscentrum XYZ (mm)')])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.rows = []
        for i, (name, mesh) in enumerate(zip(names, meshes)):
            self.table.setItem(i, 0, QTableWidgetItem(name + (t(' (motor)') if i == driver else '')))
            ratio = QDoubleSpinBox()
            ratio.setRange(-20, 20)
            ratio.setDecimals(6)
            ratio.setSingleStep(0.1)
            ratio.setValue(1 if i == driver else 0)
            ratio.setEnabled(i != driver)
            axis = QComboBox()
            axis.addItems(['X', 'Y', 'Z'])
            axis.setCurrentText(suggested_axis(mesh))
            pivot = QLineEdit(', '.join((f'{x:.6g}' for x in mesh.bounds.mean(axis=0))))
            try:
                cylinders = detect(mesh)
                if cylinders:
                    best = next((c for c in cylinders if c.kind == 'hole'), cylinders[0])
                    if all((abs(c.axis @ best.axis) > 0.999 and np.linalg.norm(np.cross(c.center - best.center, c.axis)) < 0.08 for c in cylinders)):
                        axis.addItem(t('Geometri'), tuple(best.axis))
                        axis.setCurrentText(t('Geometri'))
                        pivot.setText(', '.join((f'{x:.8g}' for x in best.center)))
            except Exception:
                pass
            for k, widget in enumerate((ratio, axis, pivot), 1):
                self.table.setCellWidget(i, k, widget)
            self.rows.append((ratio, axis, pivot))
        layout.addWidget(self.table)
        gear_button = QPushButton(t('Föreslå utväxling från tandprofiler (experimentell)'))
        gear_button.clicked.connect(self.suggest_ratio)
        layout.addWidget(gear_button)
        network_button = QPushButton(t('Koppla kugghjulståg automatiskt (experimentell)'))
        network_button.clicked.connect(self.auto_gear_train)
        layout.addWidget(network_button)
        settings = QHBoxLayout()
        layout.addLayout(settings)
        self.rpm = QDoubleSpinBox()
        self.rpm.setRange(0.1, 60)
        self.rpm.setValue(5)
        self.rpm.setSuffix(' rpm')
        self.step = QDoubleSpinBox()
        self.step.setRange(0.25, 10)
        self.step.setSingleStep(0.25)
        self.step.setValue(2)
        self.step.setSuffix('°')
        self.turns = QSpinBox()
        self.turns.setRange(1, 10)
        self.turns.setValue(1)
        self.direction = QComboBox()
        self.direction.addItems([t('Framåt (+)'), t('Bakåt (−)')])
        for title, w in [(t('Hastighet (mål)'), self.rpm), (t('Max vinkelsteg/del'), self.step), (t('Motorvarv'), self.turns), (t('Riktning'), self.direction)]:
            col = QVBoxLayout()
            col.addWidget(QLabel(title))
            col.addWidget(w)
            settings.addLayout(col)
        note = QLabel(t('Alla delpar kontrolleras i varje mätpunkt. Testet stannar vid volymöverlapp; det kan gå långsammare än vald RPM och kan missa kollisioner mellan mätpunkterna. Ingen kraft- eller friktionsmodell.'))
        note.setWordWrap(True)
        layout.addWidget(note)
        b = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        b.button(QDialogButtonBox.StandardButton.Ok).setText(t('Starta test'))
        b.button(QDialogButtonBox.StandardButton.Cancel).setText(t('Avbryt'))
        b.accepted.connect(self.validate)
        b.rejected.connect(self.reject)
        layout.addWidget(b)
        self.auto_note=QLabel('');self.auto_note.setWordWrap(True);layout.insertWidget(1,self.auto_note)
        self.auto_gear_train(quiet=True)

    def suggest_ratio(self):
        indices = [i for i in range(len(self.meshes)) if i != self.driver]
        if not indices:
            return
        labels = [f'{i + 1}: {self.names[i]}' for i in indices]
        name, ok = QInputDialog.getItem(self, t('Följande kugghjul'), t('Välj följare för en direkt utvändig kugghjulskoppling'), labels, 0, False)
        if not ok:
            return
        j = indices[labels.index(name)]
        try:
            for i in (self.driver, j):
                if i not in self.gears:
                    self.gears[i] = identify(self.meshes[i])
            a, b = (self.gears[self.driver], self.gears[j])
            if not a or not b:
                QMessageBox.information(self, t('Ingen säker tandprofil'), t('Kunde inte känna igen en jämnt upprepad rak ytterprofil på båda delarna. Ange kända tandantal/utväxling manuellt.'))
                return
            if abs(a.axis @ b.axis) < 0.999:
                QMessageBox.information(self, t('Icke-parallella axlar'), t('Tandprofiler: {0} och {1}. Geometrin har inte parallella axlar. Montera först; ingen utväxling ändrad.', a.teeth, b.teeth))
                return
            ratio = external_ratio(a, b)
            if a.axis @ b.axis < 0:
                ratio = -ratio
            dist = float(np.linalg.norm(np.cross(b.center - a.center, a.axis)))
            expected = (a.module_estimate * a.teeth + b.module_estimate * b.teeth) / 2
            msg = t('Identifierade upprepningar: {0} och {1}. Föreslagen utväxling för direkt utvändiga parallella kugghjul: {2:.6g}.\nCentrumavstånd {3:.3f} mm (grovt uppskattat nominellt {4:.3f} mm).\nTandprofilen, rätt modul, faktisk kontakt och centrumavstånd är INTE verifierade. Vill du använda den föreskrivna utväxlingen och de hittade axlarna?', a.teeth, b.teeth, ratio, dist, expected)
            if QMessageBox.question(self, t('Bekräfta utväxlingsförslag'), msg) != QMessageBox.StandardButton.Yes:
                return
            for i, g in ((self.driver, a), (j, b)):
                r, axis, pivot = self.rows[i]
                k = axis.findText(t('Geometri'))
                if k < 0:
                    axis.addItem(t('Geometri'), tuple(g.axis))
                    k = axis.count() - 1
                else:
                    axis.setItemData(k, tuple(g.axis))
                axis.setCurrentIndex(k)
                pivot.setText(', '.join((f'{x:.8g}' for x in g.center)))
            self.rows[j][0].setValue(ratio)
        except Exception as e:
            QMessageBox.warning(self, t('Utväxlingsförslag avbrutet'), str(e))

    def auto_gear_train(self, checked=False, quiet=False):
        try:
            gs, edges = candidates(self.meshes)
            ratios, conflicts = propagate(len(gs), edges, self.driver)
            if conflicts:
                if not quiet: QMessageBox.warning(self, t('Motstridiga kopplingar'), t('Kandidatkopplingarna ger motstridiga rotationsförhållanden. Ingen ändring gjordes.'))
                return
            if len(ratios) < 2:
                if not quiet: QMessageBox.information(self, t('Inga anslutna kugghjul'), t('Inga andra identifierade raka ytterprofiler har tillräckligt nära parallella axlar, moduluppskattning och centrumavstånd.'))
                return
            if any((abs(r) > 20 for r in ratios.values())):
                if not quiet: QMessageBox.warning(self, t('Utväxling utanför intervallet'), t('En utväxling ligger utanför tillåtet intervall (±20).'))
                return
            lines = [t('{0}: {1} tänder, {2:+.6g}×', self.names[i], gs[i].teeth, r) for i, r in sorted(ratios.items())]
            links = [t('{0} ↔ {1}: centrum {2:.3f} mm (uppskattat {3:.3f})', self.names[e.a], self.names[e.b], e.distance, e.expected) for e in edges if e.a in ratios and e.b in ratios]
            msg = t('Identifierade kandidatkopplingar:\n') + '\n'.join(links) + '\n\n' + '\n'.join(lines) + t('\n\nIngen verifiering av tandingrepp eller fas. Vill du använda dessa föreskrivna hastigheter? Övriga delar blir fasta. Testa kollision under rotation.')
            if not quiet and QMessageBox.question(self, t('Bekräfta kugghjulståg'), msg) != QMessageBox.StandardButton.Yes:
                return
            for i, (r, axis, pivot) in enumerate(self.rows):
                r.setValue(ratios.get(i, 0.0))
                if i not in ratios:
                    continue
                g = gs[i]
                k = axis.findText(t('Geometri'))
                if k < 0:
                    axis.addItem(t('Geometri'), tuple(g.axis))
                    k = axis.count() - 1
                else:
                    axis.setItemData(k, tuple(g.axis))
                axis.setCurrentIndex(k)
                pivot.setText(', '.join((f'{x:.8g}' for x in g.center)))
            self.auto_note.setText(t('Automatiskt förslag ifyllt: kontrollera utväxling och axlar innan Starta test.'))
        except Exception as e:
            if not quiet: QMessageBox.warning(self, t('Kugghjulståg avbrutet'), str(e))

    def validate(self):
        try:
            joints = {}
            for i, (ratio, axis, pivot) in enumerate(self.rows):
                if ratio.value():
                    vector = tuple((float(x) for x in pivot.text().split(',')))
                    direction = axis.currentData() if axis.currentText() == t('Geometri') else tuple((float(x == axis.currentText()) for x in 'XYZ'))
                    joints[i] = Joint(tuple(direction), vector, ratio.value())
            angles = sample_angles(joints, self.turns.value(), self.step.value(), 1 if self.direction.currentIndex() == 0 else -1)
            self.result_data = (joints, angles, self.rpm.value())
            self.accept()
        except Exception as e:
            QMessageBox.warning(self, t('Kontrollera inställningarna'), str(e))
