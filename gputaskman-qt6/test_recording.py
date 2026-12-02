# SPDX-License-Identifier: MIT
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox
from gui import Window,demo_fleet_message
from recording_analysis import AnalysisDialog,compare_runs,fleet_runs,load_recording,peak_index
from gputaskman import compare,summary
app=QApplication.instance() or QApplication([])

class RecordingTests(unittest.TestCase):
    def frames_with_peaks(self):
        frames=[demo_fleet_message(1000+i,i,2) for i in range(4)]
        for i,frame in enumerate(frames):
            for gpu,sample in enumerate(frame['snapshots']):
                sample['vram_used']=([1,4,4,2] if gpu==0 else [5,2,8,1])[i]*(1<<30)
                sample['adapter']={'vendor_id':0x10de,'luid':gpu+1,'pci_address':[gpu+1,0,0],'pci_domain':0}
                sample['device']['temp_kind']='GPU' if i<2 else 'CPU'
                sample['device']['power_kind']='board' if i<2 else 'package'
        return frames

    def test_summary_and_peak_are_independent_for_each_gpu(self):
        runs=fleet_runs(self.frames_with_peaks())
        self.assertEqual(len(runs),2)
        self.assertEqual(peak_index(runs[0]),1)
        self.assertEqual(peak_index(runs[1]),2)
        data=summary.summarize_run(runs[0]['samples'])
        self.assertEqual(data['metrics']['vram_used']['peak_at'],1001)
        self.assertEqual(data['metrics']['temperature']['source'],'mixed')
        self.assertEqual(data['metrics']['power']['source'],'mixed')
        self.assertEqual(data['metrics']['vram_used']['avg'],2.75*(1<<30))

    def test_peak_keeps_zero_and_ignores_unknown(self):
        frames=self.frames_with_peaks()
        for frame,value in zip(frames,[None,0,None,0]):
            frame['snapshots'][0]['vram_used']=value
        run=fleet_runs(frames)[0]
        self.assertEqual(peak_index(run),1)
        self.assertEqual(summary.summarize_run(run['samples'])['metrics']['vram_used']['peak'],0)
        for sample in run['samples']:sample['vram_used']=None
        self.assertIsNone(peak_index(run))

    def test_peak_jump_selects_gpu_and_pauses_at_earliest_max(self):
        w=Window(demo=True);w.demo_timer.stop()
        try:
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'session.jsonl'
                path.write_text(json.dumps({'format':'gputaskman-recording','version':1})+'\n'+
                                ''.join(json.dumps(f)+'\n' for f in self.frames_with_peaks()))
                with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')):w.open_recording()
                w.replay_timer.stop();w.gpu.setCurrentIndex(1);w.jump_to_peak()
                self.assertTrue(w.paused)
                self.assertEqual(w.replay_index,3)
                self.assertEqual(w.gpu.currentData(),'uuid:GPU-DEMO-0001')
                self.assertEqual(w.last['vram_used'],8<<30)
                w.pause(False);w.replay_timer.stop()
                self.assertEqual(w.replay_index,4)
        finally:w.close()

    def test_compare_uses_measured_values_and_does_not_bridge_missing_samples(self):
        frames=self.frames_with_peaks()
        frames[1]['snapshots']=[frames[1]['snapshots'][1]]
        first=fleet_runs(frames)[0]
        second=fleet_runs(self.frames_with_peaks())[0]
        self.assertIsNone(first['samples'][1]['vram_used'])
        self.assertEqual(compare._threshold_time(first['samples'],3<<30),(1,1))
        text=compare_runs(first,second,3)
        self.assertIn('Estimated time above 3 GiB',text)
        self.assertIn('Usable VRAM coverage',text)
        self.assertIn('Group peaks count measured vram_bytes only',text)
        self.assertEqual(summary.summarize_run(first['samples'])['metrics']['vram_used']['readings'],3)

    def test_compare_rejects_different_gpu_uuids(self):
        runs=fleet_runs(self.frames_with_peaks())
        with self.assertRaisesRegex(ValueError,'different GPU UUIDs'):
            compare_runs(runs[0],runs[1])

    def test_analysis_supports_upstream_recordings_and_skipped_lines(self):
        samples=fleet_runs(self.frames_with_peaks())[0]['samples']
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'upstream.jsonl'
            path.write_text('broken\n'+''.join(json.dumps(sample)+'\n' for sample in samples))
            runs,frames=load_recording(path)
            self.assertIsNone(frames)
            self.assertEqual(len(runs),1)
            self.assertEqual(runs[0]['skipped'],1)
            dialog=AnalysisDialog(runs)
            self.assertIn('line(s)',dialog.output.toPlainText())
            dialog.show_compare()
            self.assertIn('Peak device VRAM',dialog.output.toPlainText())
            dialog.close()
            path.write_text(''.join(json.dumps(sample)+'\n' for sample in samples),encoding='utf-16')
            self.assertEqual(len(load_recording(path)[0][0]['samples']),4)

    def test_out_of_range_timestamp_is_reported(self):
        frame=self.frames_with_peaks()[0];frame['taken']=1e100
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'bad.jsonl'
            path.write_text(json.dumps({'format':'gputaskman-recording','version':1})+'\n'+json.dumps(frame))
            with self.assertRaisesRegex(ValueError,'outside the supported range'):load_recording(path)

    def test_roundtrip_and_transport(self):
        w=Window(demo=True);w.demo_timer.stop()
        try:
            with tempfile.TemporaryDirectory() as folder:
                path=str(Path(folder)/'session.jsonl')
                with patch.object(QFileDialog,'getSaveFileName',return_value=(path,'')):w.toggle_recording()
                start=time.time()
                for index in range(3):w.receive(demo_fleet_message(start+index,index,4))
                w.stop_recording()
                lines=Path(path).read_text().splitlines()
                self.assertEqual(len(lines),4)
                with patch.object(QFileDialog,'getOpenFileName',return_value=(path,'')):w.open_recording()
                w.replay_timer.stop()
                self.assertEqual(len(w.device_inventory),4)
                self.assertEqual(w.last_frame['taken'],start)
                w.pause(True);w.replay_step();self.assertEqual(w.replay_index,1)
                w.pause(False);w.replay_timer.stop();self.assertEqual(w.last_frame['taken'],start+1)
                w.replay_step();self.assertIn('finished',w.live.text())
                w.rewind_recording();w.replay_timer.stop();self.assertEqual(w.replay_index,1)
                w.return_live();w.demo_timer.stop();self.assertIsNone(w.replay_frames)
                self.assertTrue(w.record_button.isEnabled())
        finally:w.close()
    def test_reject_invalid_file_without_stopping_live(self):
        w=Window(demo=True);w.demo_timer.stop()
        try:
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'invalid.jsonl';path.write_text('{}\n')
                with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')),patch.object(QMessageBox,'warning') as warning:
                    w.open_recording();warning.assert_called_once()
                self.assertIsNone(w.replay_frames)
        finally:w.close()

    def test_duration_expires_while_paused_and_keeps_live_session(self):
        w=Window(demo=True);w.demo_timer.stop()
        try:
            with tempfile.TemporaryDirectory() as folder:
                path=str(Path(folder)/'timed.jsonl');w.record_duration.setValue(1)
                with patch.object(QFileDialog,'getSaveFileName',return_value=(path,'')),patch('gui.time.monotonic',return_value=100):w.toggle_recording()
                self.assertEqual(w.record_deadline,160)
                self.assertFalse(w.record_duration.isEnabled())
                w.receive(demo_fleet_message(time.time(),1,4));w.pause(True)
                with patch('gui.time.monotonic',return_value=159):w.check_recording_duration()
                self.assertIsNotNone(w.record_file)
                with patch('gui.time.monotonic',return_value=160):w.check_recording_duration()
                self.assertIsNone(w.record_file);self.assertTrue(w.record_duration.isEnabled())
                self.assertIn('duration reached',w.record_status.text())
                self.assertEqual(len(Path(path).read_text().splitlines()),2)
                self.assertEqual(len(w.device_inventory),4)
        finally:w.close()
    def test_unlimited_and_manual_stop_cancel_deadline(self):
        w=Window(demo=True);w.demo_timer.stop()
        try:
            with tempfile.TemporaryDirectory() as folder:
                with patch.object(QFileDialog,'getSaveFileName',return_value=(str(Path(folder)/'unlimited.jsonl'),'')):w.toggle_recording()
                self.assertIsNone(w.record_deadline);self.assertFalse(w.record_timer.isActive())
                w.toggle_recording();self.assertIsNone(w.record_file)
        finally:w.close()
