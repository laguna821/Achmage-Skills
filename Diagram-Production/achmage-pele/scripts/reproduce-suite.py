"""Stage this fixture outside the installed package before invoking its writers."""
import argparse,json,shutil,subprocess,sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--workspace',type=Path,required=True)
    p.add_argument('--mode',choices=['cached','recompute','numeric','web','author'],default='cached')
    p.add_argument('--pele-module',type=Path)
    p.add_argument('--font',type=Path)
    p.add_argument('--rscript')
    a=p.parse_args();package=Path(__file__).resolve().parent.parent
    destination=a.workspace.resolve()
    if destination==package or package in destination.parents:p.error('Workspace must be outside the installed skill')
    if destination.exists() and any(destination.iterdir()):p.error('Use a new empty workspace; no existing results are overwritten')
    if a.mode in ('web','author') and not (a.pele_module and a.pele_module.is_file()):p.error('--pele-module must name the supplied Pele1.6.0 ESM')
    if a.mode=='web' and not (a.font and a.font.is_file()):p.error('--font must name a licensed PretendardVariable.woff2')
    node=shutil.which('node')
    if a.mode in ('web','author','recompute') and not node:p.error('Node.js is required')
    source=package/'examples/social-science-suite'
    shutil.copytree(source,destination,ignore=shutil.ignore_patterns('__pycache__','tools','.venv'),dirs_exist_ok=True)
    def run(*args):subprocess.run(list(map(str,args)),cwd=destination,check=True)
    if a.mode=='recompute':run(sys.executable,'analyse.py');run(node or 'node','enrich.mjs')
    if a.mode=='numeric':run(sys.executable,'verify-analysis.py',*(['--rscript',a.rscript] if a.rscript else []))
    else:run(sys.executable,'verify-analysis.py','--contract-only')
    if a.mode in ('web','author'):
        run(node,'figures.mjs',a.pele_module.resolve())
        if a.mode=='web':run(node,'build-site.mjs',a.pele_module.resolve(),a.font.resolve())
        run(node,'build-deck.mjs');run(node,'verify-product.mjs')
    (destination/'reproduction.json').write_text(json.dumps({'mode':a.mode,'writes':'Staged workspace only','sourceSkill':'0.8.0-review','numericReference':a.mode=='numeric','presentationHTML':'Requires upper pinned Presentation workflow'},indent=2)+'\n',encoding='utf-8')
    if a.mode=='web':
        run(node,'--input-type=module','-e',"import {writeValidation} from './validation-page.mjs';await writeValidation(process.cwd(),process.cwd()+'/output')")
    print(json.dumps({'workspace':str(destination),'mode':a.mode}))
if __name__=='__main__':main()
