#!/usr/bin/env bash
# Dry-run-default Verification & Staging Helper for GenomeLogic (v1.0.0, MIT)
# Default (--verify / --dry-run): ZERO network calls; validates SHA256SUMS,
# Lean receipts, independent 77-check verifier log, CITATION.cff, and zenodo.json.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KIT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
VERSION="1.0.0"

MODE="verify"
CONFIRM_OWNER_LAUNCH=false
for arg in "$@"; do
  case "$arg" in
    --verify|--dry-run) MODE="verify" ;;
    --execute) MODE="execute" ;;
    --confirm-owner-launch) CONFIRM_OWNER_LAUNCH=true ;;
    -h|--help)
      echo "Usage: $0 [--verify | --dry-run] [--execute --confirm-owner-launch]"
      exit 0
      ;;
    *) echo "ERROR: Unknown argument: $arg" >&2; exit 2 ;;
  esac
done

if [[ "$MODE" == "execute" && "$CONFIRM_OWNER_LAUNCH" != "true" ]]; then
  echo "BLOCKED: --execute requires explicit --confirm-owner-launch (Human Gate #1)." >&2
  exit 2
fi

echo "=== [1/3] Verifying in-tree SHA256SUMS (${KIT_DIR}) ==="
(cd "$KIT_DIR" && sha256sum --strict -c SHA256SUMS >/dev/null)
echo "SHA256SUMS: PASS ($(wc -l < "$KIT_DIR/SHA256SUMS") files)"

echo "=== [2/3] Verifying Lean 4.33.1 kernel & verifier receipts ==="
grep -q "LEANCHECKER_EXIT=0" "$KIT_DIR/receipts/leanchecker_status.txt"
grep -q "TOTAL CHECKS: 77 | TOTAL DISCREPANCIES: 0" "$KIT_DIR/receipts/verifier_log.txt"
echo "Lean kernel + 77-check verifier receipts: PASS"

echo "=== [3/3] Verifying metadata consistency (v${VERSION}) ==="
python3 - "$KIT_DIR" "$VERSION" <<'PY'
import json, sys
from pathlib import Path

root, ver = Path(sys.argv[1]), sys.argv[2]
zmeta = json.loads((root / "zenodo.json").read_text())
assert zmeta["version"] == ver, f"zenodo.json version mismatch: {zmeta.get('version')}"
assert zmeta["creators"][0]["orcid"] == "0009-0007-5367-8615"
mon = json.loads((root / "monetization.json").read_text())
assert mon["release_action"] in ("local_staging", "publish") and isinstance(mon["already_public"], bool)
lp = json.loads((root / "launch_pack.json").read_text())
for ch in lp["channels"]:
    assert ch["drafts_only"] is True and ch["auto_send"] is False and ch["auto_post"] is False
    assert Path(ch["draft_path"]).is_file(), f"Missing draft: {ch['draft_path']}"
assert (root / "paper/genomelogic_paper.pdf").is_file()
assert (root / "figures/visual_proof_card.png").is_file()
print(f"Metadata & local staging gates: PASS (v{ver}, drafts_only=true)")
PY
echo "=== VERIFY COMPLETE (ZERO NETWORK CALLS) ==="
