from i18n import t, language, set_language, switch_text, install_qt_language
import json, sys, time, os
from datetime import datetime
from PySide6.QtGui import QColor, QIcon, QPixmap, QPainter, QPen
from colors import part_color, COLLISION
from simulation import RotationRun, collision_parts, VOLUME_EPS
from motion_dialog import MotionDialog
from assembly_dialog import AssemblyDialog
from plan_dialog import PlanDialog
from planner import animation_frames
from gear_network import direction_arrow
from features import detect, describe, frame
from gears import identify, external_ratio
from PySide6.QtCore import QTimer, QSettings, Qt
from solid import intersection, insertion as solid_insertion
from pathlib import Path
import numpy as np
import trimesh
import pyvista as pv
from pyvistaqt import QtInteractor
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QListWidget, QFileDialog, QInputDialog, QMessageBox, QLabel, QListWidgetItem, QToolButton, QMenu, QSizePolicy, QDialog, QPlainTextEdit
from analysis_dialogs import PhysicsDialog, StrengthDialog
from pose_dialog import PoseDialog
from repair import verified_pose
from multi_repair import verify_multi,comparison,diagnosis
from multi_repair_dialog import MultiRepairDialog
from verdict import verdict
from mechanics import pairs, coaxial_candidate, ratchet_poses, motion
from core import load, inspect, overlap, surface_contacts, sweep, rotation, insertion

class Window(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle(t('PrintSim 3D v0.9 – montering och rörelsetest'))
        self.resize(1180, 820)
        self.parts = []
        self._assembly_undo = None
        self._batch_undo = None
        self._plan = None
        self._plan_iter = None
        self._history = []
        self._run = None
        self._state = 'idle'
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.timer_tick)
        self._edit_buttons = []
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        panel = QWidget()
        panel.setMinimumWidth(345)
        side = QVBoxLayout(panel)
        layout.addWidget(panel, 1)
        header=QHBoxLayout()
        self.parts_label=QLabel(t('Delar (markera den drivande delen före rotation)'));self.parts_label.setWordWrap(True);header.addWidget(self.parts_label,1)
        self.flags={}
        for lang,key in [('sv','Svenska'),('en','Engelska')]:
            b=QPushButton();b.setIcon(self.flag_icon(lang));b.setFixedWidth(37);b.setCheckable(True);b.setChecked(language()==lang);b.setToolTip(t(key));b.clicked.connect(lambda checked=False,l=lang:self.change_language(l));header.addWidget(b);self.flags[lang]=b
        side.addLayout(header)
        self.items = QListWidget()
        self.items.setMinimumHeight(65)
        self.items.setMaximumHeight(95)
        side.addWidget(self.items)
        self.items.currentRowChanged.connect(self.info)
        self.categories={};self._menu_actions=[];self._category_keys={}
        def category(key, entries):
            h=QToolButton();h.setText(t(key));h.setCheckable(True)
            h.setArrowType(Qt.ArrowType.RightArrow);h.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            h.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
            h.setStyleSheet('QToolButton { font-weight: 600; padding: 3px; text-align: left; }')
            body=QWidget();v=QVBoxLayout(body);v.setContentsMargins(5,0,0,0);v.setSpacing(2)
            for title,fn in entries:
                b=QPushButton(t(title));v.addWidget(b);self._edit_buttons.append(b)
                if isinstance(fn,list):
                    menu=QMenu(b);b.setMenu(menu)
                    for k,callback in fn:
                        a=menu.addAction(t(k));a.triggered.connect(callback);self._menu_actions.append((a,k))
                else:b.clicked.connect(fn)
            side.addWidget(h);side.addWidget(body);body.hide()
            self.categories[key]=(h,body);self._category_keys[h]=key
            h.clicked.connect(lambda checked,k=key:self.show_category(k if checked else None))
        category('Projekt',[('Importera STL',self.add),('Öppna projekt',self.open),('Spara projekt',self.save)])
        category('Montering',[('Automontera vald del',self.auto_assemble),('Montera flera delar',self.multi_assemble),('Identifiera axlar och hål',self.feature_scan),('Föreslå positionsjustering',self.pose_repair),('Förbättra flera delar',self.multi_repair),('Fler monteringsverktyg…',[('Ångra automatisk montering',self.undo_assembly),('Centrera vald del mot annan',self.center_part),('Flytta XYZ (mm)',lambda:self.transform(False)),('Rotera XYZ (grader)',lambda:self.transform(True)),('Manuellt monteringstest',self.insert_test),('Testa montering automatiskt',self.auto_insert)])])
        category('Simulering',[('Analysera alla delar',self.all_check),('Simulera rotation',self.animate_motion),('Fysiksimulering',self.physics_dialog),('Tandräkning (experimentell)',self.gear_scan),('Fler analysverktyg…',[('Kontrollera ytkontakt',self.check),('Rotera runt axel',self.axis_rotate),('Testa rotation (två delar)',self.run_sweep),('Kontrollera kollision',self.solid_check),('Visa normala färger',lambda:self.redraw())])])
        category('Hållfasthet',[('PLA-hållfasthet',self.strength_dialog)])
        category('Exempel',[('Flerdelsexempel (4 delar)',self.multi_example),('Kugghjulståg (3 delar)',self.train_example),('Axel- och hålexempel',self.assembly_example),('Montera dubbelspärr (exempel)',self.ratchet),('Rörelsetest (exempel)',self.motion_example),('Fysiktest (arm och hinder)',self.physics_example),('Kronhjul (V8.1)',self.crown_example),('Kronhjul mot provhinder',self.crown_contact_example),('Kronhjul + pinjong (beta)',self.pinion_example),('Tandkontakt (2 delar, beta)',self.contact_example)])
        self.show_category('Exempel')
        side.addStretch(1)
        controls = QHBoxLayout()
        side.addLayout(controls)
        self.pause_button = QPushButton(t('Pausa'))
        self.pause_button.clicked.connect(self.toggle_pause)
        controls.addWidget(self.pause_button)
        self.pause_button.setEnabled(False)
        self.reset_button = QPushButton(t('Återställ rörelse'))
        self.reset_button.clicked.connect(self.reset_motion)
        controls.addWidget(self.reset_button)
        self.reset_button.setEnabled(False)
        self.apply_plan_button = QPushButton(t('Använd monteringsplan'))
        self.apply_plan_button.clicked.connect(self.apply_preview_plan)
        self.apply_plan_button.setEnabled(False)
        self.apply_plan_button.hide()
        side.addWidget(self.apply_plan_button)
        statusrow = QHBoxLayout()
        side.addLayout(statusrow)
        self.result_badge = QLabel(t('Resultat'))
        self.result_badge.setWordWrap(True)
        statusrow.addWidget(self.result_badge, 1)
        history = self.history_button = QPushButton(t('Testhistorik'))
        history.clicked.connect(self.show_history)
        statusrow.addWidget(history)
        self.status = QPlainTextEdit()
        self.status.setReadOnly(True)
        self.status.setMinimumHeight(75)
        self.status.setMaximumHeight(120)
        self.status.setPlainText(t('Importera STL-filer för att börja.'))
        side.addWidget(self.status)
        self.view = QtInteractor(root)
        layout.addWidget(self.view.interactor, 4)
        self.view.set_background('#20252d')
        self.view.add_axes()

    def show_category(self,key):
        for k,(h,body) in self.categories.items():
            expanded=k==key
            h.setChecked(expanded);h.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow);body.setVisible(expanded)

    def contact_example(self):
        self.load_demo('contact_gears',t('Tandkontakt: två förenklade testkugghjul. Öppna Fysiksimulering, välj första som drivande och andra som passiv. Exemplet är inte en utskriftsmodell.'))

    @staticmethod
    def flag_icon(lang):
        pix=QPixmap(48,30);pix.fill(QColor('#006aa7' if lang=='sv' else '#012169'));p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if lang=='sv':
            p.fillRect(14,0,6,30,QColor('#fecc00'));p.fillRect(0,12,48,6,QColor('#fecc00'))
        else:
            for col,width in [('#ffffff',7),('#c8102e',3)]:
                p.setPen(QPen(QColor(col),width));p.drawLine(0,0,48,30);p.drawLine(0,30,48,0)
            p.fillRect(0,10,48,10,QColor('white'));p.fillRect(19,0,10,30,QColor('white'));p.fillRect(0,12,48,6,QColor('#c8102e'));p.fillRect(21,0,6,30,QColor('#c8102e'))
        p.end();return QIcon(pix)

    def change_language(self,lang):
        if self._state!='idle':
            for key,b in self.flags.items():b.setChecked(key==language())
            return
        previous=language()
        set_language(lang);QSettings('PrintSim','PrintSim3D').setValue('language',lang);install_qt_language(QApplication.instance())
        self.setWindowTitle(t('PrintSim 3D v0.9 – montering och rörelsetest'))
        for widget in [self.parts_label,*self._edit_buttons,self.pause_button,self.reset_button,self.apply_plan_button,self.history_button]:
            widget.setText(switch_text(widget.text(),previous))
        for header,key in self._category_keys.items():header.setText(t(key))
        for action,key in self._menu_actions:action.setText(t(key))
        for key,b in self.flags.items():b.setChecked(key==lang);b.setToolTip(t('Svenska' if key=='sv' else 'Engelska'))
        self.redraw()

    def ready_badge(self):
        title,color=verdict('untested');self.result_badge.setText(title);self.result_badge.setStyleSheet(f'color:#18212B;background:{color};font-weight:600;padding:3px;border-radius:4px;')

    def physics_example(self):
        self.load_demo('physics',t('Fysikexempel: välj första delen och kör Fysiksimulering med standardvärden.'))

    def crown_example(self):
        if self.parts and QMessageBox.question(self,t('Ersätt monteringen?'),t('Exemplet ersätter de aktuella delarna. Spara först om du vill behålla dem.'))!=QMessageBox.StandardButton.Yes:return
        p=Path(__file__).parent/'examples'/'V8_1_kronhjul_30T_m0.500.stl'
        self.parts=[(str(p),load(p),np.eye(4))];self.refresh_items([p.name]);self.redraw(True);self.status.setPlainText(t('Kronhjulet är en tidigare STL-modell. Välj Kronhjul mot provhinder för experimentell kontaktfysik.'))

    def crown_contact_example(self):
        self.load_demo('crown_contact',t('Kronhjul V8.1 med fast provhinder. Detta är inte motorns pinjong. Öppna Fysiksimulering och använd avancerad geometri.'))
    
    def pinion_example(self):
        self.load_demo('crown_pinion',t('Kronhjul och syntetisk 10T-pinjong m0,5. Fysiktestet är experimentellt; inte en exakt motor eller utskriftsmodell.'))

    def pose_repair(self):
        if not 2<=len(self.parts)<=8:
            QMessageBox.information(self,t('Föreslå positionsjustering'),t('Importera 2–8 delar.'));return
        original=list(self.parts);ms=self.meshes()
        d=PoseDialog(self,ms,[Path(p).name for p,_,_ in original],max(0,self.items.currentRow()),self.render_scene)
        corner=self.mapToGlobal(self.rect().topLeft());screen=self.screen().availableGeometry()
        d.move(max(screen.left(),corner.x()+8),max(screen.top(),corner.y()+34))
        d.exec()
        if d.chosen is None:self.redraw();return
        try:
            p=d.chosen;preview,hits=verified_pose(ms,p)
            new=list(original);path,m,pose=new[p.part];new[p.part]=(path,m,p.transform@pose)
            self.parts=new;self._batch_undo=(original,new);self._assembly_undo=None
            self.render_scene(preview,hits)
            detail=t('Positionsförslag använt. {0} kvarvarande kollisionspar. Kontrollera avsedd funktion.',len(hits))
            if hits:detail+='\n'+self.hit_summary(hits)
            self.status.setPlainText(detail);self.record_result(t('Föreslå positionsjustering'),'fail' if hits else 'pass',detail)
        except Exception as e:self.parts=original;self.redraw();QMessageBox.warning(self,t('Föreslå positionsjustering'),str(e))

    def multi_repair(self):
        if not 2<=len(self.parts)<=8:
            QMessageBox.information(self,t('Förbättra flera delar'),t('Importera 2–8 delar.'));return
        original=list(self.parts);ms=self.meshes();names=[Path(p).name for p,_,_ in original]
        d=MultiRepairDialog(self,ms,names,max(0,self.items.currentRow()),self.render_scene)
        corner=self.mapToGlobal(self.rect().topLeft());screen=self.screen().availableGeometry()
        d.move(max(screen.left(),corner.x()+8),max(screen.top(),corner.y()+34))
        d.exec()
        if d.chosen is None:self.redraw();return
        try:
            plan=d.chosen;preview,hits=verify_multi(ms,plan)
            new=list(original)
            for p in plan.steps:
                path,m,pose=new[p.part];new[p.part]=(path,m,p.transform@pose)
            self.parts=new;self._batch_undo=(original,new);self._assembly_undo=None
            self.render_scene(preview,hits)
            detail=comparison(plan.before,hits)+'\n'+diagnosis(hits,names,preview)
            self.status.setPlainText(detail);self.record_result(t('Förbättra flera delar'),'fail' if hits else 'pass',detail)
        except Exception as e:
            self.parts=original;self.redraw();QMessageBox.warning(self,t('Förbättra flera delar'),str(e))

    def physics_dialog(self):
        if len(self.parts)<2:
            QMessageBox.information(self,t('Fysiksimulering'),t('Öppna fysikexemplet eller importera minst två delar.'));return
        try:
            d=PhysicsDialog(self,self.meshes(),[Path(p).name for p,_,_ in self.parts],max(0,self.items.currentRow()),lambda ms:self.render_scene(ms),scene_preview=lambda ms,hits,vectors,peak:self.render_scene(ms,hits,force_vectors=vectors,force_peak=peak))
            # Left-aligned compact modal panel so the 3D viewport remains visible.
            screen=self.screen().availableGeometry()
            corner=self.mapToGlobal(self.rect().topLeft())
            d.move(max(screen.left(),corner.x()+8),max(screen.top(),corner.y()+34))
            d.exec();self.redraw()
            if d.start_hits:
                self.render_scene(self.meshes(),d.start_hits)
                self.status.setPlainText(t('{0} kollisionspar. Fysiktest blockerat. Åtgärda överlapp före utskrift.',len(d.start_hits))+'\n'+self.hit_summary(d.start_hits))
                self.record_result(t('Fysiksimulering'),'fail',self.status.toPlainText())
            elif d.result_data is not None:
                self.status.setPlainText(t('Fysiktest genomfört. Numeriskt resultat, ej verifierad funktion.'));self.record_result(t('Fysiksimulering'),'numeric',d.report_text())
        except Exception as e:
            self.redraw();QMessageBox.warning(self,t('Kunde inte öppna analysen'),str(e))

    def strength_dialog(self):
        i=self.items.currentRow();m=self.meshes()[i] if 0<=i<len(self.parts) else None
        d=StrengthDialog(self,m);d.exec()
        if d.result_data is not None:
            self.status.setPlainText(t('Hållfasthetsberäkning klar. Se Testhistorik.'));self.record_result(t('PLA-hållfasthet'),'numeric',d.out.toPlainText())

    def record_result(self, kind, state, details):
        labels = {'pass': verdict('pass')[0], 'fail': verdict('fail')[0], 'partial': t('Ofullständigt'), 'error': t('Avbrutet'), 'plan': t('Monteringsförslag'), 'numeric':verdict('warning')[0]}
        colors = {'pass': '#7DE5A6', 'fail': '#FF7070', 'partial': '#FFD166', 'error': '#FFD166', 'plan': '#7DDDEB','numeric':'#FFE2A2'}
        stamp = datetime.now().strftime('%H:%M:%S')
        label = labels.get(state, state)
        self._history.append((stamp, kind, label, details))
        self.result_badge.setText(t('Senast: {0}', label))
        self.result_badge.setStyleSheet(f"color: #18212B; background: {colors.get(state, '#dddddd')}; font-weight:600; padding:3px; border-radius:4px;")

    def history_text(self):
        return '\n\n'.join((f'{stamp} | {kind} | {label}\n{details}' for stamp, kind, label, details in self._history)) or t('Inga tester i denna session.')

    def show_history(self):
        d = QDialog(self)
        d.setWindowTitle(t('Testhistorik – nuvarande session'))
        d.resize(740, 460)
        layout = QVBoxLayout(d)
        label = QLabel(t('Historik för provade positioner och projekt i denna session, inte ett intyg för den aktuella geometrin.'))
        label.setWordWrap(True)
        layout.addWidget(label)
        layout.addWidget(QLabel(t('Värden från tidigare test visas på testspråket.')))
        txt = QPlainTextEdit()
        txt.setReadOnly(True)
        txt.setPlainText(self.history_text())
        layout.addWidget(txt)
        row = QHBoxLayout()
        layout.addLayout(row)

        def save_history():
            p, _ = QFileDialog.getSaveFileName(d, t('Spara testhistorik'), 'PrintSim_testhistorik.txt', t('Text (*.txt)'))
            if p:
                Path(p).write_text(self.history_text(), encoding='utf-8')
        save = QPushButton(t('Spara resultat'))
        save.clicked.connect(save_history)
        row.addWidget(save)
        close = QPushButton(t('Stäng'))
        close.clicked.connect(d.accept)
        row.addWidget(close)
        d.exec()

    def add(self):
        paths, _ = QFileDialog.getOpenFileNames(self, t('Importera STL'), '', 'STL (*.stl)')
        if not paths:
            return
        try:
            new = [(p, load(p), np.eye(4)) for p in paths]
            self.parts.extend(new)
            self.refresh_items([Path(p).name for p, _, _ in self.parts])
            self.redraw(True)
        except Exception as e:
            QMessageBox.warning(self, t('Import error'), str(e))

    def meshes(self):
        return [m.copy().apply_transform(t) for _, m, t in self.parts]

    def add_item(self, name, i):
        swatch = QPixmap(16, 16)
        swatch.fill(QColor(part_color(i)))
        self.items.addItem(QListWidgetItem(QIcon(swatch), name))

    def refresh_items(self, names):
        self.items.clear()
        for i, name in enumerate(names):
            self.add_item(name, i)
        if names:
            self.items.setCurrentRow(0)

    @staticmethod
    def poly(mesh):
        faces = np.column_stack((np.full(len(mesh.faces), 3), mesh.faces)).ravel()
        return pv.PolyData(mesh.vertices, faces)

    def render_scene(self, ms, hits=(), reset=False, feature_index=None, part_indices=None, motion_joints=None, forward=1, force_vectors=(), force_peak=0.):
        affected = collision_parts(hits)
        self._collision_visible = bool(affected)
        camera = self.view.camera_position if not reset and self.view.renderer.actors else None
        self.view.clear()
        self.view.enable_lightkit()
        self.view.add_axes()
        for i, m in enumerate(ms):
            part_id = part_indices[i] if part_indices is not None else i
            poly = self.poly(m)
            self.view.add_mesh(poly, color=part_color(part_id), opacity=(0.25 if i in affected else 0.14) if affected else (0.28 if i == feature_index else 0.12) if feature_index is not None else 1.0, show_edges=False, reset_camera=False, name=f'part_{i}')
            if i in affected:
                self.view.add_mesh(poly.outline(), color=COLLISION, line_width=3, lighting=False, reset_camera=False, name=f'collision_frame_{i}')
        for i, j, v, m in hits:
            if v > VOLUME_EPS and m is not None:
                self.view.add_mesh(self.poly(m), color=COLLISION, opacity=1.0, lighting=False, show_edges=False, reset_camera=False, name=f'collision_{i}_{j}')
        if motion_joints:
            for i, joint in motion_joints.items():
                if not joint.ratio:
                    continue
                pts, tangent, radius = direction_arrow(joint, ms[i], forward)
                color = part_color(i)
                self.view.add_mesh(pv.lines_from_points(pts), color=color, line_width=4, lighting=False, reset_camera=False, name=f'arrow_arc_{i}')
                self.view.add_mesh(pv.Arrow(start=pts[-1] - tangent * radius * 0.17, direction=tangent, scale=radius * 0.38, tip_length=0.55, tip_radius=0.17, shaft_radius=0.06), color=color, lighting=False, reset_camera=False, name=f'arrow_tip_{i}')
        if force_vectors and force_peak>0:
            all_bounds=np.array([m.bounds for m in ms])
            span=float(np.max(all_bounds[:,1,:].max(axis=0)-all_bounds[:,0,:].min(axis=0)))
            points=[];labels=[]
            for k,(pos,force,mag) in enumerate(force_vectors):
                direction=np.asarray(force)/mag
                size=max(span*.025,span*.22*mag/force_peak)
                self.view.add_mesh(pv.Arrow(start=pos,direction=direction,scale=size,tip_length=.3,tip_radius=.12,shaft_radius=.035),color='#FF9A32',lighting=False,reset_camera=False,name=f'force_{k}')
                points.append(np.asarray(pos)+direction*size);labels.append(f'{mag:.4g} N')
            self.view.add_point_labels(np.asarray(points),labels,point_size=0,font_size=11,text_color='white',shape_color='#523314',shape_opacity=.85,always_visible=True,reset_camera=False,name='force_labels')
            self.view.add_text(t('Orange: beräknad kontaktkraft (N), relativ pillängd'),position='lower_right',font_size=10,color='#FF9A32',name='force_legend')
        if affected:
            self.view.add_text(t('KOLLISION: rott = overlapp / ram runt berord del'), position='upper_left', font_size=10, color=COLLISION, name='collision_legend')
        if reset:
            self.view.reset_camera()
        elif camera is not None:
            self.view.camera_position = camera
        self.view.render()

    def redraw(self, reset=False):
        self.render_scene(self.meshes(), reset=reset)
        if self._state=='idle':self.ready_badge()
        self.info(self.items.currentRow())

    def info(self, i):
        if self._state != 'idle' or getattr(self, '_collision_visible', False):
            return
        if 0 <= i < len(self.parts):
            data=inspect(self.meshes()[i]);self.status.setPlainText('\n'.join(f'{t(label)}: '+(t('Ja' if data[key] else 'Nej') if isinstance(data[key],bool) else str(data[key])) for key,label in [('size_mm','Storlek XYZ (mm)'),('watertight','Sluten modell'),('winding_consistent','Konsekventa normaler'),('faces','Trianglar')]))
        else:
            self.status.setPlainText(t('Importera STL-filer för att börja.'))

    def hit_summary(self, hits):
        return '\n'.join((t('{0} / {1}: {2:.6f} mm³', Path(self.parts[i][0]).name, Path(self.parts[j][0]).name, v) for i, j, v, _ in hits))

    def transform(self, rotate):
        i = self.items.currentRow()
        if i < 0:
            return
        s, ok = QInputDialog.getText(self, t('Transform'), t('X, Y, Z (comma separated)'))
        if not ok:
            return
        try:
            x, y, z = map(float, s.split(','))
            p, m, t = self.parts[i]
            if rotate:
                r = trimesh.transformations.euler_matrix(*np.radians([x, y, z]))
                c = m.copy().apply_transform(t).centroid
                r[:3, 3] = c - r[:3, :3] @ c
            else:
                r = trimesh.transformations.translation_matrix([x, y, z])
            self.parts[i] = (p, m, r @ t)
            self.redraw()
        except Exception as e:
            QMessageBox.warning(self, t('Invalid transform'), str(e))

    def check(self):
        ms = self.meshes()
        hits = [t('{0} / {1}: {2} contacts', i + 1, j + 1, surface_contacts(ms[i], ms[j])) for i in range(len(ms)) for j in range(i + 1, len(ms))]
        QMessageBox.information(self, t('Triangle surface contacts'), '\n'.join(hits) or t('Import at least two parts.'))

    def axis_rotate(self):
        i = self.items.currentRow()
        if i < 0:
            return
        s, ok = QInputDialog.getText(self, t('Axis rotation'), t('Axis XYZ, pivot XYZ, degrees'), text='0,0,1,0,0,0,15')
        if not ok:
            return
        try:
            v = list(map(float, s.split(',')))
            p, m, t = self.parts[i]
            self.parts[i] = (p, m, rotation(v[:3], v[3:6], v[6]) @ t)
            self.redraw()
        except Exception as e:
            QMessageBox.warning(self, t('Error'), str(e))

    def run_sweep(self):
        if len(self.parts) != 2:
            QMessageBox.warning(self, t('Sweep'), t('Import exactly two parts.'))
            return
        s, ok = QInputDialog.getText(self, t('Sweep'), t('Axis A XYZ, pivot A XYZ, axis B XYZ, pivot B XYZ, signed ratio B/A, steps'), text='0,0,1,0,0,0,1,0,0,0,0,0,-0.333333,36')
        if not ok:
            return
        try:
            v = list(map(float, s.split(',')))
            a, b = self.meshes()
            result = sweep(a, b, v[:3], v[3:6], int(v[13]), v[12], v[6:9], v[9:12])
            QMessageBox.information(self, t('Sampled contacts'), '\n'.join((f'{d:.1f}°: {n}' for d, n in result)))
        except Exception as e:
            QMessageBox.warning(self, t('Error'), str(e))

    def insert_test(self):
        if len(self.parts) != 2 or self.items.currentRow() < 0:
            QMessageBox.warning(self, t('Insertion'), t('Import exactly two parts and select the moving part.'))
            return
        s, ok = QInputDialog.getText(self, t('Insertion'), t('Axis XYZ, sample spacing (mm)'), text='0,0,1,0.25')
        if not ok:
            return
        try:
            x, y, z, step = map(float, s.split(','))
            axis = np.array([x, y, z])
            i = self.items.currentRow()
            ms = self.meshes()
            a, b = (ms[i], ms[1 - i])
            result = insertion(a, b, axis, step)
            axis = axis / np.linalg.norm(axis)
            free = [k for k, (d, n) in enumerate(result) if n == 0 and any((v for _, v in result[:k])) and any((v for _, v in result[k + 1:]))]
            blocked = bool(free)
            msg = t('{0} sampled positions. {1} with surface contacts.\n', len(result), sum((n > 0 for d, n in result)))
            msg += t('An internal contact-free region is separated from both ends by detected contacts. Straight insertion into that region is blocked in this alignment.') if blocked else t('No isolated contact-free region detected. This does not establish assemblability.')
            hits = [(d, n) for d, n in result if n]
            if hits:
                d, n = max(hits, key=lambda v: v[1])
                ghost = a.copy().apply_translation(axis * d)
                faces = np.column_stack((np.full(len(ghost.faces), 3), ghost.faces)).ravel()
                self.redraw()
                self.view.add_mesh(pv.PolyData(ghost.vertices, faces), color=COLLISION, opacity=0.55, name='blocked_sample')
                self.view.render()
                msg += t('\nRed overlay: moving part at sampled offset {0:.2f} mm (not exact contact area).', d)
            QMessageBox.information(self, t('Sampled insertion'), msg + t('\nSurface intersections only; no continuous collision, containment or force analysis.'))
        except Exception as e:
            QMessageBox.warning(self, t('Insertion error'), str(e))

    def all_check(self):
        self.ready_badge()
        if len(self.parts) < 2:
            QMessageBox.information(self, t('Alla delar'), t('Importera minst två delar.'))
            return
        try:
            ms = self.meshes()
            run = RotationRun(ms, {}, [Path(p).name for p, _, _ in self.parts])
            ms, hits = run.frame(0)
            self.render_scene(ms, hits)
            n = len(ms) * (len(ms) - 1) // 2
            self.status.setPlainText(verdict('fail' if hits else 'pass')[0]+'\n'+t('{0} par kontrollerade. ', n) + (t('{0} kollisionspar.\n', len(hits)) + self.hit_summary(hits) if hits else t('Ingen volymöverlapp vid denna position.')))
            self.record_result(t('Statisk kollisionskontroll'), 'fail' if hits else 'pass', self.status.toPlainText())
            QMessageBox.information(self, t('Alla delar'), self.status.toPlainText() + t('\nNoll volym är inte bevis på tillräckligt spel.'))
        except Exception as e:
            QMessageBox.warning(self, t('Analys avbruten'), str(e))

    def ratchet(self):
        if self.parts and QMessageBox.question(self, t('Ersätt monteringen?'), t('Exemplet ersätter de aktuella delarna. Spara först om du vill behålla dem.')) != QMessageBox.StandardButton.Yes:
            return
        poses = ratchet_poses()
        folder = Path(__file__).parent / 'examples' / 'assembly'
        try:
            parts = [(str(folder / name), load(folder / name), t) for name, t in poses.items()]
            self.parts = parts
            self.refresh_items(list(poses))
            self.redraw(True)
            self.status.setPlainText(t('Förinställd CAD-montering. Spärrens riktning och passform är inte verifierade.'))
        except Exception as e:
            QMessageBox.warning(self, t('Fel'), str(e))

    def assembly_example(self):
        if self.parts and QMessageBox.question(self, t('Ersätt monteringen?'), t('Exemplet ersätter de aktuella delarna. Spara först om du vill behålla dem.')) != QMessageBox.StandardButton.Yes:
            return
        folder = Path(__file__).parent / 'examples' / 'fit'
        self.parts = [(str(folder / name), load(folder / name), np.eye(4)) for name in ['01_axel.stl', '02_hallare.stl']]
        self.refresh_items([Path(p).name for p, _, _ in self.parts])
        self.redraw(True)
        self.status.setPlainText(t('Exempel: Ø6 mm axel och Ø6,4 mm hål, axeln ligger snett åt sidan. Välj Automontera vald del och sedan Hitta monteringsförslag.'))

    def feature_scan(self):
        i = self.items.currentRow()
        if not 0 <= i < len(self.parts):
            return
        try:
            ms = self.meshes()
            features = detect(ms[i])
            self.render_scene(ms, feature_index=i if features else None)
            lines = []
            for k, c in enumerate(features):
                start = c.center - c.axis * c.length / 2
                end = c.center + c.axis * c.length / 2
                color = '#7DE5A6' if c.kind == 'hole' else '#7DDDEB'
                self.view.add_mesh(pv.Line(start - c.axis * 0.7, end + c.axis * 0.7), color=color, line_width=5, lighting=False, reset_camera=False, name=f'axis_{k}')
                u, v, a = frame(c.axis)
                theta = np.linspace(0, 2 * np.pi, 73)
                for j, point in enumerate((start, end)):
                    ring = point + c.radius * (np.cos(theta)[:, None] * u + np.sin(theta)[:, None] * v)
                    self.view.add_mesh(pv.lines_from_points(ring), color=color, line_width=3, lighting=False, reset_camera=False, name=f'ring_{k}_{j}')
                lines.append(t('{0} | centrum {1} | riktning {2}', describe(c), np.round(c.center, 3).tolist(), np.round(c.axis, 3).tolist()))
            self.view.render()
            self.status.setPlainText(t('{0} runda ytor hittade.\n', len(features)) + '\n'.join(lines) if features else t('Ingen komplett rund axel- eller hålyta hittades. Delar med D-form, gängor eller partiella bågar kan missas.'))
        except Exception as e:
            QMessageBox.warning(self, t('Identifiering avbruten'), str(e))

    def gear_scan(self):
        if not self.parts:
            return
        try:
            i = self.items.currentRow()
            ms = self.meshes()
            names = [Path(p).name for p, _, _ in self.parts]
            profiles = []
            lines = []
            for name, m in zip(names, ms):
                g = identify(m)
                profiles.append(g)
                lines.append(f'{name}: ' + (t('{0} periodiska tänder/lober; uppskattad modul {1:.3f} mm', g.teeth, g.module_estimate) if g else t('ingen tillräckligt tydlig rak tandprofil')))
            if 0 <= i < len(ms) and profiles[i]:
                for j, g in enumerate(profiles):
                    if i != j and g:
                        lines.append(t('Om direkt utvändigt ingrepp {0} → {1}: föreslagen utväxling {2:.6g}', names[i], names[j], external_ratio(profiles[i], g)))
            self.status.setPlainText(t('EXPERIMENTELL TANDRÄKNING\n') + '\n'.join(lines) + t('\nIngen verifiering av involutprofil, modul, centrumavstånd eller ingrepp. Kronhjul stöds inte.'))
            QMessageBox.information(self, t('Tandprofiler'), self.status.toPlainText())
        except Exception as e:
            QMessageBox.warning(self, t('Tandräkning avbruten'), str(e))

    def auto_assemble(self):
        moving = self.items.currentRow()
        if len(self.parts) < 2 or moving < 0:
            QMessageBox.information(self, t('Automontering'), t('Importera minst två delar och markera den del som ska flyttas.'))
            return
        original = self.meshes()
        names = [Path(p).name for p, _, _ in self.parts]

        def preview(proposal):
            if proposal is None:
                self.redraw()
                return
            ms = list(original)
            ms[moving] = original[moving].copy().apply_transform(proposal.transform)
            _, hits = RotationRun(ms, {}, names).frame(0)
            self.render_scene(ms, hits, reset=True)
            self.status.setPlainText(t('Förhandsvisning – ursprunglig montering ändras först när du använder förslaget.'))
        d = AssemblyDialog(self, original, names, moving, preview)
        if d.exec() != QDialog.DialogCode.Accepted or d.chosen is None:
            self.redraw(True)
            return
        p, m, t = self.parts[moving]
        new_t = d.chosen.transform @ t
        try:
            placed = list(original)
            placed[moving] = m.copy().apply_transform(new_t)
            _, hits = RotationRun(placed, {}, names).frame(0)
            if any((moving in (i, j) for i, j, _, _ in hits)):
                raise ValueError(t('Kollision i den slutliga STL-transformen. Monteringen ändrades inte.'))
        except Exception as e:
            self.redraw(True)
            QMessageBox.warning(self, t('Monteringen inte ändrad'), str(e))
            return
        self._batch_undo = None
        self._assembly_undo = (moving, p, m, t.copy(), new_t.copy())
        self.parts[moving] = (p, m, new_t)
        self.redraw(True)
        self.status.setPlainText(t('Monteringsförslag placerat: {0} mot {1}.\nMinsta geometriska diametrala spel: {2:.3f} mm.\nIngen volymöverlapp längs minst en provad insättningsväg i mätpunkterna. Kontrollera alla delar och testa rotation innan utskrift.', names[moving], names[d.target_index], d.chosen.match.conservative))

    def undo_assembly(self):
        if self._batch_undo is not None:
            old, new = self._batch_undo
            if len(self.parts) != len(new) or any((p != q or m is not n or (not np.array_equal(t, u)) for (p, m, t), (q, n, u) in zip(self.parts, new))):
                self._batch_undo = None
                QMessageBox.information(self, t('Ångra'), t('Projektet har ändrats efter monteringen. Ingen ändring gjordes.'))
                return
            self.parts = old
            self._batch_undo = None
            self.redraw(True)
            self.status.setPlainText(t('Flerdelsmontering ångrad.'))
            return
        if self._assembly_undo is None:
            QMessageBox.information(self, t('Ångra'), t('Ingen automatisk montering att ångra.'))
            return
        i, p, m, old, new = self._assembly_undo
        if i >= len(self.parts) or self.parts[i][0] != p or self.parts[i][1] is not m or (not np.array_equal(self.parts[i][2], new)):
            self._assembly_undo = None
            QMessageBox.information(self, t('Ångra'), t('Delen har ändrats sedan monteringen; tidigare placering återställs inte.'))
            return
        self.parts[i] = (p, m, old)
        self._assembly_undo = None
        self.redraw(True)
        self.status.setPlainText(t('Automatisk montering ångrad.'))

    def center_part(self):
        i = self.items.currentRow()
        if i < 0 or len(self.parts) < 2:
            return
        choices = [j for j in range(len(self.parts)) if j != i]
        names = [f'{j + 1}: {Path(self.parts[j][0]).name}' for j in choices]
        name, ok = QInputDialog.getItem(self, t('Referensdel'), t('Centrera mot'), names, 0, False)
        if not ok:
            return
        axis, ok = QInputDialog.getItem(self, t('Axel'), t('Behåll position längs'), ['X', 'Y', 'Z'], 2, False)
        if not ok:
            return
        ms = self.meshes()
        p, m, t = self.parts[i]
        self.parts[i] = (p, m, coaxial_candidate(ms[i], ms[choices[names.index(name)]], 'XYZ'.index(axis)) @ t)
        self.redraw()
        self.status.setPlainText(t('Centreringsförslag från ytterkonturer. Kontrollera passform med Analysera alla delar.'))

    def load_demo(self, subfolder, description):
        if self.parts and QMessageBox.question(self, t('Ersätt monteringen?'), t('Exemplet ersätter de aktuella delarna. Spara först om du vill behålla dem.')) != QMessageBox.StandardButton.Yes:
            return
        try:
            folder = Path(__file__).parent / 'examples' / subfolder
            self.parts = [(str(p), load(p), np.eye(4)) for p in sorted(folder.glob('*.stl'))]
            self.refresh_items([Path(p).name for p, _, _ in self.parts])
            self.redraw(True)
            self.status.setPlainText(description)
        except Exception as e:
            QMessageBox.warning(self, t('Exempel kunde inte laddas'), str(e))

    def multi_example(self):
        self.load_demo('multi', t('Fyra delar. Axeln är fast bas; välj Montera flera delar → Hitta monteringsordning → Spela monteringsordning.'))

    def train_example(self):
        self.load_demo('train', t('Rotationstest: välj första kugghjulet. Kandidatutväxlingar fylls i automatiskt; kontrollera dem innan Starta test.'))

    def multi_assemble(self):
        if not 2 <= len(self.parts) <= 8:
            QMessageBox.information(self, t('Montera flera delar'), t('Importera 2–8 delar. Markera den del som ska vara fast bas.'))
            return
        anchor = max(0, self.items.currentRow())
        names = [Path(p).name for p, _, _ in self.parts]
        d = PlanDialog(self, self.meshes(), names, anchor)
        if d.exec() != QDialog.DialogCode.Accepted or d.plan is None:
            return
        p = d.plan
        self.record_result(t('Monteringsordning'), 'plan' if p.complete else 'partial', t('{0}/{1} delar, {2} referenskontroller. ', len(p.installed), p.count, p.attempts) + (t('Komplett geometriskt förslag.') if p.complete else t('Ofullständig plan.')))
        if d.action == 'apply':
            self.apply_multi_plan(p)
        elif d.action == 'play':
            self._plan = p
            self._plan_iter = iter(animation_frames(p, self.meshes()))
            self._plan_step = -1
            self.set_sim_state('plan_running')
            self.plan_tick()

    def plan_tick(self):
        if self._state != 'plan_running':
            return
        try:
            k, i, n, ids, ms = next(self._plan_iter)
            reset = k != self._plan_step
            self._plan_step = k
            self.render_scene(ms, reset=reset, part_indices=ids)
            s = self._plan.steps[k]
            self.status.setPlainText(t('Förhandsvisning steg {0}/{1} – {2}\nTestad position {3}/{4}. Oplacerade delar visas inte.\nInga ändringar sparade.', k + 1, len(self._plan.steps), Path(self.parts[s.moving][0]).name, i + 1, n))
            self._timer.start(65)
        except StopIteration:
            self.set_sim_state('plan_done');self.result_badge.setText(t('Monteringsförslag'))
            self.status.setPlainText(t('FÖRHANDSVISNING KLAR – {0}/{1} delar. ', len(self._plan.installed), self._plan.count) + (t('Klicka Använd monteringsplan för att spara placeringarna.') if self._plan.complete else t('Ofullständig plan. Återställ för att prova på nytt.')))
        except Exception as e:
            self.set_sim_state('error')
            self.status.setPlainText(t('Förhandsvisning avbruten: ') + str(e))
            self.record_result(t('Monteringsanimation'), 'error', str(e))

    def apply_preview_plan(self):
        if self._state == 'plan_done' and self._plan and self._plan.complete:
            self.apply_multi_plan(self._plan)

    def apply_multi_plan(self, plan):
        if not plan.complete:
            return
        try:
            original = list(self.parts)
            ts = plan.transforms()
            new = [(p, m, ts[i] @ t) for i, (p, m, t) in enumerate(original)]
            ms = [m.copy().apply_transform(t) for p, m, t in new]
            _, hits = RotationRun(ms, {}).frame(0)
            if hits:
                raise ValueError(t('Slutkontroll hittade överlapp. Inga delar flyttades.'))
            self._batch_undo = (original, new)
            self._assembly_undo = None
            self.parts = new
            self._timer.stop()
            self._plan = None
            self._plan_iter = None
            self.set_sim_state('idle')
            self.redraw(True)
            result = t('MONTERINGSFÖRSLAG PLACERAT – {0}/{1} delar. Ingen volymöverlapp i slutläget.\nKontrollera avsedd placering, spel och funktion före utskrift.', len(new), len(new))
            self.status.setPlainText(result)
            self.record_result(t('Montering'), 'plan', result)
        except Exception as e:
            self.reset_motion()
            QMessageBox.warning(self, t('Montering avbruten'), str(e))
            self.record_result(t('Montering'), 'error', str(e))

    def motion_example(self):
        if self.parts and QMessageBox.question(self, t('Ersätt monteringen?'), t('Exemplet ersätter de aktuella delarna. Spara först om du vill behålla dem.')) != QMessageBox.StandardButton.Yes:
            return
        folder = Path(__file__).parent / 'examples' / 'motion'
        self.parts = [(str(folder / '01_motorarm.stl'), load(folder / '01_motorarm.stl'), np.eye(4)), (str(folder / '02_hinder.stl'), load(folder / '02_hinder.stl'), np.eye(4))]
        self.refresh_items(['01_motorarm.stl', '02_hinder.stl'])
        self.redraw(True)
        self.status.setPlainText(t('Exempel: välj motorarmen, Simulera rotation, välj Z som axel och behåll centrum 0,0,0. En arm ska träffa ett fast hinder.'))

    def set_sim_state(self, state):
        self._state = state
        for b in self.flags.values():b.setEnabled(state=='idle')
        if state in ('running','plan_running','paused','plan_paused'):
            self.result_badge.setText(t('Test pausat' if state in ('paused','plan_paused') else 'Test pågår'));self.result_badge.setStyleSheet('color: #18212B; background:#7DDDEB; font-weight:600; padding:3px; border-radius:4px;')
        elif state=='idle':self.ready_badge()
        for b in self._edit_buttons:
            b.setEnabled(state == 'idle')
        self.pause_button.setEnabled(state in ('running', 'paused', 'plan_running', 'plan_paused'))
        self.pause_button.setText(t('Fortsätt') if state in ('paused', 'plan_paused') else t('Pausa'))
        self.apply_plan_button.setVisible(state == 'plan_done' and bool(self._plan and self._plan.complete))
        self.apply_plan_button.setEnabled(state == 'plan_done' and bool(self._plan and self._plan.complete))
        self.reset_button.setEnabled(state != 'idle')

    def animate_motion(self):
        if not self.parts:
            return
        i = self.items.currentRow()
        if i < 0:
            QMessageBox.information(self, t('Rotation'), t('Markera den drivande delen i listan.'))
            return
        names = [Path(p).name for p, _, _ in self.parts]
        dialog = MotionDialog(self, names, self.meshes(), i)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        joints, self._angles, self._rpm = dialog.result_data
        try:
            self._run = RotationRun(self.meshes(), joints, names)
            self._frame = 0
            self.set_sim_state('running')
            self.sim_tick()
        except Exception as e:
            self.reset_motion()
            QMessageBox.warning(self, t('Rörelsetest kunde inte starta'), str(e))

    def timer_tick(self):
        if self._state == 'plan_running':
            self.plan_tick()
        elif self._state == 'running':
            self.sim_tick()

    def sim_tick(self):
        if self._state != 'running':
            return
        then = time.monotonic()
        try:
            angle = float(self._angles[self._frame])
            ms, hits = self._run.frame(angle)
            self.render_scene(ms, hits, motion_joints=self._run.joints, forward=1 if self._angles[-1] >= 0 else -1)
            n = len(ms) * (len(ms) - 1) // 2
            progress = t('Motorvinkel {0:.2f}° | Mätpunkt {1}/{2} | {3} delpar', angle, self._frame + 1, len(self._angles), n)
            if hits:
                self.set_sim_state('hit')
                self.status.setPlainText(t('STOPP – ') + (t('kollision redan vid start') if self._frame == 0 else t('kollision upptäckt')) + '\n' + progress + '\n' + self.hit_summary(hits) + t('\nRött visar volymöverlapp. Återställ för att ändra monteringen.'))
                self.record_result(t('Rotation'), 'fail', self.status.toPlainText())
                return
            if self._frame == len(self._angles) - 1:
                self.set_sim_state('done')
                self.status.setPlainText(t('TEST KLART – ingen volymöverlapp i kontrollerade mätpunkter.\n') + progress + t('\nInte garanti för passform eller funktion.'))
                self.record_result(t('Rotation'), 'pass', self.status.toPlainText())
                return
            self.status.setPlainText(t('Kör – ingen volymöverlapp hittills.\n') + progress + t('\nMålhastighet {0:g} rpm (kan gå långsammare).', self._rpm))
            delta = abs(float(self._angles[self._frame + 1] - angle))
            self._next_delay = max(1, round(1000 * (delta / (6 * self._rpm) - (time.monotonic() - then))))
            self._frame += 1
            self._timer.start(self._next_delay)
        except Exception as e:
            self._timer.stop()
            self.set_sim_state('error')
            self.status.setPlainText(t('TEST AVBRUTET – inget godkänt resultat.\n') + str(e))
            self.record_result(t('Rotation'), 'error', str(e))
            QMessageBox.warning(self, t('Rörelsetest avbrutet'), str(e))

    def toggle_pause(self):
        if self._state == 'plan_running':
            self._timer.stop()
            self.set_sim_state('plan_paused')
            self.status.setPlainText(t('Monteringsanimation pausad.'))
        elif self._state == 'plan_paused':
            self.set_sim_state('plan_running')
            self._timer.start(1)
        elif self._state == 'running':
            self._timer.stop()
            self.set_sim_state('paused')
            self.status.setPlainText(t('Pausad. Fortsätt eller återställ rörelsen.'))
        elif self._state == 'paused':
            self.set_sim_state('running')
            self._timer.start(1)

    def reset_motion(self):
        self._timer.stop()
        self._run = None
        self._plan = None
        self._plan_iter = None
        self.set_sim_state('idle')
        self.redraw()

    def closeEvent(self, event):
        self._timer.stop()
        self._run = None
        self._plan_iter = None
        self.view.close()
        super().closeEvent(event)

    def solid_check(self):
        self.all_check()

    def auto_insert(self):
        i = self.items.currentRow()
        if len(self.parts) != 2 or i < 0:
            QMessageBox.warning(self, t('Montering'), t('Importera två delar och markera den rörliga delen.'))
            return
        try:
            ms = self.meshes()
            a, b = (ms[i], ms[1 - i])
            lines = []
            for k, axis in enumerate(np.eye(3)):
                samples = solid_insertion(a, b, axis)
                blocked = [v > 1e-06 for _, v in samples]
                candidates = [d for j, (d, v) in enumerate(samples) if not blocked[j] and any(blocked[:j]) and any(blocked[j + 1:])]
                lines.append(t('{0}: {1}/{2} positioner överlappar; {3} fria positioner mellan hinder.', 'XYZ'[k], sum(blocked), len(samples), len(candidates)))
            QMessageBox.information(self, t('Monteringsanalys'), '\n'.join(lines) + t('\nSteg 0,25 mm. Endast raka förflyttningar; ingen garanti för monterbarhet.'))
        except Exception as e:
            QMessageBox.warning(self, t('Fel'), str(e))

    def save(self):
        p, _ = QFileDialog.getSaveFileName(self, t('Save'), '', 'JSON (*.json)')
        if p:
            Path(p).write_text(json.dumps([{'path': a, 'transform': t.tolist()} for a, m, t in self.parts], indent=2))

    def open(self):
        p, _ = QFileDialog.getOpenFileName(self, t('Open'), '', 'JSON (*.json)')
        if not p:
            return
        try:
            parts = [(a['path'], load(a['path']), np.array(a['transform'])) for a in json.loads(Path(p).read_text())]
            self.parts = parts
            self.refresh_items([Path(a).name for a, m, t in parts])
            self.redraw(True)
        except Exception as e:
            QMessageBox.warning(self, t('Open error'), str(e))
if __name__ == '__main__':
    app = QApplication(sys.argv)
    lang=os.environ.get('PRINTSIM_LANGUAGE') or QSettings('PrintSim','PrintSim3D').value('language','sv');set_language(lang if lang in ('sv','en') else 'sv');install_qt_language(app)
    w = Window()
    w.show()
    sys.exit(app.exec())
