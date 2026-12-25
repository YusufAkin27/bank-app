#!/bin/bash
# Runs one heavy job (render, bake, cloth, big texture) in one of two shared CPU slots, 2 threads each.
# Usage: Tools/slot.sh python3 preview.py ...   Waits for a free slot, first come, first served; the slot is freed when the job ends or dies.
#        BS_URGENT=1 Tools/slot.sh ...          Goes before the normal waiting jobs (running jobs are not touched). Only when the coordinator says so.
#        Tools/slot.sh --queue                  Shows the waiting jobs in order.
# The queue is an append-only log: "W <class> <number> <pid> <command>" = waiting, "S <number>" = started.
D=${BS_SLOT_DIR:-/tmp/bs_slots}; mkdir -p "$D"; LOG=$D/queue.log; touch "$LOG"
waiting() {  # waiting jobs in order, without those whose slot.sh process is gone
  awk '$1=="S"{s[$2]=1} $1=="W"{n[++c]=$3; l[c]=$0} END{for(i=1;i<=c;i++) if(!(n[i] in s)) print l[i]}' "$LOG" | sort -k2,2n -k3,3n |
    while read -r _ class num pid cmd; do grep -qa slot "/proc/$pid/cmdline" 2>/dev/null && echo "$num $pid $class $cmd"; done
}
if [ "$1" = --queue ]; then waiting; exit; fi
export BS_THREADS=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
[ -n "$BS_IN_SLOT" ] && exec "$@"   # called from a job that already has a slot
exec 8>"$D/counter.lock"; flock 8
NUM=$(( $(grep -c '^W' "$LOG") + 1 ))
echo "W $([ -n "$BS_URGENT" ] && echo 0 || echo 1) $NUM $$ $(echo "$*" | tr '\n' ' ' | cut -c1-150)" >>"$LOG"
exec 8>&-
unset BS_URGENT
while :; do
  if [ "$(waiting | head -1 | cut -d' ' -f1)" = "$NUM" ]; then
    for i in 1 2; do
      exec 9>"$D/$i"
      if flock -n 9; then echo "S $NUM" >>"$LOG"; BS_IN_SLOT=1 nice -n 5 "$@"; exit $?; fi
    done
  fi
  sleep 1
done
