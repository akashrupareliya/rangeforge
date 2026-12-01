from pathlib import Path
import hashlib
import json
import os
import duckdb
import pandas as pd
import numpy as np
from . import METHODOLOGY
from .storage import write_parquet


def clean(value):
    if isinstance(value,dict): return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [clean(v) for v in value]
    if isinstance(value,(np.bool_,)): return bool(value)
    if isinstance(value,(np.integer,)): return int(value)
    if isinstance(value,(float,np.floating)): return float(value) if np.isfinite(value) else None
    if isinstance(value,(pd.Timestamp,)): return value.isoformat()
    return value


def dumps(value):
    return json.dumps(clean(value),sort_keys=True,allow_nan=False,indent=2)


def fingerprint(frames, config):
    h=hashlib.sha256((METHODOLOGY+dumps(config)).encode())
    for source in sorted(Path(__file__).parent.glob('*.py')):
        h.update(source.name.encode())
        h.update(source.read_bytes().replace(b'\r\n',b'\n'))
    for key,frame in sorted(frames.items()):
        h.update(key.encode())
        h.update(frame.to_csv(index=False,float_format='%.17g').encode())
    return h.hexdigest()


class Vault:
    def __init__(self, root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.db=duckdb.connect(str(self.root/'history.duckdb'))
        self.db.execute('CREATE TABLE IF NOT EXISTS experiments (hash VARCHAR PRIMARY KEY, report VARCHAR)')

    def get(self,key):
        row=self.db.execute('SELECT report FROM experiments WHERE hash=?',[key]).fetchone()
        if row:
            folder=self.root/key
            try:
                manifest=json.loads((folder/'artifacts.json').read_text())
                for name,digest in manifest.items():
                    if Path(name).name!=name or hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:
                        return None
            except (OSError,ValueError):
                return None
        return json.loads(row[0]) if row else None

    def save(self,key,report,tables):
        folder=self.root/key
        folder.mkdir(exist_ok=True)
        for name,table in tables.items():
            temp=folder/(name+'.tmp.parquet')
            write_parquet(table,temp)
            os.replace(temp,folder/(name+'.parquet'))
        text=dumps(report)
        temp=folder/'report.tmp'
        temp.write_text(text,encoding='utf-8')
        os.replace(temp,folder/'report.json')
        manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.suffix=='.parquet' or p.name=='report.json'}
        temp=folder/'artifacts.tmp'
        temp.write_text(dumps(manifest),encoding='utf-8')
        os.replace(temp,folder/'artifacts.json')
        self.db.execute('INSERT OR REPLACE INTO experiments VALUES (?,?)',[key,text])

    def close(self): self.db.close()


def merge_incremental(existing, incoming, key):
    """New data wins on overlap, retaining history. Revalidate after merge."""
    existing=existing.copy();incoming=incoming.copy()
    for frame in [existing,incoming]:
        frame[key]=pd.to_datetime(frame[key],utc=True) if key=='timestamp' else pd.to_datetime(frame[key]).dt.strftime('%Y-%m-%d')
        if frame[key].duplicated().any():
            raise ValueError('Duplicate observations within an incremental input')
    return pd.concat([existing,incoming]).drop_duplicates(key,keep='last').sort_values(key).reset_index(drop=True)
