"""Bounded artifact checks. Does not claim browser, accessibility or host E2E success."""
import hashlib
import json
import re
import argparse
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET

RECIPE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description='이식 레시피의 별도 출력만 정적으로 검사합니다.')
parser.add_argument('--out', required=True, type=Path)
parser.add_argument('--baseline', type=Path, help='선택: 보존된 원본 산출물과 동등성·보존 상태를 대조합니다.')
args = parser.parse_args()
ROOT = args.out.resolve()
if ROOT == RECIPE or RECIPE in ROOT.parents or ROOT in RECIPE.parents:
    raise ValueError('검사 결과도 레시피 원본과 분리된 --out 아래에 기록해야 합니다.')
if any((parent/'SKILL.md').exists() for parent in (ROOT,*ROOT.parents)):
    raise ValueError('스킬 설치 폴더에는 검사 결과를 쓰지 않습니다.')
DATA = json.loads((ROOT / 'evidence.json').read_text(encoding='utf-8'))
NS = {'s':'http://www.w3.org/2000/svg'}
checks = []

def ok(name, **facts):
    checks.append({'check':name, 'status':'passed', **facts})

assert DATA == json.loads((RECIPE/'evidence.json').read_text(encoding='utf-8'))
for file in ('claim-wide.pele','claim-narrow.pele','assets/evidence-explorer.js','assets/evidence-explorer.css'):
    assert (ROOT/file).read_bytes() == (RECIPE/file).read_bytes(), f'copied source changed: {file}'
assert not list(RECIPE.rglob('*.woff2')), 'font binaries must be supplied by the caller, not packaged in the recipe'
ok('원자료·Pele·호스트 원문 보존 및 레시피의 폰트 바이너리 미포함')

for mode in ('wide','narrow'):
    file = ROOT / 'svg' / f'claim-{mode}.svg'
    svg = ET.fromstring(file.read_text(encoding='utf-8'))
    nodes = [el for el in svg.iter() if 'pele-node' in el.attrib.get('class','').split()]
    edges = [el for el in svg.iter() if 'pele-edge' in el.attrib.get('class','').split()]
    assert {el.attrib['data-id'] for el in nodes} == {'participation','trust'}
    assert len(edges) == 1
    assert edges[0].attrib['data-id'] == 'L_participation_trust_0'
    assert not any('marker-end' in el.attrib or 'marker-start' in el.attrib for el in svg.iter())
    assert svg.attrib['role'] == 'img'
    ids = {el.attrib['id'] for el in svg.iter() if 'id' in el.attrib}
    assert set(svg.attrib['aria-labelledby'].split()) <= ids
    assert svg.find('s:title',NS) is not None and svg.find('s:desc',NS) is not None
    ok('XML, 노드와 방향 없는 연결', file=str(file.relative_to(ROOT)), nodes=2, edges=1, viewBox=svg.attrib['viewBox'])

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.methods = []
        self.triggers = []
        self.refs = []
        self.fallback_open = False
    def handle_starttag(self,tag,attrs):
        keys = [key for key,_ in attrs]
        assert len(keys) == len(set(keys)), f'duplicate attributes: {tag} {attrs}'
        a = dict(attrs)
        if 'id' in a: self.ids.append(a['id'])
        if 'data-method-id' in a: self.methods.append(a['data-method-id'])
        if 'data-evidence' in a: self.triggers.append(a['data-evidence'])
        if tag == 'details' and a.get('class') == 'methods': self.fallback_open = 'open' in a
        for attribute in ('src','href'):
            ref = a.get(attribute)
            if ref: self.refs.append(ref)

for name in ('index.html','sidebar.html'):
    text = (ROOT/name).read_text(encoding='utf-8')
    page = Page()
    page.feed(text)
    assert len(page.ids) == len(set(page.ids)), f'duplicate IDs in {name}'
    assert set(page.methods) == set(page.triggers) == {'study-a','study-b','interview-theme'}
    assert page.fallback_open
    for ref in page.refs:
        if ref.startswith('#'): assert ref[1:] in page.ids, f'broken anchor: {ref}'
        else:
            assert '://' not in ref and not ref.startswith('//'), f'network reference: {ref}'
            assert (ROOT/ref).is_file(), f'missing local file: {ref}'
    for markup in re.findall(r'<svg\b.*?</svg>',text,flags=re.S): ET.fromstring(markup)
    for s in DATA['studies']:
        article = re.search(r'<article\b[^>]*data-study-id="'+s['id']+r'"[^>]*>(.*?)</article>',text,re.S).group(1)
        assert f'n={s["n"]}' in article
        assert f'{s["metric"]} = {s["estimate"]:.2f}' in article
        assert f'[{s["ci"][0]:.2f}, {s["ci"][1]:.2f}]' in article
        assert s['adjustment'] in article
    assert DATA['interview']['quote'] in text
    ok('HTML attributes・unique IDs・exact data・no-JS method targets・local references',file=name,methods=page.methods)

markdown = (ROOT/'note.md').read_text(encoding='utf-8')
for s in DATA['studies']:
    assert f'n={s["n"]}' in markdown
    assert f'{s["metric"]}={s["estimate"]:.2f}' in markdown
    assert f'[{s["ci"][0]:.2f}, {s["ci"][1]:.2f}]' in markdown
    assert f'id="{s["id"]}-methods"' in markdown
assert DATA['interview']['quote'] in markdown
ok('Markdown retains estimates・conditions・qualitative theme・methods')

if args.baseline:
    baseline = args.baseline.resolve()
    equivalent = ('evidence.json','claim-wide.pele','claim-narrow.pele','assets/evidence-explorer.js','assets/evidence-explorer.css','svg/claim-wide.svg','svg/claim-narrow.svg','index.html','sidebar.html','embed-host.html','note.md','assets/Pretendard400.woff2','assets/Pretendard700.woff2')
    for file in equivalent:
        assert (ROOT/file).read_bytes() == (baseline/file).read_bytes(), f'portable output differs from original: {file}'
    ok('원래 전달물과 바이트 일치', files=list(equivalent), count=len(equivalent))
    original_hashes = json.loads((RECIPE/'original-hashes.json').read_text(encoding='utf-8-sig'))
    for entry in original_hashes:
        actual = hashlib.sha256((baseline/entry['file']).read_bytes()).hexdigest()
        assert actual == entry['sha256'], f'original changed: {entry["file"]}'
    ok('원본 산출물 보존', files=len(original_hashes))

report = {
    'checks':checks,
    'notExecuted':['실제 브라우저 화면','키보드·포인터 입력','초점·스크롤 복귀 실측','스크린리더','실제 모바일 기기','실제 Markdown/Obsidian 호스트'],
    'scope':'정적 구조·대응·수치·XML 검사만 수행했다. 화면이나 E2E 통과를 뜻하지 않는다.',
    'sha256':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ('index.html','sidebar.html','assets/evidence-explorer.js','assets/evidence-explorer.css','note.md')}
}
(ROOT/'validation').mkdir(exist_ok=True)
(ROOT/'validation'/'static-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'passed':len(checks),'failed':0,'browser':'not executed'},ensure_ascii=False))
