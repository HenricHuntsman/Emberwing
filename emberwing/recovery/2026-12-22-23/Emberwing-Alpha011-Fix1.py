#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Local Alpha011 Fix1 build and review for the Emberwing Alpha010 Fedora checkout."""
import argparse, configparser, datetime, difflib, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path as P

BR='browser/branding/unofficial/locales/en-US/'
L='browser/locales/en-US/browser/'
APP='browser/base/content/overrides/app-license.html'
THEME='browser/themes/addons/alpenglow/manifest.json'
T='toolkit/locales/en-US/toolkit/'
EDITS={
 L+'appExtensionFields.ftl':[('extension-firefox-alpenglow-name=Firefox Alpenglow','extension-firefox-alpenglow-name=Emberwing Alpenglow')],
 L+'policies/policies-descriptions.ftl':[('Disable the Firefox Screenshots feature.','Disable the Screenshots feature.')],
 L+'profile/default-bookmarks.ftl':[('default-bookmarks-firefox-heading = Mozilla Firefox','default-bookmarks-firefox-heading = Upstream browser resources'),('default-bookmarks-firefox-about = About Us','default-bookmarks-firefox-about = About Mozilla')],
 T+'branding/brandings.ftl':[(f'{key} = Firefox {name}',f'{key} = Emberwing {name}') for key,name in [('-firefox-home-brand-name','Home'),('-firefoxview-brand-name','View'),('-firefoxlabs-brand-name','Labs')]],
 T+'firefoxlabs/features.ftl':[('word counter. For your privacy, Mozilla can’t access your widgets.<br/>','word counter.<br/>')],
 T+'neterror/certError.ftl':[('cert-error-mitm-mozilla = { -brand-short-name } is backed by the non-profit Mozilla, which administers a completely open certificate authority (CA) store.','cert-error-mitm-mozilla = { -brand-short-name } uses a certificate authority (CA) store maintained by Mozilla.')],
 'browser/app/distribution/distribution.ini':[('Emberwing Alpha010 (independent development build)','Emberwing Alpha011 (independent development build)')],
 APP:[('Emberwing Alpha010 is an independent','Emberwing Alpha011 is an independent')]}
FILES=list(EDITS)
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def fix(f,s):
    if f.endswith('policies-descriptions.ftl'):
        key='policy-DisableFirefoxScreenshots'
        rx=re.compile(r'^(?P<head>[ \t]*'+key+r'[ \t]*=[ \t]*)(?P<value>[^\r\n]*)(?P<cr>\r?)$',re.M)
        entries=list(rx.finditer(s))
        if len(entries)!=1:
            print('REVIEW: leaving Screenshots policy untouched. Matching entries:',len(entries))
            return s
        m=entries[0]
        value=' '.join(m['value'].split())
        old,new=EDITS[f][0]
        if value not in (old,new,'Disable the Emberwing Screenshots feature.'):
            print('REVIEW: preserving custom Screenshots policy:',repr(m['value'][:180]))
            return s
        return s[:m.start('value')]+new+s[m.end('value'):]
    if f.endswith('certError.ftl'):
        s=s.replace('the {onnection is considered unsafe.', 'the connection is considered unsafe.')
        require('{onnection' not in s,'Unexpected certificate message in source. Check line 13 before editing.')
    for old,new in EDITS[f]:
        if s.count(new)==1 and old not in s:continue
        if s.count(old)!=1 or new in s:
            lines=[v[:300] for v in s.splitlines() if old.split(' = ')[0][:18] in v or new[:18] in v]
            raise RuntimeError(f'{f}: expected one match for {old[:60]!r}, found {s.count(old)} old and {s.count(new)} new. Related lines: {lines[:3]!r}')
        s=s.replace(old,new)
    return s
def plan(root):
    out={}
    for f in FILES:
        p=root/f
        require(p.resolve()==p,'Refusing symlink '+f)
        old=p.read_bytes().decode()
        new=fix(f,old)
        if old!=new:out[f]=(old,new)
    return out
def save(p,b):
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:
        t.write(b)
    shutil.copymode(p,t.name);os.replace(t.name,p)
def apply(root,out,work):
    manifest={}
    for f,(old,new) in work.items():
        p=out/'before'/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(old.encode())
        manifest[f]=[sha(old.encode()),sha(new.encode())]
    (out/'restore.json').write_text(json.dumps(manifest,indent=2))
    for f,(old,new) in work.items():
        require((root/f).read_bytes()==old.encode(),'Concurrent edit '+f)
        save(root/f,new.encode())
def restore(root,out):
    changes=[]
    for f,(before,after) in json.loads((out/'restore.json').read_text()).items():
        require(f in FILES and (root/f).resolve()==root/f,'Path mismatch')
        b=(out/'before'/f).read_bytes()
        current=sha((root/f).read_bytes())
        require(sha(b)==before and current in (before,after),'Preserving newer edits in '+f)
        if current==after:changes.append((root/f,b))
    for p,b in changes: save(p,b)
import time, threading, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from statistics import median
home=P.home()
reports=home/'DragonHub/Emberwing/Reports'
def capture(*cmd):
    return subprocess.check_output(cmd,text=True,timeout=20,stderr=subprocess.DEVNULL).strip()
def identity(binary):
    cfg=configparser.RawConfigParser()
    cfg.read(binary.parent/'application.ini')
    require(cfg.get('App','Name').lower()=='emberwing' and cfg.get('App','Vendor')=='DragonHub','Unexpected application.ini')
    require((binary.parent/'libxul.so').stat().st_size>0,'Missing libxul')
    v=capture(binary,'--version')
    require('Emberwing' in v,'Unexpected executable')
    print(v)
    return v
def menu(binary,out):
    data=P(os.environ.get('XDG_DATA_HOME') or home/'.local/share')
    apps=data/'applications'
    prof=data/'emberwing-alpha/profile'
    icon=binary.parent/'browser/chrome/icons/default/default128.png'
    require(data.is_absolute() and not re.search(r'[%\\`"$\r\n\t]',str(prof)+str(binary)),'Unsupported desktop path')
    apps.mkdir(parents=True,exist_ok=True)
    prof.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(not prof.is_symlink(),'Redirected menu profile')
    dest=apps/'io.github.henrichuntsman.Emberwing.desktop'
    entry=f"""[Desktop Entry]
Type=Application
Name=Emberwing
GenericName=Web Browser
Comment=DragonHub Emberwing development browser
Exec="{binary}" -profile "{prof}" %u
Icon={icon if icon.is_file() else 'web-browser'}
Terminal=false
Categories=Network;WebBrowser;
Keywords=Web;Internet;DragonHub;
X-Emberwing-Managed=true
"""
    require(not dest.is_symlink(),'Refusing linked desktop entry')
    if dest.exists():
        require('X-Emberwing-Managed=true' in dest.read_text(),'Preserving existing '+str(dest))
        shutil.copy2(dest,out/'previous.desktop')
    with tempfile.TemporaryDirectory(dir=apps) as tmp:
        f=P(tmp)/dest.name
        f.write_text(entry)
        if shutil.which('desktop-file-validate'):subprocess.run(['desktop-file-validate',f],check=True)
        os.replace(f,dest)
    if shutil.which('update-desktop-database'):subprocess.run(['update-desktop-database',apps])
    print('Applications → Emberwing',dest)
def review(root,out):
    hits=[]
    for folder in (root/L,root/BR,root/'toolkit/locales/en-US/toolkit',root/'browser/app/distribution'):
        for f in sorted(folder.rglob('*')):
            if f.suffix not in ('.ini','.ftl','.properties','.dtd'):continue
            for n,line in enumerate(f.read_text(errors='replace').splitlines(),1):
                if not line.lstrip().startswith(('#','//')) and re.search(r'\b(Firefox|Nightly|Mozilla|mozilla-official)\b',line):
                    hits.append(f'{f.relative_to(root)}\t{n}\t{line.strip()}')
    (out/'review.tsv').write_text('file\tline\ttext\n'+'\n'.join(hits))
    print(len(hits),'source references for review, including legitimate upstream credits.')
def brand(root,out,binary):
    conf=root/'emberwing/linux.mozconfig'
    require('--with-branding=browser/branding/unofficial' in conf.read_text(),'Wrong branding directory')
    for name in ('brand.ftl','brand.properties'):
        require('Emberwing' in (root/BR/name).read_text(),'Unexpected brand file')
    work=plan(root)
    patch=out/'changes.patch'
    with patch.open('w') as fd:
        for f,(a,b) in work.items():
            for line in difflib.unified_diff(a.splitlines(True),b.splitlines(True),'a/'+f,'b/'+f):
                fd.write(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n')
    if work:subprocess.run(['git','apply','--check',patch],cwd=root,check=True)
    env=dict(os.environ,MOZCONFIG=str(conf));env.pop('MOZ_OBJDIR',None)
    info=subprocess.check_output(['./mach','environment','--format','json'],env=env,cwd=root,text=True)
    require(P(json.loads(info)['topobjdir']).resolve()==root/'obj-emberwing','Unexpected build directory')
    print('Source edits:',list(work),'Backup and build log:',out,flush=True)
    if work:apply(root,out,work)
    review(root,out)
    with (out/'build.log').open('w') as log:
        with subprocess.Popen(['nice','-n','10','./mach','build','-j2'],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace') as proc:
            for line in proc.stdout:
                log.write(line);print(line,end='',flush=True)
            require(proc.wait()==0,'Build failed. See build.log. Backups retained.')
    require(not plan(root),'Pending source changes')
    verify_resources(binary.parent,out)
    print('Check About, welcome screen, theme and about:license visually. See review.tsv.')

def verify_resources(dist,out):
    checks={P(f).name:[b for a,b in pairs] for f,pairs in EDITS.items() if not f.endswith(('distribution.ini','.html'))}
    checks['license.html']=['Emberwing Alpha011']
    records=[]
    def check(name,data):
        if name.endswith('license.html') and not name.endswith('/browser/license.html'):return
        targets=checks[P(name).name]
        ok=all(t.encode() in data for t in targets)
        if name.endswith('policies-descriptions.ftl'):
            ok=bool(re.search(rb'(?m)^[ \t]*policy-DisableFirefoxScreenshots[ \t]*=[ \t]*Disable the Screenshots feature\.[ \t]*\r?$',data))
        records.append([name,'matched' if ok else 'review'])
    for f in dist.rglob('*'):
        if f.name in checks and f.is_file():check(str(f.relative_to(dist)),f.read_bytes())
        if f.name=='omni.ja':
            try:
                with zipfile.ZipFile(f) as z:
                    for n in z.namelist():
                        if P(n).name in checks:check(str(f.relative_to(dist))+'/'+n,z.read(n))
            except (OSError,zipfile.BadZipFile,NotImplementedError):records.append([str(f),'unreadable archive'])
    missing=sorted(set(checks)-{P(n).name for n,r in records if r=='matched'})
    (out/'resources.json').write_text(json.dumps(dict(unconfirmed=missing,resources=records),indent=2))
    print('Unconfirmed built resources:',missing,'See resources.json for details.')
PAGE="""<!doctype html><meta charset=utf-8><title>Workload INDEX</title>
<style>body{background:#102637;color:#fff;font:18px sans-serif;margin:30px}canvas{width:800px;height:450px}p{max-width:700px}</style>
<h1>Emberwing · Firefox / INDEX</h1><main></main>
<script>
let i=INDEX, main=document.querySelector('main'), frames=0;
if(i===1) main.innerHTML='<p>Local reading test. Browser engines render the same document with identical layout and fonts.</p>'.repeat(1400);
if(i===2) main.innerHTML='<table>'+Array.from({length:1000},(_,j)=>'<tr><td>Record '+j+'</td><td>'+j*j+'</td><td>Melbourne</td></tr>').join('')+'</table>';
if(i===3) main.innerHTML='<svg width="900" height="500">'+Array.from({length:3000},(_,j)=>'<circle cx="'+j%900+'" cy="'+(j*31)%500+'" r="4" fill="#e87742"/>').join('')+'</svg>';
if(i===4) main.innerHTML=Array.from({length:1000},(_,j)=>'<article><b>Message '+j+'</b><p>Test thread with a code example <code>let result = '+j+';</code></p></article>').join('');
if(i===5){
 main.innerHTML='<p>Keep this tab visible during sampling.</p><canvas width="800" height="450"></canvas>';
 const g=document.querySelector('canvas').getContext('webgl2');
 if(!g) throw Error('WebGL2 unavailable');
 function draw(t){
 if(g.isContextLost())return;
 g.disable(g.SCISSOR_TEST);g.clearColor(.06,.15,.22,1);g.clear(g.COLOR_BUFFER_BIT);
 g.enable(g.SCISSOR_TEST);
 for(let j=0;j<80;j++){let h=200+Math.floor(160*Math.sin(j*.15+t*.002));g.scissor(j*10,0,8,h);g.clearColor(.98,.35+j/200,.25,1);g.clear(g.COLOR_BUFFER_BIT)}
 frames++;requestAnimationFrame(draw)}
 requestAnimationFrame(draw);
}
function ready(){fetch('ping/'+i+'/'+Number(!document.hidden)+'/'+frames+'/'+innerWidth+'/'+innerHeight+'/'+devicePixelRatio,{cache:'no-store'}).catch(()=>{})}
ready();setInterval(ready,1000);
</script>"""
def server():
    token='/'+secrets.token_hex(16)+'/'
    state={}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            if not self.path.startswith(token):return self.send_error(404)
            path=self.path[len(token):]
            if re.fullmatch('[1-5]',path):
                data=PAGE.replace('INDEX',path).encode()
                self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
                self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store')
                self.end_headers();self.wfile.write(data)
            elif re.fullmatch(r'ping/[1-5]/[01]/\d+/\d+/\d+/[\d.]+',path):
                _,n,visible,count,w,h,dpr=path.split('/')
                state[int(n)]=(time.monotonic(),int(visible),int(count),(w,h,dpr))
                self.send_response(204);self.end_headers()
            else:self.send_error(404)
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    return srv,state,[f'http://127.0.0.1:{srv.server_port}{token}{i}' for i in range(1,6)]
def tree(pid):
    children={}
    for d in P('/proc').iterdir():
        if not d.name.isdigit():continue
        try:
            if d.stat().st_uid!=os.getuid():continue
            parent=int((d/'stat').read_text().rsplit(')',1)[1].split()[1])
            children.setdefault(parent,[]).append(int(d.name))
        except (OSError,IndexError,ValueError):pass
    ids={pid};todo=[pid]
    while todo:
        for child in children.get(todo.pop(),[]):
            if child not in ids:ids.add(child);todo.append(child)
    return ids
def parse_gpu(table,pmon,ids):
    rows=re.findall(r'^\|\s*0\s+\S+\s+\S+\s+(\d+)\s+[CG+]+\s+.*?\s+(\d+)MiB\s*\|',table,re.M)
    mem=[int(m) for p,m in rows if int(p) in ids]
    sm=[]
    for row in pmon.splitlines():
        a=row.split()
        if len(a)>3 and a[0]=='0' and a[1].isdigit() and int(a[1]) in ids:sm.append(a[3])
    return (sum(mem) if mem else None,sum(map(int,sm)) if sm and all(x.isdigit() for x in sm) else None)
def sample(pid):
    ids=tree(pid);pss=0;miss=0;rss=0;rss_ok=True
    for p in ids:
        try:rss+=int(re.search(r'^VmRSS:\s+(\d+)',P(f'/proc/{p}/status').read_text(),re.M)[1])
        except (OSError,TypeError):rss_ok=False
        try:pss+=int(re.search(r'^Pss:\s+(\d+)',P(f'/proc/{p}/smaps_rollup').read_text(),re.M)[1])
        except (OSError,TypeError):miss+=1
    def gpu(*args):
        try:return capture('nvidia-smi',*args)
        except (OSError,subprocess.SubprocessError):return ''
    mem,sm=parse_gpu(gpu(),gpu('pmon','-i','0','-s','u','-c','1'),ids)
    raw=gpu('-i','0','--query-gpu=utilization.gpu','--format=csv,noheader,nounits')
    board=int(raw) if raw.isdigit() and int(raw)<=100 else None
    return dict(GPU0_percent=board,processes=len(ids),RSS_MiB=round(rss/1024,2) if rss_ok else None,unreadable=miss,PSS_MiB=None if miss else round(pss/1024,2),VRAM_MiB=mem,SM_percent=sm)
metrics=['PSS_MiB','RSS_MiB','VRAM_MiB','SM_percent','GPU0_percent']
def ready(state):
    return all(i in state and time.monotonic()-state[i][0]<6 and state[i][1]==(i==5) for i in range(1,6)) and state[5][2]>5
def trial(binary,state,urls,out,tag):
    state.clear()
    print(tag,'— keep tab 5 visible. If necessary click the Workload 5 tab.',flush=True)
    with tempfile.TemporaryDirectory(prefix='ember-test-') as d,(out/(tag+'.log')).open('w') as log:
        prefs={'browser.shell.checkDefaultBrowser':False,'browser.aboutwelcome.enabled':False,'browser.startup.page':0,'browser.startup.homepage':'about:blank','browser.startup.homepage_override.mstone':'ignore','browser.tabs.warnOnClose':False,'browser.tabs.loadDivertedInBackground':False,'datareporting.policy.dataSubmissionEnabled':False,'browser.newtabpage.enabled':False}
        P(d,'user.js').write_text(''.join(f'user_pref("{k}", {json.dumps(v)});\n' for k,v in prefs.items()))
        proc=subprocess.Popen([binary,'-no-remote','-profile',d,'-width','1200','-height','850',*urls],stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+90
            while not ready(state):
                require(proc.poll() is None,'Test browser exited. Check '+tag+'.log')
                require(time.monotonic()<deadline,'Five tabs and foreground WebGL2 animation required. Check '+tag+'.log')
                time.sleep(.5)
            size=state[5][3]
            time.sleep(15)
            rows=[]
            for _ in range(10):
                before=state[5][2]
                t=time.monotonic()
                row=sample(proc.pid)
                time.sleep(max(0,2.1-(time.monotonic()-t)))
                require(proc.poll() is None and ready(state) and state[5][2]>before and state[5][3]==size,'Window changed, animation stalled or tab missing. Rerun without switching tabs.')
                rows.append(row)
                with (out/'samples.jsonl').open('a') as f:print(json.dumps(dict(trial=tag,viewport=size,**row)),file=f)
            stats={}
            for k in metrics:
                valid=[r[k] for r in rows if r[k] is not None]
                stats[k]=median(valid) if len(valid)>=8 else None
            print(tag,size,stats,flush=True)
            return dict(viewport=size,**stats)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(12)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
            time.sleep(3)
def bench(binary,out):
    firefox=shutil.which('firefox')
    require(firefox and not os.path.samefile(binary,firefox),'Install native Fedora Firefox first')
    versions={'Firefox':capture(firefox,'--version'),'Emberwing':identity(binary)}
    require('Firefox' in versions['Firefox'],'Expected native Firefox')
    print(versions,flush=True)
    srv,state,urls=server()
    runs={'Emberwing':[],'Firefox':[]}
    try:
        for n,name in enumerate(['Emberwing','Firefox','Firefox','Emberwing'],1):
            runs[name].append(trial(binary if name=='Emberwing' else firefox,state,urls,out,str(n)+'-'+name))
            (out/'runs.json').write_text(json.dumps(dict(versions=versions,runs=runs),indent=2))
    finally:srv.shutdown();srv.server_close()
    require(len({r['viewport'] for group in runs.values() for r in group})==1,'Different viewport sizes. No comparison.')
    lines=['Five local tabs • median of two run medians per browser','Metric          Emberwing     Firefox    Emberwing minus Firefox']
    for k in metrics:
        a,b=([r[k] for r in runs[name]] for name in ('Emberwing','Firefox'))
        if None in a+b:lines.append(k+' unavailable (incomplete readings)');continue
        x,y=median(a),median(b)
        delta=f'{x-y:+.2f} pp' if k.endswith('_percent') else f'{x-y:+.2f} MiB'+(f' ({100*(x-y)/y:+.1f}%)' if y else '')
        lines.append(f'{k:14} {x:10.2f} {y:11.2f}    {delta}')
    lines+=['Prefer PSS. Summed RSS double-counts shared memory. VRAM is NVIDIA GPU 0 per-process memory.','GPU0_percent includes desktop and other processes. SM is summed NVIDIA per-process compute/graphics activity, not total GPU load. Missing metrics are unknown.']
    print('\n'.join(lines));(out/'comparison.txt').write_text('\n'.join(lines)+'\n')
def main():
    a=argparse.ArgumentParser(description='Emberwing Alpha011 • user menu, source branding and five-tab Fedora comparison')
    a.add_argument('mode',choices=['all','menu','brand','bench','restore','audit'])
    a.add_argument('--src',type=P,default=home/'Downloads/emberwing-copy')
    a.add_argument('--report',type=P)
    args=a.parse_args();root=args.src.resolve()
    require(os.geteuid()!=0,'Use your regular Fedora account')
    if args.mode=='restore':
        require(args.report,'Pass --report with the original build report directory')
        restore(root,args.report.resolve());print('Source restored. Rebuild with ./mach build -j2 using emberwing/linux.mozconfig.');return
    out=reports/datetime.datetime.now().strftime('Alpha011-Fix1-%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True,mode=0o700);print('Report:',out,flush=True)
    binary=root/'obj-emberwing/dist/bin/emberwing'
    if args.mode=='audit':review(root,out);return
    identity(binary)
    if args.mode=='menu':menu(binary,out)
    if args.mode=='all':
        entry=P(os.getenv('XDG_DATA_HOME') or home/'.local/share')/'applications/io.github.henrichuntsman.Emberwing.desktop'
        if not entry.exists():menu(binary,out)
        text=entry.read_text()
        require('Exec="'+str(binary)+'" ' in text,'Unexpected launcher path. Review '+str(entry))
        if shutil.which('desktop-file-validate'):subprocess.run(['desktop-file-validate',entry],check=True)
        icon=next((v[5:] for v in text.splitlines() if v.startswith('Icon=')),'')
        print('Menu target verified. Icon:',icon,'file exists:',P(icon).is_file())
    if args.mode in ('all','brand'):
        for proc in P('/proc').glob('[0-9]*/exe'):
            try:running=proc.samefile(binary)
            except OSError:continue
            require(not running,'Close Emberwing normally before rebuilding and rerun.')
        brand(root,out,binary)
    if args.mode in ('all','bench'):bench(binary,out)
if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,subprocess.SubprocessError,ValueError,configparser.Error) as e:sys.exit('Stopped: '+str(e))
