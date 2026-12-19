"""Offline analysis of Qt fleet recordings using the upstream 0.7.0 algorithms."""
import json
import math
import tempfile
import datetime
from pathlib import Path

from gputaskman import compare, summary
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDoubleSpinBox,
    QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QTextBrowser, QTextEdit, QVBoxLayout)

MAX_RECORDING_BYTES = 256 * 1024 * 1024


def validate_timestamp(stamp):
    if isinstance(stamp, bool) or not isinstance(stamp, (int, float)) or (isinstance(stamp, float) and not math.isfinite(stamp)):
        raise ValueError('Invalid recording timestamps.')
    try:
        datetime.datetime.fromtimestamp(stamp)
    except (OverflowError, OSError, ValueError) as error:
        raise ValueError('Recording timestamp is outside the supported range.') from error


def load_recording(path):
    if Path(path).stat().st_size > MAX_RECORDING_BYTES:
        raise ValueError('Recording exceeds the 256 MB analysis limit.')
    with open(path, 'rb') as stream:
        utf16 = stream.read(2) in (b'\xff\xfe', b'\xfe\xff')
    if utf16:
        samples, skipped = summary.load(path)
        if not samples:raise ValueError('Recording contains no valid upstream snapshots.')
        for sample in samples:validate_timestamp(sample['taken'])
        return [{'samples': run, 'indexes': [], 'identity': {}, 'skipped': skipped}
                for run in summary.split_runs(samples)], None
    with open(path, encoding='utf-8-sig') as stream:
        first = stream.readline()
        if not first.strip():
            raise ValueError('Recording contains no samples.')
        try:
            header = json.loads(first)
        except ValueError:
            header = None
        if isinstance(header, dict) and header.get('format') == 'gputaskman-recording':
            lines = [(n, json.loads(line)) for n, line in enumerate(stream, 2) if line.strip()]
        else:
            lines = None
    if lines is None:
        samples, skipped = summary.load(path)
        if not samples:
            raise ValueError('Recording contains no valid upstream snapshots.')
        for sample in samples:validate_timestamp(sample['taken'])
        return [{'samples': run, 'indexes': [], 'identity': {}, 'skipped': skipped}
                for run in summary.split_runs(samples)], None
    if header.get('version') != 1:
        raise ValueError('Unsupported recording format.')
    frames = []
    previous = None
    gap = False
    recovered = 0
    for line, frame in lines:
        if isinstance(frame, dict) and set(frame) == {'error'} and isinstance(frame['error'], str):
            gap = True
            recovered += 1
            continue
        try:
            validate_frame(frame)
            stamp = frame['taken']
            if previous is not None and stamp < previous:
                raise ValueError('Invalid recording timestamps.')
        except (ValueError, TypeError, OverflowError) as error:
            raise ValueError(f'Line {line}: {error}') from error
        if gap:
            frame['gap_before'] = True
            gap = False
        frames.append(frame)
        previous = stamp
    if not frames:
        raise ValueError('Recording contains no samples.')
    runs = fleet_runs(frames)
    if recovered:
        frames[0]['recovered_error'] = recovered
        for run in runs:
            run['skipped'] = recovered
    return runs, frames


def validate_frame(frame):
    if not isinstance(frame, dict):
        raise ValueError('Invalid GPU frame.')
    validate_timestamp(frame.get('taken'))
    for field in ('gpus', 'snapshots', 'errors'):
        if not isinstance(frame.get(field, [] if field == 'errors' else None), list):
            raise ValueError(f'Invalid {field}.')
    for gpu in frame['gpus']:
        if not isinstance(gpu, dict) or not isinstance(gpu.get('name'), str):
            raise ValueError('Invalid gpus.name.')
        if not isinstance(gpu.get('id'), str) or not gpu['id']:
            raise ValueError('Invalid gpus.id.')
        for field in ('pci_bus_id', 'uuid', 'identity_source'):
            if field in gpu and gpu[field] is not None and not isinstance(gpu[field], str):
                raise ValueError(f'Invalid gpus.{field}.')
    for item in frame.get('errors', []):
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) for k in ('gpu_id','error')):
            raise ValueError('Invalid errors entry.')
    for entry in [frame, *frame['snapshots']]:
        if not isinstance(entry, dict):
            raise ValueError('Invalid snapshot.')
        system = entry.get('system', {})
        if not isinstance(system, dict):
            raise ValueError('Invalid system.')
        for part, fields in [('ram', ('used', 'total')), ('cpu', ('pct',))]:
            section = system.get(part, {})
            if not isinstance(section, dict):
                raise ValueError(f'Invalid system.{part}.')
            for field in fields:
                if section.get(field) is not None and summary._number(section[field]) is None:
                    raise ValueError(f'Invalid system.{part}.{field}.')
    for sample in frame['snapshots']:
        if not isinstance(sample, dict) or not isinstance(sample.get('processes'), list):
            raise ValueError('Invalid snapshot.processes.')
        validate_timestamp(sample.get('taken', frame['taken']))
        for row in sample['processes']:
            if not isinstance(row, dict):
                raise ValueError('Invalid process row.')
            for field in ('pid','vram_bytes','vram_inferred_bytes','gpu_pct','shared_bytes','ram_bytes','cpu_pct'):
                if row.get(field) is not None and summary._number(row[field]) is None:
                    raise ValueError(f'Invalid process.{field}.')
            for field in ('name','kind'):
                if not isinstance(row.get(field,''), str):
                    raise ValueError(f'Invalid process.{field}.')
            runtimes = row.get('runtimes', [])
            if not isinstance(runtimes,list) or not all(isinstance(r,str) for r in runtimes):
                raise ValueError('Invalid process.runtimes.')
        device = sample.get('device') or {}
        if not isinstance(device, dict):
            raise ValueError('Invalid device.')
        for obj, fields in [(sample, ('vram_used','vram_total','attributed')),
                            (device, ('util_gpu','util_mem','temp','power_w','enc','dec','gfx_clock','sm_clock'))]:
            for field in fields:
                if obj.get(field) is not None and summary._number(obj[field]) is None:
                    raise ValueError(f'Invalid {field}.')


def fleet_runs(frames):
    """Split each physical GPU independently and keep gaps as unknown readings."""
    devices = {}
    for index, frame in enumerate(frames):
        if frame.get('gap_before'):
            for device in devices.values():
                if device['entries'] and not device['pending']:
                    last = device['entries'][-1][0]
                    missing = {k: last.get(k) for k in ('taken','gpu','backend','adapter')}
                    missing.update(processes=[], vram_used=None)
                    device['pending'].append((missing, index))
        inventories = {item.get('id'): item for item in frame['gpus'] if isinstance(item, dict) and item.get('id')}
        seen = set()
        for sample in frame['snapshots']:
            if not isinstance(sample, dict) or not isinstance(sample.get('processes'), list):
                raise ValueError('Invalid GPU snapshot.')
            key = sample.get('gpu_id')
            if not key and len(inventories) == 1:
                key = next(iter(inventories))
            if not key or key in seen:
                raise ValueError('Missing or duplicate GPU identity in a recording frame.')
            seen.add(key)
            identity = sample.get('gpu_identity') or inventories.get(key) or {}
            if not isinstance(identity, dict):
                raise ValueError('Invalid GPU identity.')
            if identity.get('id') not in (None, key):
                raise ValueError('Conflicting GPU identity in a recording frame.')
            identity = {**identity, 'id': key}
            stamp = sample.get('taken', frame['taken'])
            validate_timestamp(stamp)
            item = {**sample, 'taken': stamp}
            device = devices.setdefault(key, {'entries': [], 'pending': [], 'identity': identity})
            device['entries'].extend(device['pending']);device['pending'].clear()
            device['entries'].append((item, index))
        for key, device in devices.items():
            if key not in seen and device['entries']:
                last = device['entries'][-1][0]
                missing = {'taken': frame['taken'], 'gpu': last.get('gpu'), 'backend': last.get('backend'),
                           'adapter': last.get('adapter'), 'processes': [], 'vram_used': None}
                device['pending'].append((missing, index))
    result = []
    for device in devices.values():
        entries = device['entries']
        indexes = {id(sample): index for sample, index in entries}
        for samples in summary.split_runs([sample for sample, _ in entries]):
            result.append({'samples': samples, 'indexes': [indexes[id(s)] for s in samples],
                           'identity': device['identity'], 'skipped': 0})
    return result


def run_label(run):
    samples = run['samples']
    identity = run['identity']
    location = identity.get('uuid') or identity.get('pci_bus_id') or 'identity unavailable'
    return f"{samples[0].get('gpu') or 'GPU'} · {location} · {summary._when(samples[0]['taken'])} · {len(samples)} samples"


def peak_index(run):
    best = None
    target = None
    for sample, index in zip(run['samples'], run['indexes']):
        value = summary._number(sample.get('vram_used'))
        if value is not None and (best is None or value > best):
            best, target = value, index
    return target


def compare_runs(baseline, candidate, threshold=None):
    before = baseline['identity'].get('uuid')
    after = candidate['identity'].get('uuid')
    if before and after and before != after:
        raise ValueError('The selected recordings have different GPU UUIDs.')
    with tempfile.TemporaryDirectory(prefix='gputaskman-compare-') as folder:
        paths = []
        for name, run in [('baseline', baseline), ('candidate', candidate)]:
            path = Path(folder) / (name + '.jsonl')
            with path.open('w', encoding='utf-8') as stream:
                for sample in run['samples']:
                    stream.write(json.dumps(sample, ensure_ascii=False, allow_nan=False) + '\n')
            paths.append(str(path))
        result = compare.compare_paths(*paths, threshold_gib=threshold)
    if baseline.get('skipped') or candidate.get('skipped'):
        result['warnings'].append('Some lines in the selected recordings were skipped.')
    return compare.to_text(result)


class AnalysisDialog(QDialog):
    def __init__(self, runs, parent=None, selected_gpu=None):
        super().__init__(parent)
        self.runs = runs
        self.candidate_runs = runs
        self.setWindowTitle('Recording analysis')
        area = (parent.screen() if parent else QApplication.primaryScreen()).availableGeometry()
        self.resize(min(820, area.width()-20), min(650, area.height()-40))
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Choose a GPU and run. Analysis uses recorded data only.'))
        row = QHBoxLayout()
        row.addWidget(QLabel('Recording'))
        self.baseline = QComboBox()
        self.baseline.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.baseline.setMinimumContentsLength(12)
        self._populate(self.baseline, runs)
        if selected_gpu:
            for index, run in enumerate(runs):
                if run['identity'].get('id') == selected_gpu:
                    self.baseline.setCurrentIndex(index);break
        row.addWidget(self.baseline, 1)
        self.summary_button = QPushButton('Show summary')
        self.summary_button.clicked.connect(self.show_summary)
        row.addWidget(self.summary_button)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.open_button = QPushButton('Open another recording')
        self.open_button.clicked.connect(self.open_candidate)
        row.addWidget(self.open_button)
        self.candidate = QComboBox()
        self.candidate.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.candidate.setMinimumContentsLength(12)
        self._populate(self.candidate, runs)
        row.addWidget(self.candidate, 1)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.use_threshold = QCheckBox('Estimate time above')
        self.use_threshold.setStyleSheet('QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #95a6ad; } QCheckBox::indicator:checked { background: #39d353; }')
        row.addWidget(self.use_threshold)
        self.threshold = QDoubleSpinBox()
        self.threshold.setRange(0, 1000000);self.threshold.setDecimals(2);self.threshold.setSuffix(' GiB')
        self.threshold.setEnabled(False);self.use_threshold.toggled.connect(self.threshold.setEnabled)
        row.addWidget(self.threshold)
        self.compare_button = QPushButton('Compare runs')
        self.compare_button.setEnabled(bool(runs));self.compare_button.clicked.connect(self.show_compare)
        row.addWidget(self.compare_button);row.addStretch()
        layout.addLayout(row)
        self.output = QTextBrowser()
        self.output.setStyleSheet('font-family: "DejaVu Sans Mono", monospace;')
        self.output.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        font = QFont('monospace');font.setStyleHint(QFont.StyleHint.Monospace)
        self.output.document().setDefaultFont(font)
        self.output.setOpenExternalLinks(False)
        layout.addWidget(self.output, 1)
        close = QPushButton('Close');close.clicked.connect(self.accept);layout.addWidget(close)
        if runs:self.show_summary()

    @staticmethod
    def _populate(combo, runs):
        combo.clear()
        for run in runs:combo.addItem(run_label(run))

    def open_candidate(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Open comparison recording', '', 'GPU recording (*.jsonl);;All files (*)')
        if not path:return
        try:
            runs, _ = load_recording(path)
            if not runs:raise ValueError('Recording contains no GPU samples.')
        except (OSError, ValueError, TypeError, AttributeError) as error:
            QMessageBox.warning(self, 'Cannot open recording', str(error));return
        self.candidate_runs = runs
        self._populate(self.candidate, runs)
        self.compare_button.setEnabled(True)

    def show_summary(self):
        if not self.runs:return
        run = self.runs[self.baseline.currentIndex()]
        result = {'samples': len(run['samples']), 'skipped_lines': run.get('skipped', 0),
                  'runs': [summary.summarize_run(run['samples'])]}
        self.output.setPlainText(run_label(run) + '\n\n' + summary.to_text(result))

    def show_compare(self):
        try:
            result = compare_runs(self.runs[self.baseline.currentIndex()],
                                  self.candidate_runs[self.candidate.currentIndex()],
                                  self.threshold.value() if self.use_threshold.isChecked() else None)
        except (OSError, ValueError, TypeError, IndexError) as error:
            QMessageBox.warning(self, 'Cannot compare recordings', str(error));return
        self.output.setPlainText(result)
