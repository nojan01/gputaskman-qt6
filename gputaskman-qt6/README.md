# GPU Task Manager · Qt 6

A native, MIT-licensed Linux GPU monitor built on Scott Hanselman's
[gputaskman](https://github.com/shanselman/gputaskman) 0.8.0 collector.
Uses PySide6 with an original dark interface, clear charts and independent GPU views.

## Download 0.8.0 for Linux x86_64

| Package | Target systems |
| --- | --- |
| [DEB](https://github.com/nojan01/gputaskman-qt6/releases/download/v0.8.0-1/gputaskman-qt6_0.8.0-1_amd64.deb) | Debian, Linux Mint and Ubuntu |
| [RPM](https://github.com/nojan01/gputaskman-qt6/releases/download/v0.8.0-1/gputaskman-qt6-0.8.0-1.linux.x86_64.rpm) | Enterprise Linux and SUSE |
| [AppImage](https://github.com/nojan01/gputaskman-qt6/releases/download/v0.8.0-1/GPU-Task-Manager-0.8.0-1-x86_64.AppImage) | Linux desktops with glibc 2.34 or newer |

[SHA-256 checksums](https://github.com/nojan01/gputaskman-qt6/releases/download/v0.8.0-1/SHA256SUMS-0.8.0-1) · [Release and sources](https://github.com/nojan01/gputaskman-qt6/releases/tag/v0.8.0-1) · [Test coverage](https://github.com/nojan01/gputaskman-qt6/blob/v0.8.0-1/docs/VALIDATION.md)

Version 0.8.0 was tested on Linux Mint 22.3 and in Debian 13, Ubuntu 24.04,
AlmaLinux 9 and openSUSE Leap 16 containers. Mint 27 and RHEL desktop
were not retested for this release.

## Update 0.8.0

- Diagnostics shows NVLink-C2C status, CPU memory capacity per NUMA node and HBM visibility when reported. Process details show resident mappings and sample age, including in replay. Grace hardware uses Arm CPUs. These x86_64 packages can inspect compatible recordings but do not run natively on Grace.
- Process details show llama.cpp and vLLM offload configuration, buffer tiers and pipeline worker notes. Configuration does not establish where tensors reside.

## Update 0.7.0

- Open **Diagnostics → Temperature sensors** for the selected live GPU. Save the raw readings and read errors as JSON. This separate read-only query runs with your current desktop permissions, even when the main collector has full access. From a terminal use `gputaskman-qt6 --sensors --gpu 0`.
- Process details label PyTorch and MLX launch arguments separately from model files. The collector recognizes Hugging Face snapshot links and PyTorch weight shards. Launch arguments alone do not prove GPU residency.
- Recordings preserve gaps on pause and reconnect. Older collector errors can be recovered as gaps. Full access requires a matching system collector.
- The collector retries NVIDIA telemetry after temporary PCI lookup failures. Process details show why GPU activity is unavailable.
- Returning from playback clears old GPU readings. Process selection clears when a PID is reused.
- Recording analysis includes per-GPU summaries, comparisons and a shortcut to the earliest VRAM peak.

## Install

Download one package and the checksum file into the same directory. Check
that the selected package reports `OK` before installing. Close any running
instance and choose the command for your system.

```sh
sha256sum --ignore-missing -c SHA256SUMS-0.8.0-1
```

```sh
# Debian 13, Linux Mint 22.3/27, LMDE 7, Ubuntu 24.04/26.04
sudo apt install ./gputaskman-qt6_0.8.0-1_amd64.deb
# AlmaLinux / RHEL 9 or 10 with BaseOS and AppStream enabled
sudo dnf install ./gputaskman-qt6-0.8.0-1.linux.x86_64.rpm
# openSUSE Leap 15.6/16 and SLES 16
sudo zypper install ./gputaskman-qt6-0.8.0-1.linux.x86_64.rpm
```

The RPM is unsigned. For portable use, run the AppImage directly.

```sh
chmod +x GPU-Task-Manager-0.8.0-1-x86_64.AppImage
./GPU-Task-Manager-0.8.0-1-x86_64.AppImage
```

If FUSE is unavailable, add `--appimage-extract-and-run`.
On a minimal SUSE desktop using just the AppImage, install the Qt platform
dependencies first. If Qt reports a missing `libgthread-2.0.so.0`, install
`libgthread-2_0-0` with zypper. The RPM requests this dependency automatically.

Launch **GPU Task Manager (Qt 6)** in the application menu or run `gputaskman-qt6`.
The GUI carries a minimal PySide6/Qt 6.8.3 + Python runtime, so no PyQt6 or pip
installation on the target system is required. The distribution package manager installs desktop dependencies. The existing TUI package is not changed or replaced.

At startup, Polkit requests administrator authentication for the **collector
only**. The window stays under your user. Cancelling continues with standard
access. Use `gputaskman-qt6 --standard-access` to skip that request. A graphical
Polkit agent is required for the password dialog. Root shells need no further
authentication. No kernel security settings or drivers are modified.

## Views and controls

- **Overview:** device metrics, GPU + temperature history, GPU memory, system RAM/CPU.
- **Performance:** eight histories or one full-width chart; click a chart to focus it.
- **Processes:** sort/search GPU processes, inspect model evidence, export a snapshot.
- **Diagnostics:** source, driver/backend, stable identities and missing counters.
- **All GPUs:** independent device histories and metrics, offline cards, fleet export.
- **Space:** pause; **Ctrl+R:** reconnect; **Ctrl+P:** processes; **F1:** help.
- Refresh rates: 0.5, 1, 2 and 5 seconds. Changes are sent to the running collector,
  without another password prompt, history reset or loss of pause state.

Charts show the trailing 120 seconds. At 1024×768 / 100% scaling, content can be
scrolled; footer controls remain reachable. Demo previews are explicitly labeled:

```sh
gputaskman-qt6 --demo --demo-gpus 4
```

Demo data is never used in normal startup mode.

## Multiple GPUs

Cards are matched using PCI-verified NVIDIA UUIDs, falling back to verified full
PCI addresses (including the domain). Serial numbers are supplemental only.
No matching by model name is performed. Application GPU numbers can differ from
NVML / `nvidia-smi` indices; the latter are shown in diagnostics/tooltips.

All detected physical GPUs are sampled in one persistent collector process,
without a fixed four-card limit. Selection changes only the view and preserves
separate histories. Inventory is checked every five seconds. Offline cards stay
identifiable, and UUID changes at the same PCI slot create a new device.
PCI-only identity follows the slot, not a replaceable physical card. Unknown
stable identities are explicitly marked session-only.

Individual errors do not stop healthy peers. Expensive NVML telemetry is limited
to each collector's PCI-verified device; inspection budgets are divided across
cards. CPU/RAM is sampled once per frame. Samples are sequential, not a
hardware-synchronized snapshot. Catastrophic driver faults can still require a
reconnect. Separate MIG-instance monitoring is not implemented.

## Interpreting measurements

Unknown is **n/a**, not zero; missing readings are chart gaps. System RAM is
OS-reported and must not be added to GPU memory. NVIDIA Memory activity describes
memory activity, not the fraction of VRAM allocated.

Intel memory can be a visible-client sum, with a PCI-window estimate for capacity;
this is not a complete device-wide measured total. When capacity is unknown,
charts show absolute MB/GB instead of an invalid percentage. An adaptive byte
axis is not a capacity estimate. Intel temperature can be the labeled CPU-package
fallback. Extra privileges cannot create counters the driver does not expose.

Process details preserve measured/inferred/runtime-reported distinctions. Model
files and buffer logs can span GPUs; they do not prove per-device placement.
Exports can contain local paths, model names and hardware identifiers. There is
no added telemetry, process-memory dumping, inference request or process-control action.

## Licenses

Application GUI, collector integration, tests, packaging and original icon:
**MIT**, Copyright (c) 2026 Norbert Jander. Original gputaskman code remains
**MIT**, Copyright (c) 2026 Scott Hanselman; its notice is preserved.

Qt/PySide/Shiboken, Python, ICU and other dependencies retain their own licenses.
**The MIT license does not relicense the runtime libraries.** LGPL texts, original
notices, corresponding source archives and library-replacement instructions are
provided. See [THIRD_PARTY.md](THIRD_PARTY.md). No GPL-only optional Qt modules
or PyQt6 are bundled.

## Build and test

Release binaries are built in an AlmaLinux 9 container (glibc 2.34, Python 3.12,
`binutils`, `rpm-build`) for Linux x86_64. `build_deb.py` needs `dpkg-deb`,
`gputaskman-el9.spec` builds the RPM. Any amd64 host with Python 3.12 works for
development. The repository keeps the MIT upstream source separately.

```sh
python3 -m venv /tmp/gputaskman-build-env
/tmp/gputaskman-build-env/bin/pip install -r collector-requirements.txt -r gui-requirements.txt
/tmp/gputaskman-build-env/bin/pip install -e ../gputaskman-upstream-0.8.0
/tmp/gputaskman-build-env/bin/pyinstaller --noconfirm --clean worker.spec
QT_QPA_PLATFORM=offscreen /tmp/gputaskman-build-env/bin/python -m unittest discover -s . -p 'test_*.py'
/tmp/gputaskman-build-env/bin/pyinstaller --noconfirm --clean gui.spec
python3 build_deb.py
```

Official library sources and hashes are listed in `third-party/sources.json`.
Redistributors must preserve notices and equivalent source access. The GUI spec
keeps selected LGPL Qt modules/plugins and shared ICU, leaving standard desktop
libraries as distribution dependencies. Check ELF requirements when changing
build environments.

## Validation limits

See the release validation report. Tests with 4, 8 and 16 identical NVIDIA cards
are simulations; no physical multi-NVIDIA server has been validated. Container
GUI tests do not validate every real driver, native desktop session or iLO
latency/compression. Report hardware, driver, PCI/UUID identification, expected
behavior and observed behavior when reporting a GPU-specific problem.

## Recording and playback

Use **Record** to stream complete all-GPU samples to a JSONL file, and **Stop recording** to finish. Recording follows the refresh rate; pausing acquisition also pauses recording. Files are flushed after every sample. They contain hardware identifiers, process details and potentially local paths/model names; share deliberately.

**Open recording** stops the live collector and replays the saved samples using original time intervals. All views and per-GPU histories remain available. Use Pause/Resume, Rewind and 0.5×/1×/2×/4× speed (applied to the next scheduled interval). **Jump to VRAM peak** (P) pauses at the earliest maximum for the selected GPU and current run. The timestamp and sample position appear beside the controls. Return to live restarts acquisition and may require authentication. Playback does not require elevated access. Playback currently loads files up to 256 MB into memory; recording streams to disk without this size limit. No general random seeking or CSV export is included.

**Summary / compare** analyzes saved Qt fleet recordings or upstream JSONL recordings without collecting data. Select each GPU/run independently, including two runs from the same file. Summaries show averages, peaks and the VRAM peak time; mixed temperature or power sources are labeled. Comparisons show device and measured process-group peaks and optionally estimate time strictly above a VRAM threshold. Missing readings break coverage and never become zero; incompatible adapter identities are rejected and weak matches are reported. Analysis uses temporary local files for comparison and removes them afterward.

Recording duration can be set from 1 to 10080 minutes (7 days); 0 / Unlimited keeps recording until stopped. The countdown uses elapsed monotonic time, including acquisition pauses. At expiry the file closes automatically while live monitoring continues. The duration is locked during recording and playback.

## AppImage

The AppImage build produces GPU-Task-Manager-0.8.0-1-x86_64.AppImage. Without a system collector it uses its bundled collector in standard-access mode. Full GPU-counter access requires installing the matching DEB or RPM (system collector and Polkit policy); the AppImage uses that helper when its version matches. Root is not needed for playback. If FUSE is unavailable use --appimage-extract-and-run. Requires x86_64 Linux, glibc >= 2.34, working desktop graphics libraries and host GPU drivers.

AppImage runtime notices/build information are in third-party/appimage; corresponding runtime/libfuse sources are a separate release asset. To build, run build_deb.py then build_appimage.py --appimagetool /path/to/appimagetool --runtime-file /path/to/runtime-x86_64.

## Earlier releases

### Local update 0.4.6-2

Collector v0.4.6 (commit edd4f901c1058ebb74e65cf86b83ac51b47af88c) is bundled from the unmodified upstream source. Qt/PySide6 remains 6.8.3. The compact startup layout also supports 800×600 iLO7 consoles; a scroll area keeps controls reachable on the smallest screens. Multi-GPU views, recording/playback, identities and the dark theme are retained. Physical NVIDIA and multi-GPU server validation is still required.

### Update 0.5.2

The frontend follows gputaskman 0.5.2. New compared with 0.4.6:

- Unattributed GPU memory on the Processes page (device usage minus measured process memory).
- Optional vLLM endpoints, as upstream `--vllm-endpoint`: start with
  `gputaskman-qt6 --vllm-endpoint HOST_PID=http://127.0.0.1:PORT` (repeatable) or use
  **vLLM endpoints…** on the Processes page. These are user-supplied associations; the collector
  makes keyless loopback GET requests only. The readings are runtime-reported, shown separately
  and never added to GPU memory totals. Not validated here against a real vLLM server.
- `gputaskman-qt6 --report-viewer [FILE]` opens the lightweight TXT / JSON report reader.
- The built-in GPU test suite is not part of this build.
