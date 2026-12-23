"""Compare catalog chart names with observed hashes; local CSV only."""
import csv
import json
from match_action_name_hashes import ROOT, name_hash

targets = {0x1a52a653, 0x1ed1ac18, 0x10c8718e, 0x4aa10d57}
matches = []
count = 0
with (ROOT/'research/asset_catalog.csv').open(encoding='utf-8-sig', newline='') as stream:
    for row in csv.DictReader(stream):
        path = row['path']
        if not path.startswith('actionchart/bin__/') or not path.endswith('.paac'):
            continue
        name = path[len('actionchart/bin__/'):-len('.paac')]
        count += 1
        value = name_hash(name.encode('ascii'))
        if value in targets:
            matches.append({'hash':hex(value),'name':name,'catalog_path':path})
report = {'scope':'Catalog matches, only basic_upper directly verified live',
          'charts_checked':count,'matches':matches}
(ROOT/'research/action_chart_catalog_matches.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
