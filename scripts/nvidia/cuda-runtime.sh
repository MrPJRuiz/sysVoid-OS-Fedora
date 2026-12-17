#!/usr/bin/bash
# Run via pkexec only after the user chooses CUDA. Never install drivers here.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin
umask 022
[[ $EUID == 0 && $# == 0 ]]
dest=/usr/local/cuda-13.5
conf=/etc/ld.so.conf.d/sysvoid-cudart-13.conf
lib=libcudart.so.13.5.76
if [[ -e $dest || -e $conf ]]; then
    echo "778df7779c28e74c9b03d2a7bf97badbd520fed5ac4b6a292a0dda1afb6ec749  $dest/lib64/$lib" | sha256sum -c -
    grep -Fxq "$dest/lib64" "$conf"
    exit 0
fi
tmp=$(mktemp -d /var/tmp/sysvoid-cuda.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
curl -q --proto '=https' --retry 2 --max-time 120 -fsSL -o runtime.tar.xz \
    https://developer.download.nvidia.com/compute/cuda/redist/cuda_cudart/linux-x86_64/cuda_cudart-linux-x86_64-13.5.76-archive.tar.xz
echo 'f1d6e5fa74d91c7c18ebeeb13d0067530ad288b6b173b643167a97b8870a3826  runtime.tar.xz' | sha256sum -c -
tar -xf runtime.tar.xz --strip-components=1 --no-same-owner
install -Dm755 "lib/$lib" "$dest/lib64/$lib"
install -m644 LICENSE "$dest/LICENSE"
ln -s "$lib" "$dest/lib64/libcudart.so.13"
ln -s libcudart.so.13 "$dest/lib64/libcudart.so"
echo "$dest/lib64" > "$conf"
restorecon -RF "$dest" "$conf"
ldconfig
