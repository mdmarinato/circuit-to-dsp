#!/usr/bin/env bash
set -euo pipefail
dpf=${1:?Supply the pinned DPF checkout}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
g++ -std=c++17 -I"$dpf" plugins/check.cpp -ldl -o "$work/host"
for model in monotron_delay cgs26 differential_drive; do
  out="$work/$model"
  python3 scripts/build_plugin.py "web/references/$model.vult" --dpf "$dpf" --output "$out"
  "$work/host" "$out"/*.vst3/Contents/*/*.so "$out"/*.clap "$out"/*-ladspa.so
  python3 scripts/check_vst3.py "$out"/*.vst3
done
