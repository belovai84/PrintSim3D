from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QListWidget,QListWidgetItem,QMessageBox,QPlainTextEdit
from PySide6.QtCore import Qt,QEventLoop
from i18n import t
from multi_repair import search_multi,verify_multi,comparison,diagnosis,hits_of

class MultiRepairDialog(QDialog):
    def __init__(self,parent,meshes,names,selected,preview):
        super().__init__(parent);self.setWindowTitle(t('Förbättra flera delar'));self.resize(570,680)
        self.meshes=meshes;self.names=names;self.preview=preview;self.plan=None;self.chosen=None;self.previewed=False
        box=QVBoxLayout(self)
        heading=QLabel(t('Kryssa i delarna som ska vara fasta. Övriga får flyttas en gång vardera (±2 mm eller ±15°). Sökningen bevarar inte automatiskt axelkopplingar eller funktion.'));heading.setWordWrap(True);box.addWidget(heading)
        self.fixed=QListWidget();self.fixed.setMaximumHeight(145);box.addWidget(self.fixed)
        for i,n in enumerate(names):
            item=QListWidgetItem(n);item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(Qt.CheckState.Checked if i==selected else Qt.CheckState.Unchecked);self.fixed.addItem(item)
        self.scan_button=QPushButton(t('Sök förbättring för flera delar'));self.scan_button.clicked.connect(self.scan);box.addWidget(self.scan_button)
        self.summary=QLabel(t('Inget förslag beräknat.'));self.summary.setWordWrap(True);box.addWidget(self.summary)
        self.out=QPlainTextEdit();self.out.setReadOnly(True);box.addWidget(self.out,1)
        row=QHBoxLayout();box.addLayout(row)
        self.before=QPushButton(t('Visa före'));self.before.clicked.connect(self.show_before);row.addWidget(self.before)
        self.after=QPushButton(t('Visa efter'));self.after.clicked.connect(self.show_after);row.addWidget(self.after)
        row=QHBoxLayout();box.addLayout(row)
        self.apply_button=QPushButton(t('Använd förslag'));self.apply_button.clicked.connect(self.apply);row.addWidget(self.apply_button)
        cancel=QPushButton(t('Avbryt'));cancel.clicked.connect(self.reject);row.addWidget(cancel)
        self.fixed.itemChanged.connect(self.clear);self.clear()
    def clear(self,*_):
        self.plan=None;self.chosen=None;self.previewed=False;self.apply_button.setEnabled(False);self.after.setEnabled(False)
        self.summary.setText(t('Inget förslag beräknat.'));self.out.clear()
    def scan(self):
        self.clear()
        fixed=[i for i in range(len(self.meshes)) if self.fixed.item(i).checkState()==Qt.CheckState.Checked]
        if not fixed: self.summary.setText(t('Välj minst en fast del.'));return
        self.scan_button.setEnabled(False);self.summary.setText(t('Beräknar…'))
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        try:
            self.plan=search_multi(self.meshes,fixed)
            p=self.plan
            self.summary.setText(comparison(p.before,p.after))
            steps=[t('{0}: {1} {2} {3:+g} {4}',self.names[s.part],t('Flytta') if s.kind=='shift' else t('Rotera'),s.axis,s.amount,'mm' if s.kind=='shift' else '°') for s in p.steps]
            ms,_=verify_multi(self.meshes,p);self.out.setPlainText(('\n'.join(steps) if steps else t('Ingen positionsändring hittades.'))+'\n\n'+diagnosis(p.after,self.names,ms))
            self.after.setEnabled(bool(p.steps));self.show_before()
        except Exception as e:self.summary.setText(str(e))
        finally:self.scan_button.setEnabled(True)
    def show_before(self):
        self.previewed=False;self.apply_button.setEnabled(False)
        try:self.preview(self.meshes,self.plan.before if self.plan else hits_of(self.meshes))
        except Exception as e:self.summary.setText(str(e))
    def show_after(self):
        if not self.plan or not self.plan.steps:return
        try:
            ms,hits=verify_multi(self.meshes,self.plan);self.preview(ms,hits);self.previewed=True;self.apply_button.setEnabled(True)
        except Exception as e:self.summary.setText(str(e))
    def apply(self):
        if not self.previewed or not self.plan or not self.plan.steps:return
        if QMessageBox.question(self,t('Använd förslag'),t('Tillämpa positionsändringar? Kontrollera funktion separat; återstående kollisioner kan finnas.'))==QMessageBox.StandardButton.Yes:
            try:verify_multi(self.meshes,self.plan);self.chosen=self.plan;self.accept()
            except Exception as e:self.summary.setText(str(e))
