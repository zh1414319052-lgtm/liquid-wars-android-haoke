# SPDX-License-Identifier: GPL-3.0-or-later
"""A compact, human-readable companion to the calibrated camera pairs."""
from pathlib import Path
import sys,json
def table(source):
 data=json.loads(Path(source).read_text())
 assert data['verdict']=='PASS' and not data['warnings']
 text=['|区域|Blender RGB|MuMu RGB|亮度|饱和度|','|---|---|---|---|---|']
 for row in data['regions']:
  name=row['region'].split()[0].split('/')[0]
  a,b=row['ref'],row['cur']
  rgb=lambda value:' / '.join(str(value[c])for c in 'rgb')
  values=[name,rgb(a),rgb(b),f"{a['luma']} → {b['luma']}",f"{a['sat']} → {b['sat']}"]
  text.append('|'+'|'.join(values)+'|')
 return '\n'.join(text)
if __name__=='__main__':
 for arg in sys.argv[1:]:
  print(table(arg))
