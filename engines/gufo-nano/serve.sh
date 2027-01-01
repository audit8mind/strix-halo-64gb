#!/usr/bin/env bash
# Run from the directory containing the four verified model files.
set -euo pipefail
usage() {
    echo "Usage: bash serve.sh {standard|elastic|elastic-ab} /path/to/gufo" >&2
    exit 2
}
[[ $# == 2 ]] || usage
extra=()
case "$1" in
    standard) sessions=2; context=524288; ram=536870912 ;;
    elastic|elastic-ab)
        sessions=4; context=786432; ram=1073741824
        if [[ $1 == elastic-ab ]]; then extra=(--expert-cache-bytes 36238786560); fi ;;
    *) usage ;;
esac
model=NemoChonk-Nano-95B-A7B-Preview
stem="UD-Q4_K_XL/$model-UD-Q4_K_XL"
mtp="mtp-$model-Q8_0.gguf"
for file in "$stem"-0000{1,2}-of-00002.gguf "$mtp" mmproj-BF16.gguf; do
    if [[ ! -s $file || ! -r $file ]]; then
        echo "Missing or unreadable: $file" >&2
        exit 1
    fi
done
exec "$2" serve llm --no-download --host 127.0.0.1 --port 8080 \
    --model "$stem-00001-of-00002.gguf" \
    --served-model-name nemochonk-nano-95b-a7b-preview \
    --mtp-model "$mtp" --mmproj mmproj-BF16.gguf --speculative mtp \
    --sessions "$sessions" --context "$context" --stream-experts \
    --cache-ram-bytes "$ram" --log-progress --stall-timeout-ms 180000 \
    --max-request-bytes 268435456 "${extra[@]}"
