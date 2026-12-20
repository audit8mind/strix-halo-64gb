#!/usr/bin/env bash
set -euo pipefail
lab=$(realpath "${1:?pass the lab directory}")
cd "$(dirname "$0")/../.."
work="$lab/glimmer-build"
source_dir="$lab/glimmer-sources"
python3 scripts/assets.py check glimmer-sources "$lab"
image=${LOCAL_IMAGE:-$(python3 -c 'import json; print(json.load(open("sources.json"))["nano_image"]["ref"])')}
id=$(python3 -c 'import json; print(json.load(open("sources.json"))["nano_image"]["id"])')
test "$(podman image inspect --format '{{.Id}}' "$image")" = "$id"

mkdir "$work"
mkdir -p "$work/src/gufo" "$work/src/extension"
cp engines/nano/sdk.sh "$work/env.sh"
cp engines/glimmer/compile.sh "$work/build.sh"
for part in gufo extension; do
    tar -xzf "$source_dir/$part.tar.gz" --strip-components=1 -C "$work/src/$part"
done
podman run --rm --pull=never --network=none --cap-drop=all \
    --security-opt no-new-privileges --userns=keep-id:uid=1000,gid=1000 \
    --memory=10g --memory-swap=10g --cpus=5 \
    -v "$work:/work" -v "$work/src:/work/src:ro" -w /work -e HOME=/work/home \
    "$image" /bin/sh /work/build.sh
sha256sum "$work/build/gufo"
