#!/bin/bash
# Runs one heavy job (render, bake, cloth, big texture) in one of two shared CPU slots, 2 threads each.
# Usage: Tools/slot.sh python3 preview.py ...      Waits for a free slot; the slot is freed when the job ends or dies.
export BS_THREADS=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
mkdir -p /tmp/bs_slots
while :; do
  for i in 1 2; do
    exec 9>/tmp/bs_slots/$i
    if flock -n 9; then nice -n 5 "$@"; exit $?; fi
  done
  sleep 2
done
