#!/bin/sh
# Install local builds only in ephemeral containers. Run from a Linux x86_64 host.
set -eu
cd "$(dirname "$0")/.."
release="$PWD/gputaskman-qt6/release"
for file in gputaskman-qt6_0.8.0-1_amd64.deb gputaskman-qt6-0.8.0-1.linux.x86_64.rpm GPU-Task-Manager-0.8.0-1-x86_64.AppImage; do
    test -s "$release/$file" || { echo "Missing $file" >&2; exit 1; }
done
if [ "$#" -eq 0 ]; then
    set -- docker.io/library/debian:trixie docker.io/library/ubuntu:24.04 \
        docker.io/library/ubuntu:26.04 docker.io/library/almalinux:9 \
        docker.io/library/almalinux:10 registry.opensuse.org/opensuse/leap:15.6 \
        registry.opensuse.org/opensuse/leap:16.0 registry.suse.com/bci/bci-base:16.0
fi
for image do
    echo "Testing $image"
    podman run --rm -i -v "$release:/pkg:ro" "$image" bash -se <<'CHECK'
source /etc/os-release
echo "$PRETTY_NAME"
case "$ID" in
    debian|ubuntu)
        apt-get update -qq
        DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends /pkg/gputaskman-qt6_0.8.0-1_amd64.deb xvfb xauth ;;
    almalinux|rhel)
        extra=()
        if [[ ${VERSION_ID%%.*} == 9 ]]; then extra+=(xorg-x11-server-Xvfb); fi
        dnf -y install /pkg/gputaskman-qt6-0.8.0-1.linux.x86_64.rpm "${extra[@]}" ;;
    opensuse-leap|sles)
        extra=()
        if [[ $ID == opensuse-leap ]]; then extra+=(xorg-x11-server-Xvfb); fi
        zypper -n install -y --no-recommends --allow-unsigned-rpm /pkg/gputaskman-qt6-0.8.0-1.linux.x86_64.rpm "${extra[@]}" ;;
    *) exit 2 ;;
esac
export QT_QPA_PLATFORM=offscreen APPIMAGE_EXTRACT_AND_RUN=1 XDG_RUNTIME_DIR=/tmp/qt-runtime
mkdir -m700 "$XDG_RUNTIME_DIR"
if command -v Xvfb; then
    Xvfb :92 -screen 0 1280x800x24 -nolisten tcp &
    export DISPLAY=:92 QT_QPA_PLATFORM=xcb
    sleep 1
fi
for app in gputaskman-qt6 /pkg/GPU-Task-Manager-0.8.0-1-x86_64.AppImage; do
    "$app" --version | grep -F 'Qt6 0.8.0'
    "$app" --standard-access --self-test
    "$app" --demo --demo-gpus 4 --self-test
done
echo "PASS $PRETTY_NAME $QT_QPA_PLATFORM"
CHECK
done
