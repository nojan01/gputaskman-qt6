# Release v0.3.0 validation

Primary targets: **Debian 13.7** and **Ubuntu 26.04**, Linux amd64.
The final DEB was installed in clean official containers for both releases.
The Debian image explicitly reported `DEBIAN_VERSION_FULL=13.7`.

| Check | Debian 13.7 | Ubuntu 26.04 |
|---|---|---|
| apt installation of final DEB / runtime dependencies | passed | passed |
| bundled PySide6/Qt GUI, 4 and 16 synthetic GPUs | passed | passed |
| live collector communication, navigation and clean shutdown | passed | passed |
| X11/XCB via Xvfb, 1024×768 | passed | passed |
| Wayland via headless Weston, 1024×768 | passed | passed |
| collector JSON sample and stable Intel PCI identity | passed | passed |

29 automated GUI/identity/fleet/refresh tests passed after the PySide6 migration.
Cases cover 4/8/16 identical models, reordered indices, UUID/PCI identity,
unsupported serials, offline/replaced cards, history isolation, unknown vs zero,
absolute memory charts, pause and refresh changes without restarting the worker.

Qt/PySide6 6.8.3, Python 3.12.3 and PyInstaller 6.22.3 are recorded in BUILDINFO.json.
The GUI imports only QtCore/QtGui/QtWidgets. Transitive LGPL Qt modules are listed
in THIRD_PARTY.md. No PyQt6, QtVirtualKeyboard, QtPdf or QtQuick/QML is bundled.
Matching library source archives and license texts accompany the release.

The existing local TUI was not changed. Real multi-NVIDIA hardware was not
available: simulated fleets do not validate real driver behavior or performance.
The native tests above use virtual X11/Wayland servers inside containers, not
physical iLO hardware. They do not establish compatibility with every desktop,
GPU driver, MIG configuration, authentication agent or server firmware.
MIG instances are not separately monitored. NVIDIA/AMD hardware reports are welcome.

## 0.4.3 / 2026-11-16

Unmodified upstream v0.4.3 collector integrated. 682 upstream tests completed successfully (6 platform skips); 34 Qt/integration tests passed. Frozen GUI passed live collector/navigation and 16-GPU demo self-tests. Fresh package installation passed in Debian 13.7 and Ubuntu 26.04 containers: offscreen 4/16-GPU demos, real collector communication, X11/XCB and headless Wayland at 1024×768. Container tests do not validate physical Intel Xe or multi-NVIDIA hardware, GPU performance-counter permissions or real iLO behavior.

## 0.4.3-2 / AppImage

35 Qt/integration tests passed, including Diagnostics scroll preservation while readings change. Frozen AppImage demo test passed for 16 GPUs. Fresh Debian 13.7 and Ubuntu 26.04 containers passed DEB offscreen/live, X11/XCB and headless Wayland at 1024×768. With the installed /opt collector hidden, the AppImage passed 16-GPU demo and real bundled-collector/navigation self-tests on both systems using extract-and-run mode. Host FUSE mounting was unavailable (missing fusermount/device), so normal mounted launch remains unvalidated here; extract-and-run was tested. Matching DEB dependencies were installed in these desktop test environments. No new physical GPU hardware validation.

## 0.6.0-1 / 2026-12-12

Unmodified upstream v0.6.0 collector integrated into the Qt 0.5.2 frontend. 986 upstream tests passed (6 platform skips); 53 Qt/integration tests passed, including the live frozen-collector test. Binaries built in an AlmaLinux 9 container (glibc 2.34). Fresh package installation passed in Debian 13, Ubuntu 24.04 (Linux Mint 22.3 base), Ubuntu 26.04 and AlmaLinux 9 containers: version check, offscreen 16-GPU demo self-test and real collector output (`collector_version` 0.6.0). The AppImage starts with `--appimage-extract-and-run`. Container tests do not validate physical NVIDIA hardware, NVML permission errors, Polkit dialogs or real iLO behavior.

## 0.7.0-1 / 2026-12-19

All 81 upstream files matched v0.7.0 (5c93b29219fb55e7ed397a8fce4f36e36e6e62fa).
Upstream tests on Linux Mint 22.3 passed with 1031 successes and 6 skips.
All 61 Qt tests passed, including live sensor diagnostics on Intel i915.
The AlmaLinux 9 built binaries passed offscreen demo tests with 4, 8 and 16 simulated GPUs.
Extracted DEB and RPM payloads and the AppImage in extract-and-run mode passed
standard-access live tests and sensor JSON checks on Mint. The extracted RPM
also passed the live self-test in the AlmaLinux 9 build container.
Physical NVIDIA and AMD devices, Polkit approval and native package installation remain untested.

## Linux package compatibility · 2026-12-19

Qt and collector 0.7.0, x86_64. DEB and AppImage revision 1. The common RPM revision 2 resolves dependencies by shared library names, including libgthread, Wayland cursor and Wayland EGL. The GUI and collector payloads are unchanged. Use scripts/build-linux-rpm.sh after the DEB build, then scripts/check-packages.sh for disposable Podman tests.

| Environment | Packages and tests |
| --- | --- |
| Debian 13, Ubuntu 24.04 and 26.04 | Installed DEB and extract-and-run AppImage passed live and four-GPU demo checks under Xvfb. |
| Ubuntu 22.04 | AppImage live and demo checks passed under Xvfb with desktop dependencies installed. Use the AppImage here. |
| Mint 22.3 Cinnamon | Extracted DEB and AppImage passed on the host X11 session. AppImage also passed the Weston Wayland check. |
| Mint 27 Adrien | Isolated userspace with system libraries from the powered-off VM and host X11. Extracted DEB passed live and demo checks. AppImage passed the live check. No guest boot or package installation. |
| AlmaLinux 9.8 and 10.2 | DNF installed the common RPM. Live and demo passed. X11 and Wayland passed. |
| Red Hat UBI 9.9 and 10.3 | DNF installed the common RPM after adding matching AlmaLinux XCB utilities and libxkbcommon-x11 to the test containers. Live, demo, X11 and Wayland passed. The stock UBI repositories alone lack these dependencies. Full RHEL desktop installation remains untested. |
| openSUSE Leap 15.6 and 16.0, SUSE Linux Enterprise Server 16.0 BCI | Zypper installed the common RPM. Live, demo, X11 and Wayland passed. |

RPM environments also passed an AppImage live check with the matching system collector available. On a minimal Leap 16 image, the AppImage alone initially lacked libgthread-2.0.so.0. The RPM pulls in libgthread-2_0-0. For a standalone AppImage, install this package and the Qt platform dependencies separately.

The container checks use the host kernel. X11 used Xvfb or an isolated userspace connected to the host X server. Wayland used the Qt wayland plugin against a headless Weston compositor. Live tests verify collector protocol and navigation even when no GPU is visible. Standard access only. These checks do not cover GPU driver accuracy, authentication dialogs or a full desktop login.

## 0.8.0-1 / 2026-12-21

All 84 source files matched upstream v0.8.0 (214eb9303f60e5474348d2c56edc645befc524ce).
Upstream ran 1,139 tests with six skips and no failures. All 63 Qt integration
tests passed. The frozen GUI passed simulated 4, 8 and 16 GPU checks.

- Mint 22.3 with Intel graphics, offscreen Qt. Live navigation and sensor
  checks passed for extracted DEB and RPM payloads and AppImage extract-and-run.
- Debian 13, Ubuntu 24.04 and openSUSE Leap 16 containers. Native package
  installation and AppImage passed live and four-GPU demo checks under Xvfb.
- AlmaLinux 9 build container. The extracted RPM passed live navigation offscreen.
- The final repack corrected the mdit-py-plugins pin in the bundled source.
  Both native packages retained byte-identical application files under /opt.
  All six SHA-256 checks passed.

C2C, NUMA and offload rendering used synthetic data. No native Grace hardware,
RHEL desktop or Mint 27 run was available for this build.
