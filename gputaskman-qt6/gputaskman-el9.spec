Name:           gputaskman-qt6
Version:        0.7.0
Release:        2%{?dist}
Summary:        Qt 6 GPU telemetry and process monitor
License:        MIT AND LGPL-3.0-only
BuildArch:      x86_64
AutoReqProv:    no
%global _build_id_links none
# Resolve shared objects by ABI on both SUSE and Enterprise Linux.
Requires:       /usr/bin/pkexec
Requires:       (dejavu-sans-fonts or dejavu-fonts)
Requires:       libc.so.6(GLIBC_2.34)(64bit)
Requires:       libstdc++.so.6()(64bit)
Requires:       libgcc_s.so.1()(64bit)
Requires:       libdbus-1.so.3()(64bit)
Requires:       libGL.so.1()(64bit)
Requires:       libEGL.so.1()(64bit)
Requires:       libfontconfig.so.1()(64bit)
Requires:       libfreetype.so.6()(64bit)
Requires:       libglib-2.0.so.0()(64bit)
Requires:       libgthread-2.0.so.0()(64bit)
Requires:       libzstd.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libxcb.so.1()(64bit)
Requires:       libxcb-cursor.so.0()(64bit)
Requires:       libxcb-keysyms.so.1()(64bit)
Requires:       libxcb-icccm.so.4()(64bit)
Requires:       libxcb-image.so.0()(64bit)
Requires:       libxcb-render-util.so.0()(64bit)
Requires:       libxcb-randr.so.0()(64bit)
Requires:       libxcb-xkb.so.1()(64bit)
Requires:       libxcb-shape.so.0()(64bit)
Requires:       libxcb-sync.so.1()(64bit)
Requires:       libxcb-render.so.0()(64bit)
Requires:       libxcb-shm.so.0()(64bit)
Requires:       libxcb-xfixes.so.0()(64bit)
Requires:       libxcb-glx.so.0()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libwayland-cursor.so.0()(64bit)
Requires:       libwayland-egl.so.1()(64bit)

%description
Qt frontend using the gputaskman 0.7.0 collector. Only the read-only collector
is elevated through Polkit; the graphical window remains unprivileged.

%{!?qt_root:%global qt_root /work/qt}
%{!?upstream_root:%global upstream_root /work/gputaskman-upstream-0.7.0}

%install
install -d %{buildroot}/opt/gputaskman-qt6/gui %{buildroot}/opt/gputaskman-qt6/collector
cp -a %{qt_root}/dist/gputaskman-qt6/. %{buildroot}/opt/gputaskman-qt6/gui/
cp -a %{qt_root}/dist/gputaskman-collector/. %{buildroot}/opt/gputaskman-qt6/collector/
cp -a %{qt_root}/runtime-notices/licenses %{buildroot}/opt/gputaskman-qt6/collector/
install -m644 %{qt_root}/runtime-notices/LICENSE %{qt_root}/runtime-notices/PYTHON-LICENSE.txt %{qt_root}/runtime-notices/THIRD-PARTY-NOTICES.txt %{buildroot}/opt/gputaskman-qt6/collector/
install -Dm755 %{qt_root}/gputaskman-qt6-launcher %{buildroot}%{_bindir}/gputaskman-qt6
install -Dm644 %{qt_root}/gputaskman-qt6.desktop %{buildroot}%{_datadir}/applications/gputaskman-qt6.desktop
install -Dm644 %{qt_root}/gputaskman-qt6.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/gputaskman-qt6.svg
install -Dm644 %{qt_root}/org.local.gputaskman.qt6.policy %{buildroot}%{_datadir}/polkit-1/actions/org.local.gputaskman.qt6.policy
install -d %{buildroot}/usr/lib/gputaskman-qt6
install -m644 %{qt_root}/gui.py %{qt_root}/recording_analysis.py %{qt_root}/report_viewer.py %{buildroot}/usr/lib/gputaskman-qt6/
install -d %{buildroot}%{_docdir}/gputaskman-qt6 %{buildroot}%{_licensedir}/gputaskman-qt6
cp -a %{qt_root}/third-party %{buildroot}%{_docdir}/gputaskman-qt6/
cp -a %{qt_root}/runtime-notices %{buildroot}%{_docdir}/gputaskman-qt6/
install -m644 %{qt_root}/THIRD_PARTY.md %{qt_root}/release/gputaskman-qt6_0.7.0-1_source.tar.gz %{buildroot}%{_docdir}/gputaskman-qt6/
install -m644 %{qt_root}/LICENSE %{qt_root}/LICENSE-GUI.txt %{buildroot}%{_licensedir}/gputaskman-qt6/
install -m644 %{upstream_root}/LICENSE %{buildroot}%{_licensedir}/gputaskman-qt6/LICENSE-COLLECTOR.txt

%files
/opt/gputaskman-qt6
%{_bindir}/gputaskman-qt6
/usr/lib/gputaskman-qt6
%{_datadir}/applications/gputaskman-qt6.desktop
%{_datadir}/icons/hicolor/scalable/apps/gputaskman-qt6.svg
%{_datadir}/polkit-1/actions/org.local.gputaskman.qt6.policy
%doc %{_docdir}/gputaskman-qt6
%license %{_licensedir}/gputaskman-qt6
