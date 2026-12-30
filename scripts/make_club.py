"""French-touch house with a murmured English vocal, 120 BPM, 296 bars = 10:02. Every pitched sound is a recording of a real instrument.
usage: python3 -I make.py out.wav [bars_from bars_to]"""
import sys,glob,re,subprocess,os,random
import numpy as np
from scipy.signal import fftconvolve,butter,sosfilt,sosfiltfilt
SR=44100; BPM=118; BEAT=60/BPM; S16=BEAT/4; BAR=4*BEAT; NB=296
random.seed(7); rng=np.random.default_rng(7)
N='/home/user/dl/npm/'; V='/home/user/sfzinstruments/virtuosity_drums/Samples/'; O='/home/user/sgossner/vsco-2-ce/Strings/'; R='/home/user/sfzinstruments/jlearman.jrhodes3c/jRhodes3c-looped-flac-sfz/'; SS=N+'supersonic-scsynth-samples/samples/'
PC=dict(C=0,Cs=1,D=2,Ds=3,E=4,F=5,Fs=6,G=7,Gs=8,A=9,As=10,B=11)
def bw(o,f,t): return butter(o,f,t,fs=SR,output='sos')
def filt(x,o,f,t): return sosfilt(bw(o,f,t),x,axis=0).astype(np.float32)
def rd(f,trim=True,mx=None):
    r=subprocess.run(['ffmpeg','-v','error','-i',f]+(['-t',str(mx)] if mx else [])+['-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout
    x=np.frombuffer(r,np.float32).reshape(-1,2).copy()
    if trim:
        a=np.abs(x).max(1); k=int(np.argmax(a>.03*a.max())); x=x[max(0,k-44):]
    return x
def nrm(x,t=.8): return x/ max(1e-6,np.abs(x).max())*t
def rms(x): 
    s=x[2000:26000]; return np.sqrt((s**2).mean())+1e-6
# ---------- instruments
def tj(inst,mx,ref=.12):
    d={}
    for f in glob.glob(N+f'tonejs-instrument-{inst}-wav/**/*.wav',recursive=True):
        m=re.match(r'([A-G]s?)(\d)\.wav',os.path.basename(f)); k=PC[m[1]]+12*(int(m[2])+1); x=rd(f,mx=mx); d[k]=x*(ref/rms(x))
    return d
I={}
def load():
    I['sax']=tj('saxophone',5.5); I['tpt']=tj('trumpet',4.5); I['bass']=tj('bass-electric',4); I['gtr']=tj('guitar-electric',4)
    for v in (8,11):
        d=I[f'pno{v}']={}
        for f in glob.glob(N+f'_audio-samples_piano-velocity{v}/audio/*.ogg'):
            m=re.match(r'([A-G]#?)(\d)v',os.path.basename(f)); d[PC[m[1].replace('#','s')]+12*(int(m[2])+1)]=rd(f,mx=6)
        g=.10/np.median([rms(d[k]) for k in d if 50<k<80])
        for k in d: d[k]=d[k]*g
    s=open(glob.glob(R+'_jRhodes-stereo-looped.sfz')[0]).read(); lay={}
    for b in s.split('<region>')[1:]:
        q=dict(re.findall(r'(\w+)=(\S+)',b)); m=re.match(r'As_(\d+)__',q['sample']); lay.setdefault(int(m[1]),[]).append((int(q.get('lovel',1)),q['sample']))
    for nm,idx in (('rh1',1),('rh2',2)):
        d=I[nm]={}
        for k,l in lay.items(): l.sort(); d[k]=rd(R+l[min(idx,len(l)-1)][1],mx=6)
        g=.10/np.median([rms(d[k]) for k in d if 50<k<80])
        for k in d: d[k]=d[k]*g
    d=I['str']={}
    for sec,pat,lo,hi in (('Cello Section/susvib/susvib_*_v1_1.wav',r'susvib_([A-G]#?)(\d)',36,54),('Viola Section/susvib/*_v1_1.wav',r'susvib_([A-G]#?)(\d)',55,64),('Violin Section/susVib/*_v1.wav',r'susVib_([A-G]#?)(\d)',65,99)):
        for f in glob.glob(O+sec):
            m=re.search(pat,f); k=PC[m[1].replace('#','s')]+12*(int(m[2])+2)
            if lo<=k<=hi: x=rd(f,mx=7); d[k]=x*(.1/(np.sqrt((x[20000:120000]**2).mean())+1e-6))
    print({k:len(v) for k,v in I.items()},flush=True)
cache={}
def pitched(inst,p,n):
    d=I[inst]; k=min(d,key=lambda q:(abs(q-p),q)); x=d[k]
    c=(inst,p)
    if c not in cache:
        r=2**((p-k)/12)
        if r==1: y=x
        else:
            t=np.arange(int((len(x)-2)/r))*r; j=t.astype(int); f=(t-j)[:,None].astype(np.float32); y=x[j]*(1-f)+x[j+1]*f
        cache[c]=y
    return cache[c][:n].copy()
def expr(inst,p,n,scoop=0.,vib=0.,skip=0):
    """wind note with a scooped attack and late vibrato"""
    d=I[inst]; k=min(d,key=lambda q:(abs(q-p),q)); x=d[k]; t=np.arange(n)/SR
    c=scoop*np.exp(-t/.045)+vib*np.clip((t-.28)/.35,0,1)*np.sin(2*np.pi*5.1*t+rng.uniform(0,6))
    pos=skip+np.cumsum(2**((p-k+c)/12)); pos=pos[pos<len(x)-2]; j=pos.astype(int); f=(pos-j)[:,None].astype(np.float32)
    return x[j]*(1-f)+x[j+1]*f
L=int((NB*BAR+3)*SR); B={}
def bus(n):
    if n not in B: B[n]=np.zeros((L,2),np.float32)
    return B[n]
def put(b,t,y,g=1.,pan=0.):
    i=int(t*SR); 
    if i<0 or i>=L: return
    y=y[:L-i]; bus(b)[i:i+len(y)]+=y*np.array([g*min(1,1-pan),g*min(1,1+pan)],np.float32)
def env(y,a=.002,r=.05):
    n=len(y); na=min(n,int(a*SR)); nr=min(n,int(r*SR)); y[:na]*=np.linspace(0,1,na)[:,None]; y[-nr:]*=(np.cos(np.linspace(0,np.pi,nr))*.5+.5)[:,None]; return y
SW=.05
def T(bar,st):   # position in swung sixteenths
    w=int(np.floor(st)); fr=st-w; sw=SW if w%2 else 0; return bar*BAR+(st+sw*(1-fr))*S16

# ---------- drums
D={}
T9='/home/user/dl/npm/909/'
def rr(k): return random.choice(D[k])
def f9(*pat):
    fs=[f for f in glob.glob(T9+'**/*',recursive=True) if f.lower().endswith('.wav')]
    return sorted(f for f in fs if any(re.search(p,os.path.basename(f),re.I) for p in pat))
def loadd():
    def g(p,mx=1.5): return [rd(f,mx=mx) for f in sorted(glob.glob(p))]
    n=int(.42*SR); t=np.arange(n)/SR; ph=2*np.pi*np.cumsum(49+150*np.exp(-t/.016)+30*np.exp(-t/.07))/SR
    body=(np.sin(ph)*np.exp(-t/.115)*np.minimum(1,(.42-t)/.08)).astype(np.float32)[:,None].repeat(2,1)
    k=np.tanh(body*1.9)*.8
    for x,gg,lo in ((nrm(rd(SS+'bd_haus.flac',mx=.3)),.30,200),(nrm(g(V+'mid/kick/*snoff*vl3_rr1*',.3)[0]),.30,350)):
        x=filt(env(x.copy(),.0003,.1),2,lo,'high'); m=min(len(k),len(x)); k[:m]+=x[:m]*gg
    D['kick']=[nrm(np.tanh(k*1.2),.95)]
    cp=[nrm(rd(f,mx=.5)) for f in f9('clap','cp')][:3] or [nrm(rd(SS+'perc_snap.flac',mx=.4))]
    sn=[nrm(x) for x in g(V+'mid/snare/*_center_vl1[2-5]*',.5)[:4]]; cl=[]
    for i in range(4):
        y=np.zeros((int(.42*SR),2),np.float32)
        for s,gg in ((cp[i%len(cp)],.75),(sn[i%len(sn)],.38)): e=min(len(s),len(y)); y[:e]+=s[:e]*gg
        cl.append(nrm(env(filt(y,2,260,'high'),.0003,.12)))
    D['clap']=cl
    oh=[nrm(rd(f,mx=.5)) for f in f9('^HHO','open','OH')][:3]; ch=[nrm(rd(f,mx=.2)) for f in f9('^HHC','closed','CH')][:3]
    lo=[nrm(x) for x in g(V+'oh/hh/*open_vl2*',.4)]; lc=[nrm(x) for x in g(V+'oh/hh/*closed_vl2*',.16)]
    def lay(A,Bb,w,n,rel):
        o=[]
        for i in range(4):
            y=np.zeros((n,2),np.float32)
            for S_,gg in ((A,w),(Bb,1-w)):
                if S_: s=S_[i%len(S_)][:n]; y[:len(s)]+=s*gg
            o.append(nrm(env(filt(y,2,5200 if rel<.1 else 4200,'high'),.0003,rel)))
        return o
    D['hho']=lay(oh,lo,.62,int(.215*SR),.10); D['hhc']=lay(ch,lc,.55,int(.075*SR),.035)
    def many(name,p,mx,rel): D[name]=[nrm(env(x,.0005,rel)) for x in g(p,mx)]
    many('shD',V+'perc/close/shaker/*D_rr*',.16,.05); many('shU',V+'perc/close/shaker/*U_rr*',.16,.05); many('tam',V+'perc/close/tambourine/*Shake*',.2,.08)
    many('coO',V+'perc/close/conga/*HitN_51*',.4,.15); many('coT',V+'perc/close/conga/*HitHM1_1_*',.2,.08); many('tum',V+'perc/close/tumba/*HitN_41*',.5,.2)
    for k_ in ('coO','coT','tum'):
        if not D[k_]: many(k_,V+'perc/close/tumba/*',.4,.15)
    many('sn',V+'mid/snare/*_center_vl1[0-5]*',.3,.12); many('crash',V+'oh/crash/*crash_vl2*',3.5,1.5)
    print('909',len(oh),len(ch),len(cp),{k:len(v) for k,v in D.items()},flush=True); assert all(D.values())
def hit(k,bar,st,g,pan=0.,b='drums',j=.001): put(b,T(bar,st)+random.gauss(0,j),rr(k),g*random.uniform(.92,1.06),pan)
def drums(bar,F,fill):
    if 'k' in F:
        for s in (0,4,8,12):
            if fill and s==12: continue
            put('kick',T(bar,s),rr('kick'),.80)
    if 'c' in F:
        for s in (4,12): hit('clap',bar,s,.40)
        if bar%8==7 and not fill: hit('clap',bar,15,.16)
    if 'h' in F:
        for s in (2,6,10,14): hit('hho',bar,s,.36,.06)
    if 'q' in F:
        for s in range(16):
            if s%4!=2: hit('hhc',bar,s,.17 if s%4==0 else .12 if s%4==3 else .07,-.15)
    if 's' in F:
        for s in range(16): hit('shD' if s%2==0 else 'shU',bar,s,(.13 if s%4==2 else .09 if s%2==0 else .10 if s%4==3 else .05),.45)
    if 't' in F:
        for s in (4,12): hit('tam',bar,s,.16,-.4)
        for s in (2,6,7,10,14,15): hit('tam',bar,s,.07,-.4)
    if 'o' in F:
        for s,k,g in ([(3,'coO',.17),(6,'coT',.12),(7,'coO',.2),(11,'tum',.2),(14,'coO',.16)] if bar%2==0 else [(3,'coO',.17),(6,'tum',.18),(10,'coT',.12),(11,'coO',.18),(13,'coT',.1),(15,'tum',.2)]): hit(k,bar,s,g,.35,'perc')
    if fill:
        for s,g in random.choice([[(12,.2),(13,.14),(14,.24),(15,.3)],[(11,.18),(14,.26),(15,.2)],[(12,.24),(14.67,.2),(13.33,.18)]]): hit('sn',bar,s,g)
# ---------- harmony, G minor. bass root, four-note voicing
CH={'Gm9':(31,[58,62,65,69]),'Cm9':(36,[55,58,62,63]),'Ebmaj9':(39,[55,58,62,65]),'F13':(29,[57,62,63,67]),'D7a':(38,[54,60,65,70]),'Dm7':(38,[53,57,60,65]),'Fsus':(29,[55,58,60,63]),'Bbmaj9':(34,[57,60,62,65]),'Am7b5':(33,[55,60,63,67])}
PR={'A':['Gm9','Gm9','Cm9','F13'],'B':['Ebmaj9','F13','Gm9','D7a'],'C':['Ebmaj9','Dm7','Cm9','Fsus'],'D':['Cm9','F13','Bbmaj9','D7a']}
def ch(pr,i): return PR[pr][i%4]
def bassline(bar,pr,i,var=0):
    """silent on every beat, busy in between: the kick gets the beat to itself"""
    c=ch(pr,i); r,v=CH[c]; nx=CH[ch(pr,i+1)][0]; pcs={p%12 for p in v}; sev=next(r+d for d in (10,11,9) if (r+d)%12 in pcs|{0,2,5,7,9,10}); fif=r+7 if c!='Am7b5' else r+6; up=r+12
    ap=nx-2 if (nx-2)%12 in (0,2,3,5,7,9,10) else nx-1
    if var==2: pat=[(1,r,1),(2,r,1),(3,r,.9),(5,r,1),(6,r,1),(7,up,.8),(9,r,1),(10,r,1),(11,r,.9),(13,fif,1),(14,sev,1),(15,ap,.9)]
    elif i%2==0: pat=[(1,r,1.7),(3,up,.7),(6,sev,.8),(7,up,.8),(9,r,1.6),(11,fif,.8),(13,r,.7),(14,sev,.8),(15,up,.7)]
    else: pat=[(1,r,1),(2,r,.8),(3,fif,.9),(5,sev,.8),(7,r,.9),(9,r,1.6),(11,up,.8),(14,fif,.8),(15,ap,.9)]
    for s,p,d in pat:
        n=int((d*S16+.02)*SR); y=env(pitched('bass',p,n),.002,.03); t=np.arange(len(y))/SR; f=440*2**((p-69)/12); f=f if f>38 else 2*f
        sub=(np.sin(2*np.pi*f*t)+.22*np.sin(4*np.pi*f*t)).astype(np.float32)[:,None].repeat(2,1)*.20
        put('bass',T(bar,s),y*.8*random.uniform(.93,1.05)+env(sub,.004,.03),1.)
def stab(bar,pr,i,b='chop',g=1.):
    """a disco 'record' being chopped: strings, Rhodes, guitar and piano struck as one, then cut dead"""
    v=CH[ch(pr,i)][1]; pat=[(0,1.5),(3,2.6),(6,1.4),(10,2.8),(14,1.2)] if i%2==0 else [(0,1.5),(3,2.6),(7,2.2),(11,1.2),(13,2.4)]
    for s,d in pat:
        n=int(d*S16*SR); 
        for k,p in enumerate(v):
            pn=(k-1.5)*.25
            y=env(pitched('rh2',p,n),.002,.02)*.34+env(pitched('pno11',p+12 if k<2 else p,n),.002,.02)*.20
            q=pitched('str',p+12,n+4000)[4000:]; 
            if len(q)==len(y): y=y+env(q,.006,.02)*.34
            put(b,T(bar,s),y,g*random.uniform(.94,1.04),pn)
def skank(bar,pr,i,g):
    v=CH[ch(pr,i)][1]
    for s,d in [(2,.8),(3,.5),(6,1.3),(9,.5),(10,.9),(11,.5),(14,1.4)]:
        for k,p in enumerate(v[1:]): put('gtr',T(bar,s)+k*.003,env(pitched('gtr',p+12 if p<62 else p,int((d*S16+.02)*SR)),.001,.025),g*random.uniform(.8,1.1)*(1 if s in(2,6,10,14) else .55),-.55)
def pad(bar,pr,i,g,top=None):
    r,v=CH[ch(pr,i)]
    for p,pn,gg in [(r+12 if r<41 else r,.3,.8),(v[1],-.3,.8),(v[2],.25,.8),(v[3],-.45,.9),(v[2]+12,.45,.6)]: put('str',bar*BAR-.06,env(pitched('str',p,int((BAR+.35)*SR)),.20,.38),g*gg,pn)
LINE={'B':[(0,74,3),(3,77,1),(4,76.0,0),(4,75,2),(6,74,2),(8,77,3),(11,74,1),(12,72,2),(14,69,2)],'C':[(0,79,4),(4,77,3),(7,74,1),(8,75,4),(12,72,4)]}
def discostr(bar,pr,g):   # unison violins, octaves, four bars at a time
    for o,p,d in LINE[pr]:
        if d:
            for q,gg,pn in ((p,1.,-.25),(p+12 if p<76 else p-12,.55,.3)): put('str',bar*BAR+o*BEAT-.03,env(pitched('str',int(q),int((d*BEAT+.12)*SR)),.05,.12),g*gg,pn)
def rhodes(bar,pr,i,g):
    for k,p in enumerate(CH[ch(pr,i)][1]): put('keys',bar*BAR+k*.012,env(pitched('rh1',p,int(BAR*.98*SR)),.003,.25),g,(k-1.5)*.2)
# ---------- the voice
VX={}
def loadv():
    for f in glob.glob('/home/user/work/vox/*.wav'):
        x=rd(f); x=filt(x,2,130,'high'); s=np.sqrt((x**2).mean())+1e-6; VX[os.path.basename(f)[:-4]]=np.tanh(x*(.13/s)*1.3)/1.3
def pit(x,semi):
    r=2**(semi/12); t=np.arange(int((len(x)-2)/r))*r; j=t.astype(int); f=(t-j)[:,None].astype(np.float32); return x[j]*(1-f)+x[j+1]*f
def say(n,bar,st=2,g=1.,throw=False):
    x=VX[n]; put('vox',T(bar,0)+st*S16,x,g); w=VX.get(n+'w')
    if w is not None: put('voxw',T(bar,0)+st*S16+.012,w,g*.40,-.55); put('voxw',T(bar,0)+st*S16+.027,pit(w,-.12),g*.40,.55)
    if throw: put('throw',T(bar,0)+st*S16+max(0,len(x)/SR-.62),env(x[-int(.62*SR):].copy(),.03,.03),g)
def lines(ns,bar,step=2,st=2,g=1.):
    for k,n in enumerate(ns): say(n,bar+k*step,st,g,k%2==1)
def chopv(bar,kind):
    s=VX['c1']; L_=VX['c2']; m=VX['c3']
    seq={0:[(3,s,1.6),(6,s,1.6),(11,L_,3.5)],1:[(2,m,1.5),(3,m,1.),(6,m,1.8),(10,s,2),(14,s,1.8)],2:[(0,s,1),(1,s,1),(2,s,1),(3,s,2.6),(8,L_,4)]}[kind]
    for st,x,d in seq: put('vchop',T(bar,st),env(pit(x,0)[:int(d*S16*SR)].copy(),.003,.02),.8,random.uniform(-.3,.3))
def swell(bar):
    x=rr('crash')[:int(3.4*SR)][::-1].copy(); x*=np.linspace(0,1,len(x))[:,None]**2; put('fx',bar*BAR-len(x)/SR,x.astype(np.float32),.30)
def crash(bar): put('fx',bar*BAR,rr('crash'),.30,-.15)
CUT=[]   # (bar, cutoff Hz) for the filter on the chopped record
# ---------- arrangement
def build():
    b=0
    def sec(n,pr,F,bass=None,ch_=False,sk=0,pd=0,ds=0,rho=0,lead_fill=True,cut=(6000,6000)):
        nonlocal b; s0=b; CUT.append((b,cut[0])); CUT.append((b+n-.01,cut[1]))
        for i in range(n):
            bar=b+i; fl=lead_fill and i==n-1 and 'k' in F; drums(bar,F,fl)
            if bass is not None and not(fl and n>=16 and False): bassline(bar,pr,i,bass if not(bass==0 and i%16>=12) else 2)
            if ch_: stab(bar,pr,i)
            if sk: skank(bar,pr,i,sk)
            if pd: pad(bar,pr,i,pd)
            if rho: rhodes(bar,pr,i,rho)
            if ds and i%4==0: discostr(bar,pr,ds)
        if 'k' in F and s0: crash(s0)
        b+=n; return s0
    V1=['v1a','v1b','v1c','v1d']; V2=['v2a','v2b','v2c','v2d']; V3=['v3a','v3b','v3c','v3d']; H=['h1','h2','h3','h4']
    sec(8,'A','kq',ch_=True,cut=(260,520)); sec(8,'A','kqhs',ch_=True,cut=(520,1500))
    s=sec(16,'A','kchqs',0,True,cut=(1500,3200)); chopv(s+7,0); chopv(s+15,2)
    s=sec(16,'A','kchqso',0,True,cut=(1100,1700)); lines(V1,s); lines(V1[2:],s+12)
    s=sec(16,'B','kchqsot',2,True,.20,ds=.34,cut=(7000,9000)); lines(H+H,s)
    s=sec(16,'A','kchqso',0,True,.22,cut=(2600,5000)); [chopv(s+k,j) for k,j in ((3,0),(7,1),(11,0),(15,2))]
    s=sec(8,'C','',pd=.42,rho=.40); lines(['b1','b2','b3','b4'],s); s=sec(8,'C','s',ch_=True,pd=.36,rho=.34,cut=(240,3500)); lines(['b5','b6','b7'],s); say('c1',s+6,8,1,True); swell(b)
    s=sec(16,'B','kchqsot',2,True,.24,ds=.40,cut=(9000,12000)); lines(H,s+8)
    s=sec(16,'A','kchqs',0,True,cut=(900,1800)); lines(V2,s); lines(V2[2:],s+12)
    s=sec(16,'B','kchqsot',2,True,.22,ds=.36,cut=(7000,10000)); lines(H+H,s)
    s=sec(8,'A','kchqso',0); [chopv(s+k,j) for k,j in ((1,1),(3,0),(5,1),(7,2))]
    s=sec(16,'D','kchqso',0,True,.20,cut=(1800,6000)); chopv(s+7,0); chopv(s+15,1)
    s=sec(16,'D','kchqsot',2,True,.20,cut=(1500,2600)); lines(V3,s); lines(V3[2:],s+12)
    s=sec(16,'C','',pd=.42,rho=.40,ds=.30); lines(['b1','b2','b3','b4','b5','b6','b7'],s); s=sec(8,'C','ks',ch_=True,pd=.30,cut=(220,6000)); say('h1',s,2,1,True); say('h1',s+4,2,1,True); [chopv(s+k,2) for k in (6,7)]; swell(b)
    s=sec(16,'B','kchqsot',2,True,.25,ds=.42,cut=(10000,12000)); lines(H+H,s)
    s=sec(16,'A','kchqsot',0,True,.24,cut=(5000,2500)); [chopv(s+k,j) for k,j in ((3,1),(7,0),(11,1),(15,2))]
    s=sec(16,'B','kchqsot',2,True,.22,ds=.38,cut=(8000,8000)); lines(H,s); lines(V3[2:]+H[2:],s+8)
    s=sec(16,'A','kchqso',0,True,cut=(3000,700)); lines(['v1a','v2b','h1','h4'],s)
    s=sec(16,'A','kchqs',2,True,cut=(700,300)); chopv(s+7,0)
    s=sec(8,'A','kqs',ch_=True,cut=(500,250),lead_fill=False); say('h1',s+4,2,.9,True)
    print('bars',b); assert b==NB,b
def sweep(x,a):
    """low-pass whose cutoff follows CUT, by crossfading a bank of fixed filters"""
    n=len(x); bars=(np.arange(0,n,512)+a)/SR/BAR; c=np.interp(bars,[q for q,_ in CUT],np.log2([f for _,f in CUT])); fs=np.array([220,400,750,1400,2600,5000,12000.]); pos=np.interp(c,np.log2(fs),np.arange(len(fs))); pos=np.repeat(pos,512)[:n]; out=np.zeros_like(x)
    for k,f in enumerate(fs):
        w=np.clip(1-np.abs(pos-k),0,1).astype(np.float32)
        if w.any(): out+=filt(x,2,f,'low')*w[:,None]
    return out,pos
def master(out):
    n=L; G=lambda k:B.get(k,np.zeros((n,2),np.float32)); on=[]; kt=np.abs(G('kick')).max(1); c=np.where((kt[1:]>.02)&(kt[:-1]<=.02))[0]; last=-SR
    for i in c:
        if i-last>.25*SR: on.append(i); last=i
    w=int(.34*SR); shape=(np.linspace(0,1,w)**1.5).astype(np.float32); duck=np.ones(n,np.float32)
    for i in on: m=min(w,n-i); duck[i:i+m]=np.minimum(duck[i:i+m],shape[:m])
    duck=np.minimum(duck,sosfiltfilt(bw(1,70,'low'),duck)).astype(np.float32)[:,None]
    dk=lambda x,a:x*(1-a*(1-duck))
    bass=filt(G('bass'),2,34,'high').mean(1,keepdims=True).repeat(2,1); bass=dk(np.tanh(filt(bass,2,2400,'low')*2.4)/2.0,.92)
    chop,pos=sweep(filt(np.tanh(G('chop')*2.2)/1.8,2,150,'high'),0); boost=(1+.55*np.clip((3-pos)/3,0,1))[:,None].astype(np.float32); chop=dk(chop*boost,.80)
    st=dk(filt(filt(G('str'),2,190,'high'),1,9000,'low'),.50); gt=dk(filt(filt(G('gtr'),2,320,'high'),1,8000,'low'),.35); ky=dk(filt(G('keys'),2,150,'high'),.3)
    dr=filt(G('drums'),1,180,'high'); pc=filt(G('perc'),2,120,'high'); kk=G('kick'); fx=filt(G('fx'),2,300,'high'); vx=filt(G('vox'),2,170,'high'); vw=filt(G('voxw'),2,300,'high'); vc=filt(filt(G('vchop'),2,250,'high'),1,6500,'low'); th=filt(filt(G('throw'),2,350,'high'),2,3800,'low')
    def rev(x,sec,pre,lo,hi,seed):
        q=np.random.default_rng(seed); m=int(sec*1.6*SR); tt=np.arange(m)/SR; ir=q.standard_normal((m,2)).astype(np.float32)*np.exp(-6.9*tt/sec)[:,None]*np.minimum(1,tt/.01)[:,None]; ir=sosfilt(bw(2,[lo,hi],'band'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); ir=np.concatenate([np.zeros((int(pre*SR),2)),ir])
        return np.stack([fftconvolve(x[:,c].astype(np.float32),ir[:,c].astype(np.float32))[:n] for c in(0,1)],1).astype(np.float32)
    d=int(.75*BEAT*SR); dl=np.zeros((n,2),np.float32); src=(th*.9+vc*.35).mean(1); g=.55
    for r in range(1,7): dl[d*r:,(r%2)]+=src[:n-d*r]*g; g*=.62
    sl=int(.095*SR); slap=np.zeros((n,2),np.float32); slap[sl:]=vx[:-sl]*.16
    plate=rev(vx*.20+vw*.25+vc*.3+dl*.35+st*.32+ky*.28+gt*.10+chop*.07,2.3,.03,300,8000,1); room=rev(dr*.16+pc*.35,.5,.004,400,9000,2)
    ve=sosfiltfilt(bw(1,4,'low'),np.abs(vx).max(1)); vd=(1-.42*np.clip(ve/.10,0,1))[:,None].astype(np.float32)
    P=dict(kick=kk*MX['kick'],bass=bass*MX['bass'],drums=dr*MX['drums'],perc=pc*MX['perc'],chop=chop*vd*MX['chop'],keys=ky*MX['keys'],str=st*vd*MX['str'],gtr=gt*vd*MX['gtr'],vox=(vx+slap)*MX['vox'],vw=vw*MX['vw'],vchop=vc*MX['vchop'],dl=dl*MX['dl'],fx=fx*MX['fx'],plate=dk(plate,.45)*MX['plate'],room=room*MX['room'])
    for k,v in P.items(): q=v[np.abs(v).max(1)>.004]; print('%6s rms %.1f pk %.2f'%(k,20*np.log10(np.sqrt((q**2).mean())+1e-9) if len(q) else -99,np.abs(v).max()))
    mix=sum(P.values()); m=int(6*SR); mix[-m:]*=np.linspace(1,0,m)[:,None]**1.3
    subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','highpass=f=28,acompressor=threshold=-15dB:ratio=2.2:attack=18:release=130:knee=6:makeup=1','-c:a','pcm_f32le',out],input=mix.astype(np.float32).tobytes(),check=True)
MX=dict(kick=.52,bass=1.45,drums=2.0,perc=1.6,chop=2.5,keys=1.8,str=2.3,gtr=2.0,vox=1.22,vw=1.9,vchop=1.0,dl=1.6,fx=1.4,plate=2.0,room=1.6)
if __name__=='__main__': load(); loadd(); loadv(); build(); master(sys.argv[1])
