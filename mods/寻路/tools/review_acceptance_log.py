"""Preserve and summarize the last completed session without touching the game."""
from pathlib import Path
import collections, hashlib, json, re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/release-0.1.1'
OUT.mkdir(exist_ok=True)
source = Path('E:/Steam/steamapps/common/Crimson Desert/bin64/XunLu-20260922-100321Z.log')
data = source.read_bytes()
(OUT / source.name).write_bytes(data)
lines = data.decode('utf8', errors='replace').splitlines()
requests = [s for s in lines if '[RouteRequest]' in s]
groups = collections.defaultdict(list)
for line in requests:
    match = re.search(r'; start=(\([^;]+\)); target=(\([^;]+\))', line)
    if match and 'reason=route_deviation;' in line:
        groups[match.groups()].append(line)
repeated = sorted(groups.items(), key=lambda pair: len(pair[1]), reverse=True)
report = {
    'status': 'release review pending live visual and module verification',
    'session_pid': 8968,
    'log': source.name,
    'log_sha256': hashlib.sha256(data).hexdigest(),
    'game_running_at_review': False,
    'assistant_observed_game_image': False,
    'current_loaded_binary_hash_verified': False,
    'user_feedback': '我看是没啥问题，如果你也觉得没问题，就可以封装正式版',
    'connector_successes': sum('[XunLuConnector] road_start=' in s for s in lines),
    'published_successes': sum('[RouteComplete] result=success; phase=primary_published;' in s for s in lines),
    'no_valid_road_suffix': sum('no_valid_road_suffix;' in s for s in lines),
    'same_rounded_position_deviation_groups': [
        {'start': key[0], 'target': key[1], 'requests': len(rows), 'first': rows[0], 'last': rows[-1]}
        for key, rows in repeated[:5]
    ],
    'initialization_and_projection_evidence': [s for s in lines if
        ('[Hooks]' in s and 'reason=runtime_hooks_ready;' in s) or
        '[WorldMapProjection]' in s or '[MinimapProjection]' in s][:12],
    'limitations': [
        'Logs demonstrate route production, not final GPU appearance or exact loaded ASI SHA256.',
        'Repeated requests at identical rounded positions require investigation; no CPU/frame-time impact measured.',
        'Disabled original world/input features may retain missing/waiting diagnostic labels; those alone are not failures.'
    ],
    'game_files_written': False,
    'process_written': False,
}
(OUT / 'LOG-REVIEW.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k not in ('initialization_and_projection_evidence','same_rounded_position_deviation_groups')}, ensure_ascii=False, indent=2))
for key, rows in repeated[:3]:
    print(key, len(rows), rows[0][:26], rows[-1][:26])
