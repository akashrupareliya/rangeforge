"""Deterministic portable skill archive; excludes environments, caches and market stores."""
import argparse
import hashlib
from pathlib import Path
import zipfile


def package(root,destination):
    root=Path(root).resolve();destination=Path(destination).resolve()
    if destination.is_relative_to(root):raise ValueError('Write the release archive outside the source folder')
    excluded={'.git','.venv','.venv-old','__pycache__','.pytest_cache','build','dist','work','data','vault'}
    paths=[p for p in root.rglob('*') if p.is_file() and not any(x in excluded or x.endswith('.egg-info') for x in p.relative_to(root).parts)]
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(paths):
            if p.suffix in ['.parquet','.duckdb','.pyc','.log'] or p.name.startswith('.env') or p.name=='secrets.toml':continue
            info=zipfile.ZipInfo('rangeforge/'+p.relative_to(root).as_posix(),(2026,12,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o644<<16
            z.writestr(info,p.read_bytes())
    with zipfile.ZipFile(destination) as z:
        assert z.testzip() is None
        assert 'rangeforge/SKILL.md' in z.namelist()
    digest=hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix(destination.suffix+'.sha256').write_text(digest+'  '+destination.name+'\n',encoding='utf-8')
    print(f'{destination.name}: SHA256 {digest}')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();package(a.source,a.output)
