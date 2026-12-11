Name:           gputaskman-qt6
Version:        0.6.0
Release:        1%{?dist}
Summary:        Qt 6 GPU telemetry and process monitor
License:        MIT AND LGPL-3.0-only
BuildArch:      x86_64
AutoReqProv:    no
%global _build_id_links none
Requires:       polkit, libxcb, xcb-util-cursor, xcb-util-wm, xcb-util-keysyms
Requires:       xcb-util-renderutil, libxkbcommon-x11, mesa-libGL, mesa-libEGL
Requires:       fontconfig, dejavu-sans-fonts, dbus-libs

%description
Qt frontend using the gputaskman 0.6.0 collector. Only the read-only collector
is elevated through Polkit; the graphical window remains unprivileged.

%install
install -d %{buildroot}/opt/gputaskman-qt6/gui %{buildroot}/opt/gputaskman-qt6/collector
cp -a /work/qt/dist/gputaskman-qt6/. %{buildroot}/opt/gputaskman-qt6/gui/
cp -a /work/qt/dist/gputaskman-collector/. %{buildroot}/opt/gputaskman-qt6/collector/
cp -a /work/qt/runtime-notices/licenses %{buildroot}/opt/gputaskman-qt6/collector/
install -m644 /work/qt/runtime-notices/LICENSE /work/qt/runtime-notices/PYTHON-LICENSE.txt /work/qt/runtime-notices/THIRD-PARTY-NOTICES.txt %{buildroot}/opt/gputaskman-qt6/collector/
install -Dm755 /work/qt/gputaskman-qt6-launcher %{buildroot}%{_bindir}/gputaskman-qt6
install -Dm644 /work/qt/gputaskman-qt6.desktop %{buildroot}%{_datadir}/applications/gputaskman-qt6.desktop
install -Dm644 /work/qt/gputaskman-qt6.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/gputaskman-qt6.svg
install -Dm644 /work/qt/org.local.gputaskman.qt6.policy %{buildroot}%{_datadir}/polkit-1/actions/org.local.gputaskman.qt6.policy
install -d %{buildroot}/usr/lib/gputaskman-qt6
install -m644 /work/qt/gui.py /work/qt/recording_analysis.py /work/qt/report_viewer.py %{buildroot}/usr/lib/gputaskman-qt6/
install -d %{buildroot}%{_docdir}/gputaskman-qt6 %{buildroot}%{_licensedir}/gputaskman-qt6
cp -a /work/qt/third-party %{buildroot}%{_docdir}/gputaskman-qt6/
cp -a /work/qt/runtime-notices %{buildroot}%{_docdir}/gputaskman-qt6/
install -m644 /work/qt/THIRD_PARTY.md /work/qt/complete-source.tar.gz %{buildroot}%{_docdir}/gputaskman-qt6/
install -m644 /work/qt/LICENSE /work/qt/LICENSE-GUI.txt %{buildroot}%{_licensedir}/gputaskman-qt6/
install -m644 /work/gputaskman-upstream/LICENSE %{buildroot}%{_licensedir}/gputaskman-qt6/LICENSE-COLLECTOR.txt

%files
/opt/gputaskman-qt6
%{_bindir}/gputaskman-qt6
/usr/lib/gputaskman-qt6
%{_datadir}/applications/gputaskman-qt6.desktop
%{_datadir}/icons/hicolor/scalable/apps/gputaskman-qt6.svg
%{_datadir}/polkit-1/actions/org.local.gputaskman.qt6.policy
%doc %{_docdir}/gputaskman-qt6
%license %{_licensedir}/gputaskman-qt6
