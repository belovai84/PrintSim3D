from pathlib import Path
import math, time
from PySide6.QtGui import QTextCursor
import numpy as np
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QDoubleSpinBox,QLineEdit,QPlainTextEdit,QMessageBox,QFileDialog,QSlider,QApplication,QTabWidget,QWidget,QCheckBox,QSizePolicy,QScrollArea)
from i18n import t
from physics import Hinge,simulate,collision_geometry,prepare_geometry,initial_hits
from playback import Playback
from strength import beam
from verdict import verdict

def spin(low,high,value,decimals=3,suffix=''):
    w=QDoubleSpinBox();w.setDecimals(decimals);w.setRange(low,high);w.setValue(value);w.setSuffix(suffix);return w

def note(layout,txt):
    w=QLabel(txt);w.setWordWrap(True);layout.addWidget(w);return w

def result_box(layout):
    w=QPlainTextEdit();w.setReadOnly(True);layout.addWidget(w,1);return w

def export(parent,text):
    p,_=QFileDialog.getSaveFileName(parent,t('Spara resultat'),'PrintSim_analysis.txt',t('Text (*.txt)'))
    if p:Path(p).write_text(text,encoding='utf-8')

class PhysicsDialog(QDialog):
    def __init__(self,parent,meshes,names,driver,preview,scene_preview=None):
        super().__init__(parent);self.setWindowTitle(t('Fysiksimulering – kontakt och vridmoment'));self.resize(460,650);self.setMinimumWidth(390);self.meshes=meshes;self.names=names;self.preview=preview;self.scene_preview=scene_preview;self.result_data=None;self.start_hits=[];self.verdict_state="untested"
        box=QVBoxLayout(self)
        self.verdict_label=note(box,"");self.verdict_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.verdict_detail=note(box,"");self.set_verdict("untested",t("Ingen fysiksimulering genomförd."))
        self.tabs=QTabWidget();box.addWidget(self.tabs,1)
        settings=QWidget();settings_box=QVBoxLayout(settings)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(settings)
        self.tabs.addTab(scroll,t('Inställningar'))
        report=QWidget();report_box=QVBoxLayout(report);self.tabs.addTab(report,t('Resultat'))
        note(settings_box,t('MuJoCo: kontakt, friktion och moment. Avancerad kontaktgeometri är en yttre approximation, inte verifierad passform.'))
        self.advanced=QCheckBox(t('Avancerad konkav geometri (experimentell)'));settings_box.addWidget(self.advanced)
        self.geometry_note=note(settings_box,'')
        form=QFormLayout();form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows);form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow);settings_box.addLayout(form)
        self.driver=QComboBox();self.driver.addItems(names);self.driver.setCurrentIndex(driver);form.addRow(t('Drivande del'),self.driver)
        self.axis=QComboBox();self.axis.addItems(list('XYZ'));self.axis.setCurrentIndex(2);form.addRow(t('Drivande axel'),self.axis)
        self.pivot=QLineEdit();form.addRow(t('Rotationscentrum XYZ (mm)'),self.pivot)
        self.follower=QComboBox();self.follower.addItem(t('Ingen – övriga delar fasta'),-1)
        for i,n in enumerate(names):self.follower.addItem(n,i)
        form.addRow(t('Passiv rörlig del (valfri)'),self.follower)
        self.axis2=QComboBox();self.axis2.addItems(list('XYZ'));self.axis2.setCurrentIndex(2);form.addRow(t('Passiv axel'),self.axis2)
        self.pivot2=QLineEdit('0, 0, 0');form.addRow(t('Passivt rotationscentrum XYZ (mm)'),self.pivot2)
        self.torque=spin(-100,100,.005,5,' Nmm');form.addRow(t('Drivmoment (+/−)'),self.torque)
        self.drag=spin(0,100,0,5,' Nmm');form.addRow(t('Torr lagerfriktion per axel'),self.drag)
        self.mu=spin(0,2,.4,3);form.addRow(t('Kontaktfriktion μ'),self.mu)
        self.density=spin(100,20000,1240,0,' kg/m³');form.addRow(t('Densitet (antagande)'),self.density)
        self.duration=spin(.01,1,.12,3,' s');form.addRow(t('Simulerad tid'),self.duration)
        self.dt=spin(.00001,.001,.00005,5,' s');form.addRow(t('Tidssteg'),self.dt)
        self.driver.currentIndexChanged.connect(self.update_pivot);self.follower.currentIndexChanged.connect(self.update_pivot2);self.update_pivot()
        self.blocked=False;self.geometry=None
        if len(names)==2 and all('contact_gear_' in n for n in names):
            self.follower.setCurrentIndex(2 if driver==0 else 1)
        settings_box.addStretch(1)
        self.out=result_box(report_box);self.out.setMinimumHeight(195)
        self.mark_overlap=QCheckBox(t('Visa STL-överlapp vid visad mätpunkt'));self.mark_overlap.setChecked(True);report_box.addWidget(self.mark_overlap)
        self.mark_force=QCheckBox(t('Visa kontaktkrafter (N)'));self.mark_force.setChecked(True);report_box.addWidget(self.mark_force)
        self.mark_overlap.toggled.connect(lambda _:self.frame(self.slider.value()))
        self.mark_force.toggled.connect(lambda _:self.frame(self.slider.value()))
        self.slider=QSlider(Qt.Orientation.Horizontal);self.slider.setEnabled(False);self.slider.valueChanged.connect(self.scrub);report_box.addWidget(self.slider)
        self.time=note(report_box,t('Efter testet: dra reglaget för att granska de beräknade positionerna i 3D.'))
        controls=QHBoxLayout();report_box.addLayout(controls)
        self.play=QPushButton(t('Spela'));self.play.clicked.connect(self.toggle_play);self.play.setEnabled(False);controls.addWidget(self.play)
        self.rewind=QPushButton(t('Från början'));self.rewind.clicked.connect(self.restart);self.rewind.setEnabled(False);controls.addWidget(self.rewind)
        self.speed=QComboBox()
        for v in (.05,.1,.25,.5,1,2):self.speed.addItem(f'{v:g}×',v)
        self.speed.setCurrentIndex(1);controls.addWidget(QLabel(t("Hastighet")));controls.addWidget(self.speed)
        self.speed.currentIndexChanged.connect(self.speed_changed)
        row=QHBoxLayout();box.addLayout(row)
        self.run=QPushButton(t('Kör fysiktest'));self.run.clicked.connect(self.calculate);row.addWidget(self.run)
        self.save=QPushButton(t('Spara resultat'));self.save.setEnabled(False);self.save.clicked.connect(lambda:export(self,self.report_text()));row.addWidget(self.save)
        close=QPushButton(t('Stäng'));close.clicked.connect(self.accept);row.addWidget(close)
        self.player=None;self.timer=QTimer(self);self.timer.setInterval(33);self.timer.timeout.connect(self.tick)
        self.finished.connect(lambda _:self.stop_play())
        self.advanced.toggled.connect(self.refresh_geometry)
        if len(names)==2 and 'kronhjul' in names[0] and 'approx_pinion' in names[1]:
            self.driver.setCurrentIndex(1);self.torque.setValue(.001);self.axis.setCurrentIndex(0);self.follower.setCurrentIndex(1);self.axis2.setCurrentIndex(2);self.duration.setValue(.06);self.advanced.setChecked(True)
        elif len(names)==2 and 'kronhjul' in names[0] and names[1]=='02_test_obstacle.stl':
            self.driver.setCurrentIndex(0);self.duration.setValue(.06);self.speed.setCurrentIndex(0);self.advanced.setChecked(True)
        else:self.refresh_geometry()
        for w in [self.driver,self.axis,self.follower,self.axis2,self.torque,self.drag,self.mu,self.density,self.duration,self.dt]:
            (w.currentIndexChanged if isinstance(w,QComboBox) else w.valueChanged).connect(self.invalidate)
        self.pivot.textChanged.connect(self.invalidate);self.pivot2.textChanged.connect(self.invalidate)
    def report_text(self):
        return self.verdict_label.text()+"\n"+self.verdict_detail.text()+"\n"+self.out.toPlainText()
    def set_verdict(self,state,detail):
        self.verdict_state=state
        title,color=verdict(state)
        self.verdict_label.setText(title)
        self.verdict_label.setStyleSheet(f'color:#18212B;background:{color};font-size:16px;font-weight:bold;padding:10px;border-radius:6px;')
        self.verdict_detail.setText(detail)
    def draw(self,ms,hits=(),vectors=(),peak=0.):
        if self.scene_preview:self.scene_preview(ms,hits,vectors,peak)
        else:self.preview(ms)
    def refresh_geometry(self,*_):
        self.invalidate()
        self.geometry=None
        overlap_text=''
        self.start_hits=[]
        try:
            hits=initial_hits(self.meshes);self.start_hits=hits
            if hits:
                overlap_text='\n'+t('Initial STL geometry overlaps; assemble without overlap first.')+'\n'+'\n'.join(f'{self.names[i]} / {self.names[j]}: {v:.6f} mm³' for i,j,v,_ in hits)
            self.geometry=prepare_geometry(self.meshes,True,self.advanced.isChecked())
            counts=[len(x.pieces) for x in self.geometry]
            self.blocked=not 2<=len(self.meshes)<=8
            self.geometry_note.setText(t('Kontaktkroppar per del: {0}.',', '.join(map(str,counts)))+'\n'+t('Tillagd kontaktvolym per del (mm³): {0}.',', '.join(f'{x.excess_mm3:.4g}' for x in self.geometry)))
            if overlap_text:
                self.blocked=True;self.geometry_note.setText(self.geometry_note.text()+overlap_text)
        except Exception as e:
            self.blocked=True;self.geometry_note.setText(t('Fysiktest spärrat: geometrin stöds inte.')+' '+str(e)+overlap_text)
        self.run.setEnabled(not self.blocked)
        if self.blocked:
            self.out.setPlainText(self.geometry_note.text());self.save.setEnabled(True)
            if self.start_hits:
                self.set_verdict('fail',t('{0} kollisionspar. Fysiktest blockerat. Åtgärda överlapp före utskrift.',len(self.start_hits)))
                self.draw(self.meshes,self.start_hits)
                self.tabs.setCurrentIndex(1)
            else:self.set_verdict('untested',t('Fysiktest blockerat – se detaljer.'))
        else:
            self.set_verdict('untested',t('Ingen startöverlapp i STL. Fysiktest ännu inte genomfört.'))
            self.draw(self.meshes)
    def invalidate(self,*_):
        if hasattr(self,'timer'):self.stop_play()
        self.player=None;self.result_data=None;self.slider.setEnabled(False);self.save.setEnabled(False);self.play.setEnabled(False);self.rewind.setEnabled(False)
        if getattr(self,'blocked',False):
            self.out.setPlainText(self.geometry_note.text());self.save.setEnabled(True)
            if self.start_hits:self.set_verdict('fail',t('{0} kollisionspar. Fysiktest blockerat. Åtgärda överlapp före utskrift.',len(self.start_hits)))
            else:self.set_verdict('untested',t('Fysiktest blockerat – se detaljer.'))
        else:
            self.out.clear();self.set_verdict('untested',t('Ingen fysiksimulering genomförd.'))
    def stop_play(self):
        self.timer.stop()
        if self.player:self.player.pause()
        self.play.setText(t('Spela'))
    def show_index(self,k):
        self.slider.blockSignals(True);self.slider.setValue(k);self.slider.blockSignals(False);self.frame(k)
    def scrub(self,k):
        self.stop_play()
        if self.player:self.player.seek(k)
        self.frame(k)
    def restart(self):
        if self.player:
            self.stop_play();self.player.seek(0);self.show_index(0)
    def toggle_play(self):
        if not self.player:return
        if self.timer.isActive():self.stop_play();return
        k=self.player.play(time.monotonic(),self.speed.currentData());self.show_index(k);self.play.setText(t('Pausa'));self.timer.start()
    def tick(self):
        if not self.player:self.stop_play();return
        k=self.player.tick(time.monotonic())
        if self.slider.value()!=k:self.show_index(k)
        if self.player.started is None:self.stop_play()
    def speed_changed(self,*_):
        if self.timer.isActive():self.stop_play();self.toggle_play()
    def closeEvent(self,event):
        self.stop_play();super().closeEvent(event)
    def update_pivot(self,*_):
        self.pivot.setText(', '.join(f'{x:.6g}' for x in self.meshes[self.driver.currentIndex()].bounds.mean(axis=0)))
    def update_pivot2(self,*_):
        i=self.follower.currentData()
        if i is not None and i>=0:self.pivot2.setText(', '.join(f'{x:.6g}' for x in self.meshes[i].bounds.mean(axis=0)))
    def calculate(self):
        if self.blocked:return
        self.invalidate()
        try:
            a=tuple(float(x==self.axis.currentText()) for x in 'XYZ');p=tuple(map(float,self.pivot.text().split(',')));i=self.driver.currentIndex()
            hs=[Hinge(i,a,p,self.torque.value(),self.drag.value())];j=self.follower.currentData()
            if j>=0:hs.append(Hinge(j,tuple(float(x==self.axis2.currentText()) for x in 'XYZ'),tuple(map(float,self.pivot2.text().split(','))),0,self.drag.value()))
            self.tabs.setCurrentIndex(1);self.out.setPlainText(t('Beräknar…'))
            r=simulate(self.meshes,hs,allow_concave=True,advanced=self.advanced.isChecked(),friction=self.mu.value(),density=self.density.value(),duration=self.duration.value(),dt=self.dt.value())
            self.set_verdict('warning',t('Fysiktest genomfört. Numeriskt resultat, ej verifierad funktion.')+'\n'+t('Kontakt: {0}/{1} mätsteg | Max numerisk inträngning: {2:.4f} mm',r['contact_steps'],r['steps'],r['peak_penetration'])+'\n'+t('Slutvinklar: {0}',', '.join(f'{r["rows"][-1,1+k]:.2f}°' for k in range(len(hs)))))
            self.result_data=r;rows=r['rows'];self.out.setPlainText(t('Fysiktest klart – numeriskt resultat, inte ett godkännande.')+'\n'+t('MuJoCo-version: {0}; {1} beräkningssteg, dt {2:g} s.',r['version'],r['steps'],r['dt'])+'\n'+t('Kontaktsteg: {0}; största sammanlagda normalkraft: {1:.6g} N; tangentiell kraft: {2:.6g} N.',r['contact_steps'],r['peak_normal'],r['peak_tangent'])+'\n'+t('Största numeriska inträngning: {0:.5g} mm (mjuk kontaktmodell).',r['peak_penetration'])+'\n'+'\n'.join(t('{0}: slutvinkel {1:.3f}°, största absolutbelopp av reaktionsmoment {2:.6g} Nmm.',self.names[h.part],rows[-1,1+k],r['peak_reaction'][k]) for k,h in enumerate(hs))+'\n'+t('Inställningar: drivmoment {0:g} Nmm; lagerfriktion {1:g} Nmm; μ {2:g}; densitet {3:g} kg/m³. Ingen gravitation.',self.torque.value(),self.drag.value(),self.mu.value(),self.density.value())+'\n'+t('Fast viskös dämpning 1e-8 Nm·s/rad.')+'\n'+t('Kontaktkroppar per del: {0}.',', '.join(map(str,r['piece_counts'])))+'\n'+t('Kontaktmodellen är inte kalibrerad. Delgränser kan påverka krafterna. Elastisk deformation, slitage och brott ingår inte.'))
            self.out.appendPlainText(t('Tillagd kontaktvolym per del (mm³): {0}.',', '.join(f'{x:.4g}' for x in r['excess_mm3'])))
            if any(r['excess_mm3']):self.out.appendPlainText(t('Yttre approximation: överskottsvolymen är inte en gräns för lokalt spel. Kontakt och krafter kan avvika.'))
            self.out.moveCursor(QTextCursor.MoveOperation.Start);self.player=Playback(rows[:,0]);self.slider.setRange(0,len(rows)-1);self.slider.setEnabled(True);self.save.setEnabled(True);self.play.setEnabled(True);self.rewind.setEnabled(True);self.show_index(0);self.toggle_play()
        except Exception as e:self.invalidate();self.set_verdict('untested',t('Fysiktest avbrutet – se detaljer.'));self.tabs.setCurrentIndex(1);self.out.setPlainText(t('Fysiktest avbrutet: ')+t(str(e)))
    def frame(self,k):
        if self.result_data is None:return
        from core import rotation
        r=self.result_data;row=r['rows'][k];ms=[m.copy() for m in self.meshes]
        for j,h in enumerate(r['hinges']):ms[h.part].apply_transform(rotation(h.axis,h.pivot_mm,row[j+1]))
        hits=[];detail=''
        if self.mark_overlap.isChecked():
            try:
                hits=initial_hits(ms);detail=' | '+t('STL-överlapp i denna mätpunkt: {0}',len(hits))
            except Exception:detail=' | '+t('STL-kontroll misslyckades vid denna mätpunkt.')
        vectors=r['contact_frames'][k] if self.mark_force.isChecked() else []
        self.draw(ms,hits,vectors,r['peak_contact_force'])
        self.time.setText(t('Tid {0:.4f} s | normalkraft {1:.5g} N | tangentiell kraft {2:.5g} N',row[0],row[-3],row[-2])+detail)


class StrengthDialog(QDialog):
    def __init__(self,parent,mesh=None):
        super().__init__(parent);self.setWindowTitle(t('PLA – förenklad balk-FEM'));self.resize(720,650);self.result_data=None
        box=QVBoxLayout(self);note(box,t('Beräknar en ideal inspänd balk med linjär elastisk FEM, punktlast i fria änden och valfri axiallast. Rund massiv sektion kan även belastas med vridmoment. Ange verkliga sektionsmått; inte en 3D-FEM av STL.'))
        form=QFormLayout();box.addLayout(form);dims=sorted(mesh.extents,reverse=True) if mesh is not None else (30,4,4)
        self.shape=QComboBox();self.shape.addItem(t('Rektangulär massiv'),'rect');self.shape.addItem(t('Rund massiv'),'round');form.addRow(t('Tvärsnitt'),self.shape)
        self.length=spin(.1,1000,float(dims[0]),2,' mm');self.width=spin(.1,1000,float(dims[1]),2,' mm');self.height=spin(.1,1000,float(dims[2]),2,' mm')
        self.E=spin(1,100000,2500,0,' MPa');self.limit=spin(.1,2000,25,2,' MPa');self.force=spin(-1000,1000,1,3,' N');self.axial=spin(-1000,1000,0,3,' N');self.torque=spin(-1000,1000,0,3,' Nmm')
        for s,w in [('Fri längd',self.length),('Bredd eller diameter',self.width),('Höjd (böjriktning)',self.height),('Elasticitetsmodul E (antagande)',self.E),('Tillåten spänning (antagande)',self.limit),('Tvärlast vid änden',self.force),('Axiallast vid änden',self.axial),('Vridmoment (endast rund)',self.torque)]:form.addRow(t(s),w)
        note(box,t('PLA-exempel: E = 2500 MPa, spänningsgräns = 25 MPa, ν = 0,35 är valbara räkneantaganden, inte Bambu Lab A1 Mini- eller PLA-garantier. STL-mått föreslås från begränsningslådan. Justera eller använd en provstav.'))
        self.out=result_box(box);row=QHBoxLayout();box.addLayout(row);b=QPushButton(t('Beräkna hållfasthet'));b.clicked.connect(self.calculate);row.addWidget(b);self.save=QPushButton(t('Spara resultat'));self.save.setEnabled(False);self.save.clicked.connect(lambda:export(self,self.out.toPlainText()));row.addWidget(self.save);close=QPushButton(t('Stäng'));close.clicked.connect(self.accept);row.addWidget(close)
        self.shape.currentIndexChanged.connect(self.shape_change);self.shape_change()
        for w in [self.length,self.width,self.height,self.E,self.limit,self.force,self.axial,self.torque]:w.valueChanged.connect(self.invalidate)
        self.shape.currentIndexChanged.connect(self.invalidate)
    def shape_change(self,*_):
        round_=self.shape.currentData()=='round';self.height.setEnabled(not round_);self.torque.setEnabled(round_)
        if not round_:self.torque.setValue(0)
    def invalidate(self,*_):
        self.result_data=None;self.save.setEnabled(False);self.out.clear()
    def calculate(self):
        self.invalidate()
        try:
            r=beam(self.length.value(),self.width.value(),self.height.value(),self.E.value(),self.limit.value(),self.force.value(),self.axial.value(),self.torque.value(),self.shape.currentData());self.result_data=r
            msg=t('12 balkelement – linjär elastisk uppskattning.')+'\n'+t('Ändnedböjning: {0:.5g} mm; axiell längdändring: {1:.5g} mm; vridning: {2:.5g}°.',r['tip'],r['axial_extension'],r['twist_deg'])+'\n'+t('Böjspänning: {0:.5g} MPa; konservativ kombinerad jämförelsespänning: {1:.5g} MPa.',r['bending'],r['stress'])+'\n'+t('Kvot antagen gräns / spänning: {0:.4g}.',r['factor'])+'\n'+t('Inspänningsreaktion: {0:.5g} N; moment: {1:.5g} Nmm.',r['reaction'],r['moment'])+'\n'+t('Mått L/B/H: {0:g}/{1:g}/{2:g} mm; E {3:g} MPa; gräns {4:g} MPa; tvärlast {5:g} N; axiallast {6:g} N; moment {7:g} Nmm.',self.length.value(),self.width.value(),self.height.value(),self.E.value(),self.limit.value(),self.force.value(),self.axial.value(),self.torque.value())+'\n'+(t('Varning: stor nedböjning – linjär modell otillförlitlig.') if not r['small_deflection'] else t('Liten beräknad nedböjning.'))+'\n'+t('Ingen verifiering av lagerbindning, infill, spänningskoncentrationer, utmattning, knäckning eller brott. Kvoten är inte en certifierad säkerhetsfaktor.')
            self.out.setPlainText(msg);self.save.setEnabled(True)
        except Exception as e:self.out.setPlainText(t('Beräkning avbruten: ')+t(str(e)))
