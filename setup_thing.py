"""Install in the extracted folder. Never install packages into system Python."""
from pathlib import Path
import subprocess as sp,sys,os,shutil,hashlib
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
win=sys.platform=='win32'
def shortcut():
    if win:
        ps="""$ErrorActionPreference='Stop'
$ws=New-Object -ComObject WScript.Shell
$dest=Join-Path ([Environment]::GetFolderPath('Desktop')) 'THING Studio.lnk'
$l=$ws.CreateShortcut($dest)
$l.TargetPath=(Join-Path $pwd '.venv\\Scripts\\pythonw.exe')
$l.Arguments='desktop.py'
$l.WorkingDirectory=$pwd.Path
$l.IconLocation=(Join-Path $pwd 'thing.ico')
$l.Save()"""
        sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],check=True)
    else:
        folder=Path.home()/'Desktop'
        if shutil.which('xdg-user-dir'):
            loc=sp.check_output(['xdg-user-dir','DESKTOP'],text=True).strip()
            if loc:folder=Path(loc)
        def quote(p):
            x=str(p).replace('%','%%').replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace(chr(96),'\\'+chr(96))
            return '"'+x+'"'
        for target in [folder,Path.home()/'.local/share/applications']:
            target.mkdir(parents=True,exist_ok=True)
            file=target/'THING-Studio.desktop'
            file.write_text('[Desktop Entry]\nVersion=1.0\nName=THING Studio\nType=Application\nTerminal=false\nIcon='+str(ROOT/'thing.png')+'\nExec='+quote(ROOT/'.venv/bin/python')+' '+quote(ROOT/'desktop.py')+'\nCategories=Utility;\n',encoding='utf8')
            file.chmod(0o755)
def run():
    if sys.version_info<(3,10):raise RuntimeError('Use Python 3.10 or later')
    py=ROOT/('.venv/Scripts/python.exe' if win else '.venv/bin/python')
    if not py.exists():sp.run([sys.executable,'-m','venv','.venv'],check=True)
    stamp=ROOT/'.venv/thing-version'
    digest=hashlib.sha256(Path('requirements.txt').read_bytes()).hexdigest()
    if not stamp.exists() or stamp.read_text()!=digest:
        sp.run([str(py),'-m','pip','install','-r','requirements.txt'],check=True)
        sp.run([str(py),'-c','import desktop,esptool,serial,pygame,soundfile'],check=True)
        stamp.write_text(digest)
    if '--diagnose' in sys.argv:
        sp.run([str(py),'-m','unittest','-v'],check=True)
        return
    if '--install' in sys.argv:shortcut()
    sp.Popen([str(py.with_name('pythonw.exe') if win else py),'desktop.py']+(['--studio'] if '--studio' in sys.argv else []),start_new_session=not win)
if __name__=='__main__':run()
