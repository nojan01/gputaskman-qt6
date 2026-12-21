import json,os,sys,time,unittest
from unittest.mock import patch
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer,Qt
from gui import Window,Plot,demo_message,memory,percent,number,unattributed_vram,parse_vllm_endpoints,STYLE
app=QApplication.instance() or QApplication([])
app.setStyle("Fusion");app.setStyleSheet(STYLE)

class GuiTests(unittest.TestCase):
    def setUp(self):
        self.window=Window(demo=True);self.window.demo_timer.stop();self.window.show();app.processEvents()
    def tearDown(self):
        self.window.close();app.processEvents()
    def test_unattributed_gpu_memory_requires_both_valid_counters(self):
        frame=demo_message(time.time(),0)
        frame['snapshot']['vram_used']=8<<30
        frame['snapshot']['attributed']=6<<30
        self.window.receive(frame)
        self.assertIn('2.00 GB',self.window.unattributed_note.text())
        frame['snapshot']['attributed']=None
        self.window.receive(frame)
        self.assertIn('unavailable',self.window.unattributed_note.text())
        self.assertEqual(unattributed_vram({'vram_used':0,'attributed':0}),0)
        self.assertIsNone(unattributed_vram({'vram_used':1,'attributed':2}))
    def test_vllm_endpoints_are_validated_and_shown_separately(self):
        self.assertEqual(parse_vllm_endpoints([' 1234=http://127.0.0.1:8000/ ']),['1234=http://127.0.0.1:8000'])
        for bad in (['1=http://10.0.0.1:8000'],['1=https://127.0.0.1:8000'],['1=http://127.0.0.1:0'],
                    ['1=http://127.0.0.1:8000','1=http://127.0.0.1:8001'],['1=http://127.0.0.1:8000','2=http://127.0.0.1:8000']):
            with self.assertRaises(ValueError):parse_vllm_endpoints(bad)
        frame=demo_message(time.time(),0)
        self.window.receive(frame)
        self.assertTrue(self.window.vllm_note.isHidden())
        frame['snapshot']['vllm_endpoints']=[
            {'host_pid':1234,'endpoint':'http://127.0.0.1:8000','unavailable_reason':None,
             'server':{'kind':'vllm','models':['m'],'requests_running':0,'requests_waiting':None,'kv_cache_usage':.25,'prompt_tok_s':None,'gen_tok_s':0}},
            {'host_pid':5678,'endpoint':'http://127.0.0.1:8001','unavailable_reason':'process is gone','server':None}]
        self.window.receive(frame)
        text=self.window.vllm_note.text()
        self.assertFalse(self.window.vllm_note.isHidden())
        for expected in ('PID 1234','running 0','waiting n/a','KV-cache pool 25%','generation 0.0 tok/s','prompt n/a','unavailable: process is gone','not GPU memory'):
            self.assertIn(expected,text)
    def test_diagnostics_preserves_scroll_during_live_updates(self):
        w=self.window;w.resize(1024,768);w.navigate(3)
        frame=demo_message(time.time(),0)
        frame['snapshot']['counter_status']='Diagnostic note. '*200
        w.receive(frame);app.processEvents()
        bar=w.diagnostics.verticalScrollBar();self.assertGreater(bar.maximum(),0)
        bar.setValue(bar.maximum()//2);position=bar.value()
        for index in range(3):
            frame['sample_ms']=index+10
            w.receive(frame);app.processEvents()
            self.assertEqual(bar.value(),position)
        self.assertIn('12',w.diagnostics.toPlainText())

    def test_selected_process_keeps_scroll_across_refreshes(self):
        w=self.window
        w.navigate(2)
        rows=[dict(pid=pid,name=f'process {pid}',llm={'notes':['long detail']*80}) for pid in (10,20)]
        w.populate_processes(rows)
        w.table.selectRow(0)
        app.processEvents()
        bar=w.details.verticalScrollBar()
        self.assertGreater(bar.maximum(),1)
        position=bar.maximum()//2
        bar.setValue(position)
        for value in (10,10,20):
            for row in rows:
                row['gpu_pct']=value
            w.populate_processes(rows)
            app.processEvents()
            self.assertEqual(bar.value(),position)
            self.assertIn(f'{value}%',w.details.toPlainText())
        w.table.selectRow(1)
        self.assertEqual(bar.value(),0)

    def test_unknown_and_zero_stay_distinct(self):
        self.assertEqual(memory(None),'n/a');self.assertEqual(memory(0),'0 B')
        self.assertIsNone(percent(100,None));self.assertEqual(percent(0,100),0)
        self.assertEqual(number(None,'%'),'n/a');self.assertEqual(number(0,'%'),'0%')
        message=demo_message(time.time(),0);message['snapshot']['device']['util_gpu']=None
        message['snapshot']['vram_total']=None;message['snapshot']['memory_note']='Client sum / PCI estimate'
        self.window.receive(message)
        self.assertEqual(self.window.cards['gpu'].value.text(),'n/a')
        self.assertEqual(self.window.memory_plot.values[-1][1],message['snapshot']['vram_used'])
        self.assertEqual(self.window.memory_plot.unit,'bytes')
        self.assertIn('visible-client sum',self.window.cards['vram'].note.text())
    def test_nvml_memory_fields_show_reported_values_without_guessing(self):
        frame=demo_message(time.time(),0)
        frame['gpus'][0]['vendor']='NVIDIA'
        frame['snapshot']['gpu_identity']=frame['gpus'][0]
        device=frame['snapshot']['device']
        device.update(mem_free=0,mem_reserved=1<<30)
        self.window.receive(frame)
        text=self.window.diagnostics.toPlainText()
        self.assertIn('NVML free GPU memory\n0 B',text)
        self.assertIn('NVML reserved GPU memory\n1.00 GB',text)
        device.pop('mem_free');device['mem_reserved']=None
        self.window.receive(frame)
        text=self.window.diagnostics.toPlainText()
        self.assertIn('NVML free GPU memory\nn/a',text)
        self.assertIn('NVML reserved GPU memory\nn/a',text)

    def test_memory_fallback_and_single_chart_preserve_absolute_usage(self):
        message=demo_message(time.time(),0);message['snapshot']['vram_total']=None
        self.window.receive(message);self.window.focus_metric(1)
        self.assertEqual(self.window.single_plot.unit,'bytes')
        self.assertIsNone(self.window.single_plot.maximum)
        self.assertEqual(self.window.single_plot.values[-1][1],message['snapshot']['vram_used'])
        self.assertIn('GB',self.window.single_plot.format_value(message['snapshot']['vram_used']))
        message['snapshot']['vram_used']=0;self.window.receive(message)
        self.assertEqual(self.window.single_plot.values[-1][1],0)
        message['snapshot']['vram_used']=None;self.window.receive(message)
        self.assertIsNone(self.window.single_plot.values[-1][1])
        self.assertEqual(self.window.single_plot.format_value(None),'n/a')
        message['snapshot']['vram_total']=16<<30;message['snapshot']['vram_used']=8<<30
        self.window.receive(message)
        self.assertEqual(self.window.single_plot.unit,'%')
        self.assertEqual(self.window.single_plot.values[-1][1],50)
    def test_vendor_clock_on_switch_and_focus(self):
        w=self.window
        for vendor,title,key in [('AMD','GFX clock','gfx_clock'),('Intel','GT clock','sm_clock'),('NVIDIA','SM clock','sm_clock')]:
            frame=demo_message(time.time(),0)
            frame['gpus'][0]['vendor']=vendor
            frame['snapshot']['gpu_identity']=frame['gpus'][0]
            frame['snapshot']['device'][key]=123
            w.receive(frame);w.focus_metric(4)
            self.assertEqual(w.metric_choice.currentText(),title)
            self.assertEqual(w.single_plot.title,title)
            self.assertIn('123 MHz',w.clock_label.text())

    def test_rate_only_server_and_historical_buffers(self):
        w=self.window
        frame=demo_message(time.time(),0)
        frame['snapshot']['processes'][0]['llm']={
            'server':{'kind':'vllm','gen_tok_s':0,'prompt_tok_s':None},
            'log_source':'/old/log','log_history':[{'device':'GPU <A>','kind':'KV','bytes':42,
            'timestamp':'yesterday','timestamp_issue':'unparseable'}]}
        w.receive(frame)
        for i in range(w.table.rowCount()):
            if w.table.item(i,0).text()=='17412':w.table.selectRow(i)
        text=w.details.toPlainText()
        for expected in ['Generation rate (derived): 0.0 tok/s','Prompt rate (derived): n/a',
                         'Historical model buffer records','/old/log','GPU <A>','42 B','unparseable']:
            self.assertIn(expected,text)

    def test_server_sleep_state_is_runtime_reported(self):
        w=self.window
        frame=demo_message(time.time(),0)
        server={'kind':'llama-server','sleeping':True}
        frame['snapshot']['processes'][0]['llm']={'server':server}
        for state,expected in [(True,'Sleeping (reported by the runtime).'),
                               (False,'Awake (reported by the runtime).'),
                               (None,None)]:
            server['sleeping']=state
            w.receive(frame)
            for i in range(w.table.rowCount()):
                if w.table.item(i,0).text()=='17412':w.table.selectRow(i)
            w.process_selected()
            text=w.details.toPlainText()
            if expected:self.assertIn(expected,text)
            else:self.assertNotIn('Server state',text)

    def test_empty_process_list_retains_failure_reason(self):
        frame=demo_message(time.time(),0)
        snapshot=frame['snapshot'];snapshot['processes']=[]
        snapshot['counter_status']='NVML process query failed'
        self.window.receive(frame)
        self.assertIn(snapshot['counter_status'],self.window.details.toPlainText())
        snapshot['counter_status']=None
        self.window.receive(frame)
        self.assertIn('No active GPU processes reported',self.window.details.toPlainText())

    def test_navigation_and_metric_focus(self):
        self.window.focus_metric(2);self.assertEqual(self.window.pages.currentIndex(),1)
        self.assertEqual(self.window.single_plot.title,'Temperature')
        self.assertEqual(len(self.window.single_plot.values),120)
        self.window.metric_choice.setCurrentIndex(0);self.assertEqual(self.window.performance_stack.currentIndex(),0)
    def test_process_sort_filter_and_details(self):
        self.window.navigate(2);self.window.table.sortItems(3,Qt.SortOrder.DescendingOrder)
        self.window.table.selectRow(0);self.window.process_selected()
        self.assertIn('llama-server',self.window.details.toPlainText())
        self.window.search.setText('llama')
        self.assertEqual(sum(not self.window.table.isRowHidden(i) for i in range(3)),1)
        # A reused PID with a different start time cannot inherit the selected details.
        message=demo_message(time.time(),1);message['snapshot']['processes'][0]['started_at']=2
        self.window.receive(message);self.window.process_selected()
        self.assertEqual(self.window.table.currentRow(), -1)
        self.assertNotIn("llama-server", self.window.details.toPlainText())
    def test_pause_and_time_window(self):
        count=len(self.window.main_plot.values);self.window.pause_button.click();self.window.demo_tick()
        self.assertTrue(self.window.paused);self.assertEqual(len(self.window.main_plot.values),count)
        self.window.pause_button.click();self.assertFalse(self.window.paused)
        self.assertTrue(all(len(p.values)<=300 for p in self.window.plots))
    def test_model_launch_arguments_are_labelled_and_escaped(self):
        frame = demo_message(time.time(),0)
        for row in frame['snapshot']['processes']:
            row.update(torch_model='org/<model>',mlx_model='local/mlx')
        self.window.receive(frame)
        self.window.table.selectRow(0)
        details = self.window.details.toPlainText()
        self.assertIn('PyTorch launch argument',details)
        self.assertIn('org/<model>',details)
        self.assertIn('MLX launch argument',details)
        self.assertIn('do not prove GPU residency',details)
        self.assertFalse(self.window.sensor_button.isEnabled())

    def test_size_rounding_promotes_unit(self):
        self.assertEqual(memory((1<<30)-1), '1.00 GB')

    def test_live_worker(self):
        # QProcess drives an actual bundled collector, not demo data.
        self.window.close()
        worker=str(Path(__file__).parent/'dist/gputaskman-collector/gputaskman-collector')
        live=Window(worker=worker,standard_access=True);live.show()
        deadline=time.monotonic()+8
        while time.monotonic()<deadline and not live.last_received:
            app.processEvents();time.sleep(.02)
        self.assertTrue(live.last_frame.get('protocol')==2)
        self.assertEqual(live.last_frame.get('collector_version'), '0.8.0')
        self.assertTrue(live.last is not None or 'system' in live.last_frame)
        self.assertNotIn('DEMO',live.subtitle.text())
        self.assertTrue(live.last_received)
        if live.last and live.device_inventory[live.gpu.currentData()].get('present'):
            from PySide6.QtWidgets import QDialog,QTextBrowser
            live.open_sensors()
            deadline=time.monotonic()+15
            while live.sensor_proc and time.monotonic()<deadline:
                app.processEvents()
                time.sleep(.02)
            dialogs=[d for d in live.findChildren(QDialog) if d.windowTitle().startswith('Temperature sensors ·')]
            self.assertTrue(dialogs)
            report=json.loads(dialogs[0].findChild(QTextBrowser).toPlainText())
            self.assertEqual(report['gputaskman'],'0.8.0')
            self.assertIn('sources',report)
            self.assertNotIn('processes',report)
            dialogs[0].close()
        live.close();app.processEvents()
        self.assertIsNone(live.proc)
    def test_cancelled_authentication_falls_back_without_elevating_window(self):
        self.window.demo=False;self.window.elevated=True
        with patch('gui.QTimer.singleShot') as schedule:
            self.window.worker_finished(126,None)
            self.assertFalse(self.window.elevated)
            self.assertIn('not granted',self.window.notice.text())
            self.assertEqual(schedule.call_args[0][0],0)
        self.window.demo=True
    def test_resume_creates_a_history_gap(self):
        self.window.pause_button.click();self.window.pause_button.click()
        self.window.receive(demo_message(time.time(),42))
        self.assertIsNone(self.window.main_plot.values[-2][1])
        self.assertIsNotNone(self.window.main_plot.values[-1][1])
    def test_ilo_screen_uses_compact_layout_and_fits_all_pages(self):
        from types import SimpleNamespace
        from PySide6.QtCore import QRect
        for width,height in [(800,560),(1024,720)]:
            screen=SimpleNamespace(availableGeometry=lambda:QRect(0,0,width,height))
            with patch.object(Window,'screen',return_value=screen):
                window=Window(demo=True)
            try:
                window.demo_timer.stop()
                self.assertTrue(window.compact)
                self.assertTrue(window.isMaximized())
                window.setWindowState(Qt.WindowNoState);window.resize(width,height);window.show()
                for index in range(5):
                    window.navigate(index);app.processEvents()
                    self.assertLessEqual(window.minimumSizeHint().width(),width)
                    self.assertLessEqual(window.minimumSizeHint().height(),height)
                    self.assertLessEqual(window.width(),width)
                    self.assertLessEqual(window.height(),height)
            finally:window.close()

    def test_small_window_and_render(self):
        self.window.resize(980,700);app.processEvents()
        self.assertTrue(self.window.grab().save('/tmp/gputaskman-qt-small.png'))
        for index in [1,2,3]:
            self.window.navigate(index);app.processEvents()
            self.assertTrue(self.window.grab().save(f'/tmp/gputaskman-qt-page-{index}.png'))



class MultiGpuGuiTests(unittest.TestCase):
    def setUp(self):
        from gui import demo_fleet_message
        self.frame=demo_fleet_message(time.time(),20,4)
        self.window=Window(demo=True);self.window.demo_timer.stop();self.window.receive(self.frame);self.window.navigate(4)
    def tearDown(self):self.window.close();app.processEvents()
    def test_switching_preserves_history_without_restarting_or_authenticating(self):
        old=self.window.gpu.currentData();count=len(self.window.main_plot.values)
        other=self.frame['gpus'][1]['id']
        with patch.object(self.window,'restart') as restart:
            self.window.gpu.setCurrentIndex(self.window.gpu.findData(other))
            self.assertEqual(self.window.last['gpu_id'],other)
            self.assertEqual(self.window.main_plot.values[-1][1],self.frame['snapshots'][1]['device']['util_gpu'])
            self.window.gpu.setCurrentIndex(self.window.gpu.findData(old))
            self.assertEqual(len(self.window.main_plot.values),count)
            restart.assert_not_called()
    def test_four_eight_sixteen_identical_names_are_distinct(self):
        from gui import demo_fleet_message
        for count in [4,8,16]:
            self.window.receive(demo_fleet_message(time.time(),30,count))
            active=[r for r in self.window.device_inventory.values() if r.get('present',True)]
            self.assertEqual(len(active),count)
            self.assertEqual(len({r['id'] for r in active}),count)
            labels=[self.window.gpu.itemText(i) for i in range(self.window.gpu.count())]
            self.assertEqual(len(set(labels)),len(labels))
            self.assertEqual(self.window.pages.currentIndex(),4)
    def test_reordering_indices_keeps_selection_and_history(self):
        key=self.frame['gpus'][2]['id'];self.window.open_gpu(key)
        count=len(self.window.main_plot.values)
        frame=json.loads(json.dumps(self.frame));frame['gpus'].reverse()
        for i,r in enumerate(frame['gpus']):r['index']=i
        self.window.receive(frame)
        self.assertEqual(self.window.gpu.currentData(),key)
        self.assertEqual(self.window.last['gpu_id'],key)
        self.assertEqual(len(self.window.main_plot.values),count+1)
    def test_one_device_offline_does_not_mix_other_readings(self):
        key=self.frame['gpus'][1]['id'];self.window.open_gpu(key)
        frame=json.loads(json.dumps(self.frame));frame['gpus'][1]['present']=False
        frame['snapshots']=[r for r in frame['snapshots'] if r['gpu_id']!=key]
        frame['errors']=[{'gpu_id':key,'error':'GPU lost'}]
        self.window.receive(frame)
        self.assertEqual(self.window.gpu.currentData(),key)
        self.assertEqual(self.window.cards['gpu'].value.text(),'n/a')
        self.assertIsNone(self.window.main_plot.values[-1][1])
        self.window.open_gpu(frame['snapshots'][0]['gpu_id'])
        self.assertNotEqual(self.window.cards['gpu'].value.text(),'n/a')
    def test_serial_and_uuid_are_visible_in_diagnostics(self):
        self.window.navigate(3)
        text=self.window.diagnostics.toPlainText()
        self.assertIn('GPU UUID',text);self.assertIn('PCI bus address',text)
        self.assertIn(self.frame['gpus'][0]['uuid'],text)

class RefreshGuiTests(unittest.TestCase):
    def test_rate_changes_send_control_without_restart_and_preserve_pause(self):
        window=Window(demo=True);window.demo_timer.stop()
        fake=unittest.mock.Mock()
        from gui import QProcess
        fake.state.return_value=QProcess.ProcessState.Running
        window.proc=fake
        history=list(window.main_plot.values)
        with patch.object(window,'restart') as restart:
            window.rate.setCurrentIndex(3)
            self.assertIn(unittest.mock.call(b'interval 5\n'),fake.write.call_args_list)
            window.paused=True;window.rate.setCurrentIndex(0)
            self.assertEqual(fake.write.call_args_list[-2:], [unittest.mock.call(b'interval 0.5\n'),unittest.mock.call(b'pause\n')])
            self.assertEqual(list(window.main_plot.values),history)
            restart.assert_not_called()
        window.proc=None;window.close();app.processEvents()


class RuntimeGaugeTests(unittest.TestCase):
    def test_server_metrics_preserve_zero_and_unknown(self):
        w=Window(demo=True);w.demo_timer.stop()
        try:
            frame=demo_message(time.time(),1)
            frame['snapshot']['processes'][0]['llm']={'server':{'requests_running':0,'requests_waiting':None,'kv_cache_usage':0.25}}
            w.receive(frame);w.navigate(2)
            for i in range(w.table.rowCount()):
                if w.table.item(i,1).text()=='llama-server':w.table.selectRow(i);break
            w.process_selected();text=w.details.toPlainText()
            self.assertIn('Running requests: 0',text);self.assertIn('Waiting requests: n/a',text)
            self.assertIn('KV-cache pool usage: 25%',text);self.assertIn('not per GPU',text)
        finally:w.close()

class Collector08Tests(unittest.TestCase):
    def setUp(self):
        self.window = Window(demo=True)
        self.window.demo_timer.stop()
        self.addCleanup(self.window.close)
        self.frame = demo_message(time.time(), 0)
        self.data = self.frame['snapshot']
        self.row = self.data['processes'][0]
        self.data['processes'] = [self.row]

    def render(self):
        self.window.receive(self.frame)
        self.window.table.selectRow(0)
        self.window.process_selected()
        return self.window.details.toPlainText()

    def test_numa_snapshot_time_and_zero(self):
        self.data.update(taken=100, c2c_enabled=True,
                         c2c=dict(cpu_total_bytes={'0': 2<<30}, hbm_node=1, hbm_status='online'))
        self.row.update(host=False, numa=dict(cpu_bytes=None, hbm_bytes=0, sampled_at=98))
        text = self.render()
        self.assertIn('N0 2.00 GB', self.window.diagnostics.toPlainText())
        self.assertIn('CPU RAM n/a', text)
        self.assertIn('Mapped HBM 0 B', text)
        self.assertIn('Cached 2.0s ago', text)
        self.row['host'] = True
        self.assertNotIn('NUMA resident', self.render())

    def test_offload_configuration(self):
        override = dict(pattern='<weights>', buffer_type='CPU', tier='host')
        self.row['llm'] = dict(offload=dict(runtime='llama.cpp', kv_offload=False,
                                            tensor_overrides=[override]))
        text = self.render()
        self.assertIn('<weights> · CPU · host', text)
        self.assertIn('kv offload: False', text)
        self.row['llm'] = dict(offload=dict(runtime='vllm', cpu_offload_gb=0))
        self.assertIn('cpu offload gb: 0', self.render())
        self.row.update(llm=None, vllm_note='Pipeline <worker>')
        self.assertIn('Pipeline <worker>', self.render())


if __name__=='__main__':unittest.main()
