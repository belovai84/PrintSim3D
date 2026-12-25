from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QListWidget,QMessageBox
from i18n import t
from repair import search_pose,verified_pose
class PoseDialog(QDialog):
    def __init__(self,parent,meshes,names,selected,preview):
        super().__init__(parent);self.setWindowTitle(t('Föreslå positionsjustering'));self.resize(520,480)
        self.meshes=meshes;self.names=names;self.preview=preview;self.proposals=[];self.chosen=None;self.previewed=None
        box=QVBoxLayout(self)
        heading=QLabel(t('Välj en del att flytta. Övriga delar hålls fasta. Förslag testas endast i slutläget, inte under montering eller rörelse.'));heading.setWordWrap(True);box.addWidget(heading)
        self.part=QComboBox();self.part.addItems(names);self.part.setCurrentIndex(selected);box.addWidget(self.part);self.part.currentIndexChanged.connect(self.clear)
        self.scan_button=QPushButton(t('Sök förbättring (±2 mm / ±15°)'));self.scan_button.clicked.connect(self.scan);box.addWidget(self.scan_button)
        self.summary=QLabel(t('Inget förslag beräknat.'));self.summary.setWordWrap(True);box.addWidget(self.summary)
        self.list=QListWidget();box.addWidget(self.list,1);self.list.currentRowChanged.connect(self.selection)
        row=QHBoxLayout();box.addLayout(row)
        self.preview_button=QPushButton(t('Förhandsvisa'));self.preview_button.setEnabled(False);self.preview_button.clicked.connect(self.show_preview);row.addWidget(self.preview_button)
        self.apply_button=QPushButton(t('Använd förslag'));self.apply_button.setEnabled(False);self.apply_button.clicked.connect(self.apply);row.addWidget(self.apply_button)
        cancel=QPushButton(t('Avbryt'));cancel.clicked.connect(self.reject);row.addWidget(cancel)
    def clear(self,*_):
        self.proposals=[];self.list.clear();self.previewed=None;self.preview_button.setEnabled(False);self.apply_button.setEnabled(False);self.summary.setText(t('Inget förslag beräknat.'))
        self.preview(self.meshes)
    def scan(self):
        self.clear()
        try:
            self.proposals=search_pose(self.meshes,self.part.currentIndex())
            for p in self.proposals:
                self.list.addItem(t('{0} {1} {2:+g} {3} | {4} par | {5:.6f} mm³',t('Flytta') if p.kind=='shift' else t('Rotera'),p.axis,p.amount,'mm' if p.kind=='shift' else '°',p.pairs,p.total))
            self.summary.setText(t('Förslag hittade: {0}. Ingen ny eller ökad parvis överlapp. Kontrollera avsedd funktion.',len(self.proposals)) if self.proposals else t('Ingen förbättring hittades inom sökgränserna. Ändra modellen eller välj en annan del.'))
            if self.proposals:self.list.setCurrentRow(0)
        except Exception as e:self.summary.setText(str(e))
    def selection(self,i):
        self.previewed=None;self.preview_button.setEnabled(0<=i<len(self.proposals));self.apply_button.setEnabled(False)
    def show_preview(self):
        i=self.list.currentRow()
        if not 0<=i<len(self.proposals):return
        try:
            p=self.proposals[i];ms,hits=verified_pose(self.meshes,p);self.preview(ms,hits);self.previewed=i;self.apply_button.setEnabled(True)
            self.summary.setText(t('Förhandsvisning: {0} kvarvarande kollisionspar. Ingen verifierad montering eller funktion.',len(hits)))
        except Exception as e:self.summary.setText(str(e))
    def apply(self):
        i=self.list.currentRow()
        if i!=self.previewed or not 0<=i<len(self.proposals):return
        if QMessageBox.question(self,t('Använd förslag'),t('Ändra endast delens position? Förslaget kan fortfarande ha kvarvarande kollisioner.'))==QMessageBox.StandardButton.Yes:
            try:verified_pose(self.meshes,self.proposals[i]);self.chosen=self.proposals[i];self.accept()
            except Exception as e:self.summary.setText(str(e))
