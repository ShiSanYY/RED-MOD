"""Reuse read-only audits with all report destinations scoped to this Mod."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
MOD=Path(__file__).resolve().parents[1];ROOT=MOD.parents[1]
sys.path.insert(0,str(ROOT/'tools/maintenance'))
import offline_conflict_audit as offline
offline.OUT=MOD/'research/compatibility'
offline.main()
if '--live' in sys.argv:
    import live_conflict_audit as live
    live.STATIC_REPORT=offline.OUT/'AUDIT.json'
    live.OUT=offline.OUT/'LIVE-AUDIT.json'
    live.main()
