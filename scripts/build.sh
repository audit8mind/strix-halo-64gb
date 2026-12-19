#!/usr/bin/env bash
set -euo pipefail
work=$(realpath "${1:?pass the prepared build directory}")
cd "$(dirname "$0")/.."
test -f "$work/env.sh"
image=$(python3 -c 'import json; print(json.load(open("sources.json"))["nano_image"]["ref"])')
id=$(python3 -c 'import json; print(json.load(open("sources.json"))["nano_image"]["id"])')
# A local OCI import can have a different registry name.
image=${LOCAL_IMAGE:-$image}
test "$(podman image inspect --format '{{.Id}}' "$image")" = "$id"
limits=()
if [[ -n ${BUILD_MEMORY:-} ]]; then
    limits+=(--memory "$BUILD_MEMORY" --memory-swap "${BUILD_TOTAL:-3g}")
fi
podman run --rm --pull=never --network=none --cap-drop=all --security-opt no-new-privileges \
    --userns=keep-id:uid=1000,gid=1000 "${limits[@]}" \
    -v "$work:/work" -v "$PWD/engines/nano:/recipe:ro" -w /work \
    -e HOME=/work/home -e JOBS="${JOBS:-4}" -e CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}" \
    "$image" sh /recipe/compile.sh
sha256sum "$work/gufo-build/gufo"
