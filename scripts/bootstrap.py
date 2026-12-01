"""User-space Windows installer. No activation, elevation or credentials."""
from pathlib import Path
import subprocess
import sys
import venv

ROOT=Path(__file__).resolve().parents[1]
def main():
    if not (3,11) <= sys.version_info[:2] <= (3,13):
        raise RuntimeError('Install 64-bit Python 3.11, 3.12 or 3.13 from python.org, then retry.')
    import struct
    if struct.calcsize('P') != 8: raise RuntimeError('64-bit Python is required.')
    target=ROOT/'.venv'
    executable=target/'Scripts'/'python.exe'
    if not executable.exists(): venv.EnvBuilder(with_pip=True).create(target)
    subprocess.run([str(executable),'-c','import sys; assert (3,11)<=sys.version_info[:2]<=(3,13), "Unsupported existing venv; rename .venv and retry"'],check=True)
    subprocess.run([str(executable),'-m','pip','install','--disable-pip-version-check','--timeout','60','--retries','3','-c',str(ROOT/'requirements-tested.txt'),'-e',str(ROOT)+'[desktop,test]'],check=True)
    subprocess.run([str(executable),'-m','pip','check'],check=True)
    subprocess.run([str(executable),str(ROOT/'scripts'/'validate_install.py')],check=True,cwd=ROOT)
    print('\nInstallation verified. Double-click Launch-RangeForge.bat.')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'\nRangeForge installation failed: {exc}\nCheck internet access and Python. Your data has not been deleted.',file=sys.stderr)
        sys.exit(1)
