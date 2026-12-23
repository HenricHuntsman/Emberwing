#!/usr/bin/env python3
"""Fedora Emberwing diagnostic. Default only reports. --menu creates a separate development shortcut."""
from pathlib import Path
import argparse,configparser,datetime,os,re,shutil,subprocess,sys,tempfile,hashlib
P=Path
home=P.home()
apps=P(os.getenv('XDG_DATA_HOME') or home/'.local/share')/'applications'
def info(p):
    if p.is_symlink() and not p.exists(): return 'BROKEN LINK'
    if not p.exists():return 'MISSING'
    return str(p.stat().st_size)+' bytes' if p.is_file() else 'directory'
def inspect(folder,report):
    b=folder/'emberwing'
    if not folder.is_dir():
        report(str(folder),'absent');return False
    report(str(folder))
    ok=True
    for name in ['emberwing','libxul.so','application.ini','omni.ja','browser/omni.ja','browser/chrome/icons/default/default128.png']:
        f=folder/name
        report('  ',name,info(f))
        if name in ('emberwing','libxul.so','application.ini') and (not f.is_file() or not f.stat().st_size):ok=False
    if not ok or not os.access(b,os.X_OK):return False
    c=configparser.RawConfigParser(strict=False)
    try:
        c.read(folder/'application.ini')
        name=c.get('App','Name');vendor=c.get('App','Vendor');version=c.get('App','Version')
        report('  Identity',name,vendor,version,'BuildID',c.get('App','BuildID',fallback='unknown'))
        if (name,vendor)!=('Emberwing','DragonHub') or not version:return False
        with b.open('rb') as h:
            if h.read(4)!=b'\x7fELF':return False
        for q in ['/bin/sleep',shutil.which('firefox')]:
            if q and P(q).is_file() and P(q).stat().st_size==b.stat().st_size and hashlib.sha256(P(q).read_bytes()).digest()==hashlib.sha256(b.read_bytes()).digest():
                report('  Rejecting identical file to',q);return False
        r=subprocess.run([str(b),'--version'],capture_output=True,text=True,timeout=20)
        report('  --version exit',r.returncode,(r.stdout+r.stderr).strip()[:500])
        return r.returncode==0 and 'Emberwing' in r.stdout and version in r.stdout
    except (OSError,configparser.Error,subprocess.TimeoutExpired,ValueError) as e:
        report('  Error',e);return False
def menu(folder):
    profile=home/'.local/share/emberwing-dev/isolated-profile'
    b=folder/'emberwing'
    if not apps.is_absolute() or re.search(r'[%"\\`$\r\n\t]',str(b)+str(profile)):sys.exit('Unsupported path')
    profile.mkdir(parents=True,exist_ok=True,mode=0o700)
    if profile.resolve()!=profile:sys.exit('Refusing redirected profile')
    apps.mkdir(parents=True,exist_ok=True)
    dest=apps/'io.github.henrichuntsman.EmberwingDev.desktop'
    icon=folder/'browser/chrome/icons/default/default128.png'
    entry=f'''[Desktop Entry]
Type=Application
Name=Emberwing (Development)
Exec="{b}" -no-remote -profile "{profile}"
Icon={icon if icon.is_file() else 'web-browser'}
Terminal=false
Categories=Network;WebBrowser;
'''
    if dest.is_file() and dest.read_text()==entry:print('Shortcut already present');return
    with tempfile.TemporaryDirectory(dir=apps) as tmp:
        p=P(tmp)/dest.name;p.write_text(entry);p.chmod(0o644)
        if shutil.which('desktop-file-validate'):subprocess.run(['desktop-file-validate',str(p)],check=True)
        if os.path.lexists(dest):sys.exit('Existing shortcut retained. Review '+str(dest))
        os.link(p,dest)
    print('Created',dest,'\nLaunch Emberwing (Development) from Applications. This uses a separate profile and depends on the build cache.')
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--menu',action='store_true')
    a.add_argument('--src',type=P,default=home/'.cache/emberwing/52613fc1b920')
    args=a.parse_args()
    if os.geteuid()==0:sys.exit('Use your regular user account.')
    src=args.src.resolve();obj=src/'obj-emberwing';dev=obj/'dist/bin'
    folder=home/'DragonHub/Emberwing/Reports';folder.mkdir(parents=True,exist_ok=True)
    path=folder/datetime.datetime.now().strftime('Check-%Y%m%d-%H%M%S-%f.txt')
    with path.open('x') as f:
        def report(*x):print(*x);print(*x,file=f)
        report('Source',src)
        for p in [src/'mach',src/'emberwing/linux.mozconfig',obj/'licenses.json',src/'obj-x86_64-pc-linux-gnu',home/'.local/bin/emberwing']:
            report(p,info(p))
        for p in apps.glob('*.desktop'):
            if 'emberwing' in p.name.lower():
                report(p,info(p))
                if p.is_file():
                    for l in p.read_text(errors='replace').splitlines():
                        if l.startswith(('Exec=','Hidden=','NoDisplay=','TryExec=')):report(l)
        ok=inspect(dev,report)
        report('Development identity/version check', 'OK' if ok else 'FAILED')
        for p in [obj/'dist/emberwing',home/'.local/opt/emberwing/current']:
            report('Staged or installed copy',p)
            if p.is_dir():inspect(p,report)
            else:report(info(p))
        report('Resource note: unpacked development builds may lack omni.ja archives. A missing installer or menu entry is separate from compilation.')
        for pat in ('Alpha009-*/build.log','Alpha009-*/summary.json','run-*.log'):
            logs=sorted(folder.glob(pat),key=lambda p:p.stat().st_mtime)
            if logs:
                p=logs[-1];report('Latest',p)
                with p.open('rb') as h:
                    h.seek(max(0,p.stat().st_size-65536));lines=h.read().decode(errors='replace').splitlines()
                for l in ([l for l in lines if re.search(r'error:|failed|not found|No such file',l,re.I)][-5:]+lines[-5:]):report(l[:350])
        report('Running browser executables')
        for d in P('/proc').iterdir():
            if not d.name.isdecimal():continue
            try:
                exe=os.readlink(d/'exe')
                if P(exe).name in ('emberwing','firefox','firefox-bin') and d.stat().st_uid==os.getuid():report(d.name,exe)
            except OSError:pass
    print('Review before sharing:',path)
    if args.menu:
        if not ok:sys.exit('No launcher created. Check missing files and version output.')
        try:
            if input('Did this exact build open a working Emberwing window? Type YES to add a separate shortcut: ').strip()=='YES':menu(dev)
        except EOFError:pass
if __name__=='__main__':main()
