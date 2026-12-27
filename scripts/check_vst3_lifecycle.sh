#!/usr/bin/env bash
# Linux x86-64, opt-in: load only the independently identified trusted module.
set -euo pipefail
if [[ $# != 2 ]]; then
    echo "Usage: bash scripts/check_vst3_lifecycle.sh DPF_CHECKOUT LEVELER_VST3_MODULE" >&2
    exit 2
fi
dpf=$(realpath -- "$1")
module=$(realpath -- "$2")
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
expected=07f7c9e7b73b1f5a10148e1d6d506b93030f38006f174b5cf00498264fcde88c
actual=$(sha256sum < "$module")
if [[ ${actual%% *} != "$expected" ]]; then
    echo "Refusing to load a module other than the exact trusted mono leveler." >&2
    exit 2
fi
if [[ $(git -C "$dpf" rev-parse HEAD) != 4238e1c7f0351bbe488d79f0899c540543ac7583 ]] ||
   ! git -C "$dpf" diff --quiet HEAD -- distrho/src/travesty; then
    echo "Use a fresh trusted checkout of the pinned DPF revision." >&2
    exit 2
fi
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
"${CXX:-c++}" -std=c++17 -Wall -Wextra -Werror -O2 -I"$dpf/distrho/src" \
    "$root/plugins/check_vst3_lifecycle.cpp" -ldl -o "$tmp/probe"

for mode in clean retain-processor retain-controller; do
    if ! "$tmp/probe" "$module" "$mode" 2>"$tmp/$mode.log"; then
        cat "$tmp/$mode.log" >&2
        exit 1
    fi
done
if [[ -s "$tmp/clean.log" ]]; then
    cat "$tmp/clean.log" >&2
    exit 1
fi
expect_warning() {
    local mode=$1
    local child=$2
    printf '[dpf] DPF warning: asked to delete component while %s still active (refcount 1)\n' \
        "$child" | diff -u - "$tmp/$mode.log"
}
expect_warning retain-processor 'audio processor'
expect_warning retain-controller 'edit controller'
echo "Exact expected diagnostics matched; minimal host, not DAW qualification."
