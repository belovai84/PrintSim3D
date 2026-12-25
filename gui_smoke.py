"""Optional Qt smoke test. Run offscreen on Linux (not a Mac UI certification)."""
from PySide6.QtWidgets import QApplication,QMessageBox
from PySide6.QtCore import QSettings
from app import Window
from i18n import set_language,t
from motion_dialog import MotionDialog
from assembly_dialog import AssemblyDialog
from plan_dialog import PlanDialog
from pose_dialog import PoseDialog
from multi_repair_dialog import MultiRepairDialog
from multi_repair import hits_of
import numpy as np
from PySide6.QtCore import Qt
from analysis_dialogs import PhysicsDialog,StrengthDialog
from pathlib import Path
from unittest.mock import patch
app=QApplication([])
settings=QSettings('PrintSim','PrintSim3D');prior=settings.value('language')
set_language('sv');w=Window();w.show();app.processEvents()
try:
    assert w.categories['Exempel'][1].isVisible()
    assert len(w.categories['Exempel'][1].layout().parentWidget().findChildren(__import__('PySide6.QtWidgets',fromlist=['QPushButton']).QPushButton))==10
    for key in w.categories:
        w.show_category(key)
        assert sum(body.isVisible() for h,body in w.categories.values())==1
    w.show_category('Exempel');app.processEvents()
    assert w.categories['Exempel'][1].geometry().bottom()<w.status.geometry().top()
    w.contact_example()
    d=PhysicsDialog(w,w.meshes(),[Path(p).name for p,_,_ in w.parts],0,lambda ms:None,scene_preview=lambda ms,hits,vectors,peak:w.render_scene(ms,hits,force_vectors=vectors,force_peak=peak))
    assert not d.blocked and d.follower.currentData()==1
    d.calculate();assert d.result_data is not None,d.out.toPlainText();assert d.timer.isActive();d.stop_play();assert d.verdict_state=="warning";k=next(i for i,v in enumerate(d.result_data["contact_frames"]) if v);d.slider.setValue(k);assert "force_0" in w.view.renderer.actors;d.slider.setValue(20);assert d.player.index==20;d.restart();assert d.slider.value()==0;d.toggle_play();assert d.timer.isActive();d.close();assert not d.timer.isActive()
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):w.crown_contact_example()
    d=PhysicsDialog(w,w.meshes(),[Path(p).name for p,_,_ in w.parts],0,lambda ms:None);assert d.advanced.isChecked() and not d.blocked;d.calculate();assert d.result_data is not None,d.out.toPlainText();d.close()
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):w.physics_example()
    ms=w.meshes()
    d=PhysicsDialog(w,ms,[Path(p).name for p,_,_ in w.parts],0,lambda ms:w.render_scene(ms))
    d.calculate();assert d.result_data is not None,d.out.toPlainText();d.slider.setValue(20);d.close()
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):w.ratchet()
    d=PhysicsDialog(w,w.meshes(),[Path(p).name for p,_,_ in w.parts],0,lambda ms:None,scene_preview=lambda ms,hits,vectors,peak:w.render_scene(ms,hits,force_vectors=vectors,force_peak=peak))
    assert d.blocked and d.verdict_state=='fail' and len(d.start_hits)==2
    assert any('collision' in a for a in w.view.renderer.actors);d.close()
    d=PoseDialog(w,w.meshes(),[Path(p).name for p,_,_ in w.parts],2,w.render_scene);d.scan();assert d.proposals and not d.apply_button.isEnabled();d.show_preview();assert d.apply_button.isEnabled()
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.No):d.apply()
    assert d.chosen is None
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):d.apply()
    assert d.chosen is not None and d.chosen.pairs==1;d.close()
    # Lock base and shaft; check before/after, reject, confirm, actual apply and undo.
    original=[p[2].copy() for p in w.parts]
    def exec_multi(d):
        d.fixed.item(0).setCheckState(Qt.CheckState.Checked)
        d.fixed.item(1).setCheckState(Qt.CheckState.Checked)
        d.scan();assert len(d.plan.before)==2 and len(d.plan.after)==1
        assert not d.apply_button.isEnabled()
        d.show_after();assert d.apply_button.isEnabled()
        d.show_before();assert not d.apply_button.isEnabled();d.show_after()
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.No):d.apply()
        assert d.chosen is None
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):d.apply()
        assert d.chosen is not None
    with patch.object(MultiRepairDialog,'exec',exec_multi):w.multi_repair()
    assert len(hits_of(w.meshes()))==1
    assert np.array_equal(w.parts[0][2],original[0]) and np.array_equal(w.parts[1][2],original[1])
    w.undo_assembly();assert len(hits_of(w.meshes()))==2
    assert all(np.array_equal(p[2],m) for p,m in zip(w.parts,original))
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):w.physics_example()
    w.change_language('en')
    assert any(b.text()=='Improve multiple parts' for b in w._edit_buttons)
    assert settings.value('language')=='en'
    assert w.categories['Exempel'][0].text()=='Examples'
    assert any(a.text()=='More assembly tools…' for a in w._edit_buttons)
    assert any(b.text()=='Simulate rotation' for b in w._edit_buttons)
    assert len(w.parts)==2
    d=StrengthDialog(w);d.calculate();assert d.result_data is not None;assert 'Tip deflection' in d.out.toPlainText();d.close()
    d=PhysicsDialog(w,ms,[Path(p).name for p,_,_ in w.parts],0,lambda ms:None);assert 'Physics simulation' in d.windowTitle();d.close()
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):w.train_example()
    d=MotionDialog(w,[Path(p).name for p,_,_ in w.parts],w.meshes(),0)
    assert abs(d.rows[1][0].value()+2/3)<1e-6 and d.rows[2][0].value()==1
    d.validate();assert d.result_data
    w.record_result(t('Rotation'),'fail','old');w.set_sim_state('running');assert w.result_badge.text()=='Test running'
    w.set_sim_state('idle')
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):w.multi_example()
    d=PlanDialog(w,w.meshes(),[Path(p).name for p,_,_ in w.parts],0);assert d.windowTitle()=='Assembly order – multiple parts';d.scan();assert d.plan.complete;d.close()
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):w.assembly_example()
    d=AssemblyDialog(w,w.meshes(),[Path(p).name for p,_,_ in w.parts],0,lambda x:None);d.scan();assert d.results and d.results[0].insertable;assert 'Found' in d.summary.text();d.close()
    w.change_language('sv');assert any(b.text()=='Simulera rotation' for b in w._edit_buttons)
    assert w.result_badge.text()=='EJ TESTAT';assert settings.value('language')=='sv'
    print('GUI smoke test passed: physics, FEM, live language, automatic gear proposal, assembly, multi-part comparison, confirmation, apply and undo.')
finally:
    w.close()
    if prior is None:settings.remove('language')
    else:settings.setValue('language',prior)
