#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
python_cmd=${PYTHON:-python3}
require_python() {
  "$1" -c '
import sys
if not (3, 14) <= sys.version_info[:2] < (3, 16):
    raise SystemExit(
        f"gnn-models requires Python 3.14 or 3.15, found {sys.version.split()[0]}; "
        f"set {sys.argv[1]} to a supported interpreter"
    )
' "$2"
}
case "${1:-check}" in
  check) require_python "$python_cmd" PYTHON
         "$python_cmd" -m unittest discover -s tests -v
         exec "$python_cmd" scripts/study.py ;;
  paper-check|paper)
         if [ -n "${PAPER_PYTHON:-}" ]; then
           paper_python=$PAPER_PYTHON
           require_python "$paper_python" PAPER_PYTHON
         else
           paper_python=$python_cmd
           require_python "$paper_python" PYTHON
         fi
         if [ "$1" = paper ]; then mkdir -p output/manuscript; set -- build --out "$PWD/output/manuscript"; else set -- check; fi
         exec "$paper_python" "${GNN_PAPER_TOOL:?Set GNN_PAPER_TOOL to core scripts/research_paper.py}" "$@" --repo "$PWD" ;;
  *) echo "usage: ./run.sh [check|paper-check|paper]" >&2; exit 2 ;;
esac
