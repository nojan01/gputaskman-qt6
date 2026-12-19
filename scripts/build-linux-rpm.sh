#!/bin/sh
# Use the same frozen EL9 binaries and source archive as the DEB.
set -eu
cd "$(dirname "$0")/../gputaskman-qt6"
rpmbuild -bb --define "_topdir $PWD/build/rpm" --define "qt_root $PWD" \
    --define "upstream_root $(realpath ../gputaskman-upstream-0.7.0)" \
    --define "dist .linux" --define "__os_install_post %{nil}" gputaskman-el9.spec
cp build/rpm/RPMS/x86_64/gputaskman-qt6-0.7.0-2.linux.x86_64.rpm release/
