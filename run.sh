#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
python_cmd=${PYTHON:-python3}
case "${1:-check}" in
  check) "$python_cmd" -m unittest discover -s tests -v
         exec "$python_cmd" scripts/study.py ;;
  paper-check|paper) if [ "$1" = paper ]; then set -- build --out "$PWD/output/manuscript"; else set -- check; fi
         exec "${PAPER_PYTHON:-$python_cmd}" "${GNN_PAPER_TOOL:?Set GNN_PAPER_TOOL to core scripts/research_paper.py}" "$@" --repo "$PWD" ;;
  *) echo "usage: ./run.sh [check|paper-check|paper]" >&2; exit 2 ;;
esac
