"""Standard-library SVG XML and key integrity check; not a sanitizer or visual review."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
result=[]
for arg in sys.argv[1:]:
    p=Path(arg);root=ET.parse(p).getroot()
    if root.tag.rsplit('}',1)[-1]!='svg': raise ValueError('SVG root required')
    keys=[e.attrib['data-key'] for e in root.iter() if 'data-key' in e.attrib]
    if len(keys)!=len(set(keys)): raise ValueError('Duplicate per-diagram selection key: '+str(p))
    result.append({'file':p.name,'xml':True,'keys':len(keys)})
print(json.dumps(result,ensure_ascii=False))

