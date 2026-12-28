#!/bin/bash
# Run from any directory. Only the named branch is resumed.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/scripts" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
py=/usr/bin/python3
case "${1:-check}" in
 check)
   ./research.sh progress --open --hash
   for mode in silhouette relay swing external; do ./research.sh "$mode" check; done
   "$py" -u audit/check_stage.py partial
   ;;
 evidence)
   "$py" -u audit/check_stage.py
   "$py" publication/stage_note.py
   ;;
 validation)
   ./research.sh swing val 6
   ;;
 independent)
   sha256sum --quiet -c manifests/swing-choice.lock
   ./research.sh swing held 6
   ;;
 dispatch)
   sha256sum --quiet -c manifests/dispatch-choice.lock
   if ! test -s manifests/dispatch-test-done.lock; then "$py" -u dispatch/plan.py test 3; fi
   sha256sum --quiet -c manifests/dispatch-test-done.lock
   ./research.sh cert-arcs curve_dispatch_val curve_dispatch_test
   ;;
 external)
   ./research.sh external check
   if ! test -s manifests/external-done.lock; then ./research.sh external run 2; fi
   sha256sum --quiet -c manifests/external-done.lock
   ./research.sh cert-arcs curve_external
   ;;
 transit)
   sha256sum --quiet -c manifests/transit-complete-turn.lock
   if ! test -s manifests/transit-test-done.lock; then "$py" -u audit/complete_turn.py finish; fi
   sha256sum --quiet -c manifests/transit-test-done.lock
   ./research.sh cert-arcs curve_transit_dev curve_transit_val curve_transit_test
   ;;
 duet)
   sha256sum --quiet -c manifests/duet.lock
   if ! test -s manifests/duet-complete.lock; then "$py" -u duet/launch.py run 3; fi
   sha256sum --quiet -c manifests/duet-complete.lock
   ;;
 visibility) ./research.sh cert-arcs curve_fov ;;
 memory)
   sha256sum --quiet -c manifests/memory-points.lock
   "$py" -u audit/sources/resolve.py run
   sha256sum --quiet -c manifests/transit-test-done.lock
   "$py" -u memstudy/plan.py match
   ;;
 slack)
   sha256sum --quiet -c manifests/corridor-complete.lock
   "$py" -u audit/slack/verify.py run curve_corridor_test curve_direct_test
   ;;
 nesting)
   sha256sum --quiet -c manifests/nesting.lock
   for b in curve_sil_test curve_sil_frames; do
     if ! test -s "analysis/nesting/$b/trace.json"; then "$py" -u audit/nesting/added.py "$b"; fi
     "$py" -u audit/nesting/matched.py "$b"
   done
   ;;
 weights)
   test -s analysis/pool/synthesis.json
   "$py" -u dashboard/weights.py --complete
   node_bin="$(command -v node || find "$HOME/.vscode-server/cli/servers" -path '*/server/node' -executable -type f -print -quit)"
   "$node_bin" audit/reweight.js
   ;;
 *) echo "check | evidence | validation | independent | dispatch | external | transit | duet | visibility | memory | slack | nesting | weights" >&2; exit 2 ;;
esac
