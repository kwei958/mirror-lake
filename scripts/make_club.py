"""Soulful jazz-house, 120 BPM, 300 bars = 10:00. Every pitched sound is a recording of a real instrument.
Needs numpy, scipy, ffmpeg and local copies of the sample sets named in README (paths below).
usage: python3 -I make_club.py out.wav [bars_from bars_to]"""
import sys,glob,re,subprocess,os,random
import numpy as np
from scipy.signal import fftconvolve,butter,sosfilt,sosfiltfilt
SR=44100; BPM=120; BEAT=60/BPM; S16=BEAT/4; BAR=4*BEAT; NB=300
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
SW=.17
def T(bar,st):   # position in swung sixteenths
    w=int(np.floor(st)); fr=st-w; sw=SW if w%2 else 0; return bar*BAR+(st+sw*(1-fr))*S16
# ---------- drums
D={}
def rr(k): return random.choice(D[k])
def loadd():
    def g(p,mx=1.5): return [rd(f,mx=mx) for f in sorted(glob.glob(p))]
    t=np.arange(int(.34*SR))/SR; ph=2*np.pi*np.cumsum(47+88*np.exp(-t/.028))/SR
    body=(np.sin(ph)*np.exp(-t/.15)*np.minimum(1,(.34-t)/.06)).astype(np.float32)[:,None].repeat(2,1)
    ac=nrm(g(V+'mid/kick/*snoff*vl3_rr1*',.5)[0]); ha=nrm(rd(SS+'bd_haus.flac',mx=.5)); k=np.zeros_like(body)
    k+=body*.95; m=min(len(k),len(ha)); k[:m]+=filt(ha,2,[150,5000],'band')[:m]*.30; m=min(len(k),len(ac)); k[:m]+=filt(env(ac.copy(),.0005,.1),2,300,'high')[:m]*.35
    D['kick']=[nrm(np.tanh(k*1.15),.95)]
    sn=[nrm(x) for x in g(V+'mid/snare/*_center_vl1[2-5]*',.6)[:4]]; rm=[nrm(x) for x in g(V+'room/snare/*_center_vl1[2-5]*',.6)[:4]]; sp=[nrm(rd(SS+f,mx=.5)) for f in('perc_snap.flac','perc_snap2.flac')]
    cl=[]
    for i in range(4):   # several hands: snaps smeared a few ms, over a soft snare
        y=np.zeros((int(.45*SR),2),np.float32)
        for q in range(6):
            s=sp[(i+q)%2]; o=int((q*.0045+rng.uniform(0,.003))*SR); r=rng.uniform(.86,1.1); idx=np.arange(0,int((len(s)-1)/r))*r; s2=s[idx.astype(int)]; pn=rng.uniform(-.5,.5); e=min(len(s2),len(y)-o); y[o:o+e]+=s2[:e]*np.array([1-pn,1+pn],np.float32)*.3
        for s,gg in ((sn[i],.5),(rm[i],.35)): e=min(len(s),len(y)); y[:e]+=s[:e]*gg
        y=filt(y,2,190,'high'); cl.append(nrm(env(y,.0005,.18)))
    D['clap']=cl
    def many(name,p,mx,rel): D[name]=[nrm(env(x,.0005,rel)) for x in g(p,mx)]
    many('hhc',V+'oh/hh/*closed_vl2*',.16,.06); many('hho',V+'oh/hh/*open_vl2*',.34,.12); many('hhh',V+'oh/hh/*half_vl2*',.25,.1)
    many('rim',V+'mid/snare/*crossstick_vl[6-9]*',.3,.1); 
    if not D['rim']: many('rim',V+'mid/snare/*crossstick*',.3,.1)
    many('ride',V+'oh/ride/*ride_ride_vl2*',1.4,.5); many('crash',V+'oh/crash/*vl2*',3.5,1.5)
    if not D['crash']: many('crash',V+'oh/crash/*',3.5,1.5)
    many('shD',V+'perc/close/shaker/*D_rr*',.2,.05); many('shU',V+'perc/close/shaker/*U_rr*',.2,.05); many('tam',V+'perc/close/tambourine/*Shake*',.25,.08)
    ls=sorted(glob.glob(V+'perc/close/conga/*')); op=[f for f in ls if re.search('Hit[A-Z]*1?_71|HitN_41|HitN_71',f)]; tp=[f for f in ls if 'Tap' in f or 'Mute' in f or 'Slap' in f]
    D['coO']=[nrm(env(rd(f,mx=.5),.0005,.2)) for f in (op or ls)[:8]]; D['coT']=[nrm(env(rd(f,mx=.25),.0005,.1)) for f in (tp or ls)[:8]]
    many('tum',V+'perc/close/tumba/*HitN_41*',.6,.25)
    if not D['tum']: many('tum',V+'perc/close/tumba/*HitN*',.6,.25)
    many('sn',V+'mid/snare/*_center_vl[5-9]*',.35,.12); many('tri',V+'perc/close/triangle/*Hit_v1*',1.2,.6); many('tomL',V+'mid/ltom/*vl2*',.7,.3); many('tomH',V+'mid/htom/*vl2*',.6,.3)
    print({k:len(v) for k,v in D.items()},flush=True); assert all(D.values())
def hit(k,bar,st,g,pan=0.,b='drums',j=.0025): put(b,T(bar,st)+random.gauss(0,j),rr(k),g*random.uniform(.9,1.08),pan)
def drums(bar,F,fill):
    if 'k' in F:
        for s in (0,4,8,12):
            if fill and s==12: continue
            put('kick',T(bar,s),rr('kick'),.80)
        if bar%4==3 and not fill and 'c' in F: put('kick',T(bar,15),rr('kick'),.30)
    if 'c' in F:
        for s in (4,12): hit('clap',bar,s,.42,j=.001)
    if 'r' in F:
        for s in ((3,6,11) if bar%2==0 else (3,10,14)): hit('rim',bar,s,.17,-.25)
    if 'h' in F:
        for s in (2,6,10,14): hit('hho' if not(s==14 and bar%4==1) else 'hhh',bar,s,.23,.12,j=.0015)
        for s in range(16):
            if s%4!=2 and random.random()<.72: hit('hhc',bar,s,(.10 if s%2==0 else .065),.12)
    if 's' in F:
        for s in range(16): hit('shD' if s%2==0 else 'shU',bar,s,(.17 if s%4==2 else .10 if s%2==0 else .075),-.4)
    if 't' in F:
        for s in (2,6,10,14): hit('tam',bar,s,.10,.42)
    if 'd' in F:
        for s in (0,2,4,6,7,8,10,12,14,15) : hit('ride',bar,s,(.15 if s%4==2 else .085 if s%2==0 else .05),.3)
    if 'o' in F:
        pat=[(2,'coT',.12),(3,'coO',.21),(6,'coO',.24),(7,'coT',.1),(10,'coT',.13),(11,'tum',.21),(14,'coO',.24),(15,'coO',.17)] if bar%2==0 else [(1,'coT',.09),(3,'coO',.22),(6,'tum',.22),(9,'coT',.1),(11,'coO',.2),(12,'coT',.1),(14,'tum',.24)]
        for s,k,g in pat: hit(k,bar,s,g,.35 if k!='tum' else .15,'perc')
    if 'g' in F:
        for s in (7,9,15):
            if random.random()<.6: hit('sn',bar,s,.09,-.05)
    if fill:
        f=random.choice([[(10,'sn',.2),(11,'sn',.14),(12,'sn',.28),(13,'tomH',.2),(14,'tomH',.26),(15,'tomL',.3)],[(12,'sn',.25),(13.5,'sn',.2),(14,'sn',.28),(15,'sn',.32)],[(8,'coO',.25),(9,'coO',.2),(10,'tum',.27),(12,'coO',.28),(13,'coT',.15),(14,'tum',.3),(15,'coO',.25)]])
        for s,k,g in f: hit(k,bar,s,g,random.uniform(-.2,.2))
# ---------- harmony (Eb major / C minor)
CH={'Fm9':(29,[56,60,63,67],[5,7,8,10,0,2,3]),'Bb13':(34,[56,60,62,67],[10,0,2,3,5,7,8]),'Ebmaj9':(39,[55,58,62,65],[3,5,7,8,10,0,2]),'Cm9':(36,[55,58,62,63],[0,2,3,5,7,9,10]),
 'G7a':(31,[53,59,63,70],[7,8,10,11,3,5]),'Abmaj9':(32,[55,60,63,70],[8,10,0,2,3,5,7]),'Bbm9':(34,[56,61,65,72],[10,0,1,3,5,7,8]),'Eb13':(39,[55,61,65,72],[3,5,7,8,10,0,1]),
 'Gm7':(31,[53,58,62,69],[7,9,10,0,2,3,5]),'C7b9':(36,[52,58,61,67],[0,1,4,5,7,8,10]),'Bbsus':(34,[56,60,63,67],[10,0,2,3,5,7,8]),'Dbmaj9':(37,[56,60,63,65],[1,3,5,7,8,10,0]),'Dm7b5':(38,[53,56,60,67],[2,3,5,7,8,10,0])}
TONES={k:sorted({(p)%12 for p in v[1]}|{v[0]%12}) for k,v in CH.items()}
PR={'A':['Fm9','Bb13','Ebmaj9','Cm9','Fm9','Bb13','Ebmaj9','G7a'],'B':['Abmaj9','G7a','Cm9',('Bbm9','Eb13'),'Abmaj9','G7a','Cm9','Cm9'],'C':['Abmaj9','Bbsus','Gm7','C7b9','Fm9',('Dm7b5','G7a'),'Cm9','Bbsus'],'E':['Abmaj9','Bbsus','Cm9','Cm9']}
def chord(pr,i,half=0):
    c=PR[pr][i%len(PR[pr])]; return c if isinstance(c,str) else c[half]
def bassline(bar,pr,i,style):
    r=CH[chord(pr,i)][0]; r2=CH[chord(pr,i,1)][0]; nx=CH[chord(pr,i+1)][0]; q=TONES[chord(pr,i)]
    fif=r+7 if (r+7)%12 in q else r+(3 if (r+3)%12 in q else 4); up=r+12; ap=nx+random.choice([-1,1,2 if (nx+2)%12 in (0,2,3,5,7,8,10) else -2])
    if r2!=r: pat=[(0,r,3),(3,r,1.4),(6,up,1.6),(8,r2,2.6),(11,r2,1.5),(14,ap,1.8)]
    elif style==0: pat=[(0,r,5),(8,r,3),(14,fif,1.8)]
    else: pat=[[(0,r,2.6),(3,r,1.3),(6,up,1.6),(8,fif,1.5),(10,r,2.5),(14,ap,1.8)],[(0,r,3.4),(6,r,1.4),(7,up,1.4),(10,fif,1.8),(13,r,.9),(14,ap,1.8)],[(0,r,2.6),(3,up,1.2),(4,fif,1.6),(7,r,2.4),(11,up,1.3),(14,ap,1.8)]][(i//2+bar//16)%3]
    for s,p,d in pat:
        y=env(pitched('bass',p,int((d*S16+.03)*SR)),.002,.045); put('bass',T(bar,s)+random.gauss(.003,.003),y,(.95 if s in(0,8) else .78)*random.uniform(.92,1.05))
COMP=[[(0,2.4),(3,1.5),(6,4.5),(11,2.8)],[(3,3),(6,2),(10,3.5),(14,1.6)],[(0,3),(3,2),(7,5),(14,1.6)],[(2,1.5),(6,2),(8,1),(11,4)]]
def keys(bar,pr,i,inst,style,g,b='keys',oct=0):
    if style=='pad': pat=[(0,15.5)] if isinstance(PR[pr][i%len(PR[pr])],str) else [(0,7.7),(8,7.7)]
    elif style=='off': pat=[(2,1.7),(6,1.7),(10,1.7),(14,1.5)]
    else: pat=COMP[(i//2*2+bar//8)%4] if i%2==0 else COMP[(i//2*2+1+bar//8)%4]
    for s,d in pat:
        v=CH[chord(pr,i,1 if s>=8 else 0)][1]
        for n,p in enumerate(v):
            y=env(pitched(inst,p+oct,int((d*S16+.12)*SR)),.002,.12); put(b,T(bar,s)+n*random.uniform(0,.004)+random.gauss(.002,.003),y,g*random.uniform(.82,1.1)*(1.08 if n==3 else .95),(p-62)/40)
def strings(bar,pr,i,g):
    c=chord(pr,i); parts=[(0,2,c)] if isinstance(PR[pr][i%len(PR[pr])],str) else [(0,1,PR[pr][i%len(PR[pr])][0]),(1,1,PR[pr][i%len(PR[pr])][1])]
    for o,d,c in parts:
        r,v,_=CH[c]; r=r+12 if r<36 else r
        for p,pn,gg in [(r+12 if r<41 else r,.35,.8),(v[1],.2,.75),(v[2],-.1,.8),(v[3],-.25,.9),(v[1]+12 if v[1]+12<80 else v[1],-.4,.75)]:
            y=env(pitched('str',p,int((d+.35)*SR)),.22,.40); put('str',bar*BAR+o-.05,y,g*gg,pn)
# ---------- melodies: (beats, pitch)
def P(s):
    o=[]; k=dict(C=0,Db=1,D=2,Eb=3,E=4,F=5,Gb=6,G=7,Ab=8,A=9,Bb=10,B=11)
    for w in s.replace('|',' ').split(): a,d=w.split(':'); o.append((None if a=='r' else k[a[:-1]]+12*(int(a[-1])+1),float(d)))
    return o
TA=P('r:.5 C5:.5 Eb5:.5 G5:1 F5:.5 Eb5:1 | D5:1.5 C5:.5 Bb4:1 r:1 | r:.5 Bb4:.5 D5:.5 F5:1 Eb5:.5 D5:1 | C5:1 Bb4:.5 G4:1.5 r:1 | r:.5 C5:.5 Eb5:.5 G5:1 Ab5:.5 G5:1 | F5:1.5 Eb5:.5 D5:1 r:1 | r:.5 Bb4:.5 C5:.5 Eb5:1 D5:.5 Bb4:1 | Ab4:.5 B4:.5 Eb5:1 B4:1 r:1')
TA2=P('r:.5 G5:.5 F5:.5 Eb5:1 C5:.5 Eb5:1 | D5:2 r:.5 Bb4:.5 C5:.5 D5:.5 | F5:1.5 D5:.5 Bb4:1 r:1 | Eb5:.5 D5:.5 C5:.5 G4:1.5 r:1 | r:.5 C5:.5 Eb5:.5 G5:1 Ab5:.5 G5:.5 F5:.5 | D5:1 F5:.5 Ab4:.5 C5:1 Bb4:1 | G4:1 Bb4:.5 Eb5:1.5 r:1 | r:.5 B4:.5 Eb5:.5 F5:.5 B4:1 r:1')
TB=P('Eb5:2 C5:.5 Eb5:.5 G5:1 | F5:1.5 Eb5:.5 B4:2 | C5:1.5 D5:.5 Eb5:1 G5:1 | F5:2 Db5:1 F5:1 | C5:.5 Eb5:.5 G5:2 F5:.5 Eb5:.5 | Eb5:1 B4:.5 F5:1.5 Eb5:1 | C5:3 r:1 | r:.5 G4:.5 Bb4:.5 C5:.5 Eb5:.5 D5:.5 C5:1')
TC=P('C5:3 Bb4:.5 C5:.5 | D5:3 r:1 | Bb4:1.5 D5:.5 F5:2 | E5:1.5 G5:.5 Db5:2 | C5:3 Eb5:1 | D5:1 F5:1 B4:2 | Eb5:3 D5:.5 C5:.5 | Bb4:3 r:1')
for m in(TA,TA2,TB,TC): assert abs(sum(d for _,d in m)-32)<1e-6,sum(d for _,d in m)
def wind(inst,seq,bar,g,b,pan=0.,tr=0,harm=0,pr=None):
    pos=0.; prev=None
    for k,(p,d) in enumerate(seq):
        if p is not None:
            p+=tr
            if harm:   # diatonic third below, from the scale of the chord underneath
                br=int(pos//4); sc=set(CH[chord(pr,br,1 if pos%4>=2 else 0)][2]); q=p; c=0
                while c<harm: q-=1; c+= (q%12 in sc)
                p=q
            nxt=seq[k+1][0] if k+1<len(seq) else None; leg=nxt is not None; st=(pos%4)*4; long=d>=1
            n=int((d*BEAT*(1.0 if leg else .92)+(.05 if leg else .10))*SR)
            tongue=prev is None or random.random()<.3
            y=expr(inst,p,n,scoop=(-.55 if long and tongue else -.2 if tongue else (-.12)),vib=.16 if long else 0,skip=0 if tongue else 1800)
            e=(.55+.45*np.minimum(1,np.arange(len(y))/SR/.12)) if long else np.ones(len(y)); 
            if d>=1.5: e=e*(1-.25*np.arange(len(y))/len(y))
            env(y,.008 if tongue else .025,.05 if leg else .10); put(b,T(bar+int(pos//4),st)+random.gauss(.006,.006),y*e[:,None].astype(np.float32),g*random.uniform(.9,1.05)*(1 if long else .86),pan)
        prev=p; pos+=d
RHY=[[.5,.5,.5,.5,.5,.5,1],[1,.5,.5,1.5,.5],[.5,1,.5,1,1],[.5,.5,1,.5,.5,1],[1.5,.5,1,1],[.25,.25,.5,.5,.5,1,1],[.5,.5,.5,1.5,1]]
def solo(pr,bars,lo,hi,dens=1.):
    """phrases of two bars: walk the chord scale, land on chord tones, answer with space, sometimes echo the last idea"""
    out=[]; p=(lo+hi)//2; last=None; dr=1
    for i in range(0,bars,2):
        echo=last is not None and random.random()<.35; ry=last if echo else (random.choice(RHY),random.choice(RHY[1:5])); last=ry
        for h,r in enumerate(ry):
            pos=0.
            for k,d in enumerate(r):
                c=chord(pr,i+h,1 if pos>=2 else 0); sc=[x for x in range(lo,hi+1) if x%12 in CH[c][2]]; tn=[x for x in sc if x%12 in TONES[c]]; final=h==1 and k==len(r)-1
                if (h==0 and k==0 and random.random()<.55) or (h==1 and k==len(r)-1): out.append((None,d)); pos+=d; continue
                if random.random()<.22 or p>=hi-3: dr=-1
                if (random.random()<.22 and p<hi-4) or p<=lo+3: dr=1
                strong=pos%1==0 and d>=.5; pool=tn if strong else sc; step=random.choice([1,1,1,2]) if not strong else 1
                cand=[x for x in pool if (x>p if dr>0 else x<p)]; cand=cand if dr>0 else cand[::-1]
                p=cand[min(step-1,len(cand)-1)] if cand else min(tn,key=lambda x:abs(x-p))
                out.append((p,d) if random.random()<dens or strong else (None,d)); pos+=d
    return out
def pluck(inst,seq,bar,g,b,pan=0.,tr=0,octv=False,rel=.12):
    pos=0.
    for p,d in seq:
        if p is not None:
            for q,gg in ([(p,1.),(p+12,.7)] if octv else [(p,1.)]):
                y=env(pitched(inst,q+tr,int((d*BEAT+rel)*SR)),.002,rel); put(b,T(bar+int(pos//4),(pos%4)*4)+random.gauss(.004,.005),y,g*gg*random.uniform(.8,1.1)*(1.05 if pos%1 else .95),pan)
        pos+=d
def gtr_skank(bar,pr,i,g):
    v=CH[chord(pr,i)][1]
    for s,d in ([(3,.7),(7,.6),(10,.7),(11,.5)] if i%2==0 else [(3,.7),(6,.6),(14,.8),(15,.5)]):
        for n,p in enumerate(v[1:]): y=env(pitched('gtr',p+12 if p<60 else p,int((d*S16+.05)*SR)),.001,.045); put('gtr',T(bar,s)+n*.004,y,g*random.uniform(.8,1.1),-.5)
def swell(bar):  # cymbal reversed into the downbeat
    x=rr('crash')[:int(2.0*SR)][::-1].copy(); x*=np.linspace(0,1,len(x))[:,None]**2; put('drums',bar*BAR-len(x)/SR,x.astype(np.float32),.22)
# ---------- arrangement: (bars, chords, drums, bass style or None, what plays)
SEC=[(16,'A','ks','-','rhpad'),(16,'A','kshcr',1,'rh'),(16,'A','kshcro',1,'rh sax:TA/TA2'),(16,'B','kshcrot',1,'rh str tpt:TB/TB2'),(16,'A','kshcrog',1,'rhoff pno'),
(8,'C','s','-','rhpad str tpt:TC'),(16,'B','kshcrotd',1,'rh str duo:TB'),(16,'A','kshcro',1,'rh skank'),(16,'A','kshcrog',1,'rh gtr'),(16,'A','kshcrod',1,'rh skank tpt:TA/TA2'),(16,'B','kshcrot',1,'pc str saxs'),
(16,'C','','x','rhpad str saxC'),(16,'B','kshcrotd',1,'rh str skank duo:TB'),(16,'A','kshcrog',1,'rh saxs'),(16,'B','kshcrod',1,'rh str tpts'),(8,'A','kshcro',1,'rh'),(16,'B','kshcrog',1,'rhoff pno'),(16,'A','kshcrotd',1,'rh skank sax:TA/TA2'),(16,'B','kshcrotd',1,'rh str skank duo:TB'),(12,'E','kso',0,'rhpad out')]
assert sum(s[0] for s in SEC)==NB
def build():
    b0=0
    for si,(n,pr,F,bs,wh) in enumerate(SEC):
        w=wh.split(); nxt=SEC[si+1][2] if si+1<len(SEC) else ''
        for i in range(n):
            bar=b0+i; F2=F
            if si==11: F2='' if i<8 else 's' if i<12 else 'sk'
            if si==19: F2='kso' if i<8 else 's' if i<10 else ''
            if si==0 and i>=8: F2='ksh'
            if si==1 and i<8: F2='kshr'
            last=i==n-1; drums(bar,F2,(last and 'k' in F2 and si not in(19,)) or (i==7 and n==16 and 'c' in F2 and random.random()<.5))
            if bs==1 or bs==0:
                if si==19 and i>=10: pass
                else: bassline(bar,pr,i,bs)
            if si==11 and 8<=i: bassline(bar,pr,i,0)
            for q in w:
                if q=='rh': keys(bar,pr,i,'rh2','c',.30)
                if q=='rhoff': keys(bar,pr,i,'rh1','off',.27)
                if q=='rhpad': 
                    keys(bar,pr,i,'rh1','pad' if si!=0 or i<8 else 'c',.32)
                if q=='pc': keys(bar,pr,i,'pno8','c',.30,'pno')
                if q=='str': strings(bar,pr,i,.30 if si!=11 else .38)
                if q=='skank': gtr_skank(bar,pr,i,.20)
        for q in w:
            if ':' in q:
                who,m=q.split(':')
                for k in range(0,n,8):
                    s={'TA':TA,'TA/TA2':[TA,TA2][(k//8)%2],'TB':TB,'TB/TB2':TB,'TC':TC}[m]
                    if who=='sax': wind('sax',s,b0+k,.62,'lead',.08)
                    if who=='tpt': wind('tpt',s,b0+k,.50,'lead',-.10,tr=0)
                    if who=='duo': wind('sax',s,b0+k,.54,'lead',.18); wind('tpt',s,b0+k,.34,'lead',-.25,harm=2,pr=pr)
            if q=='saxs': wind('sax',solo(pr,n,60,81),b0,.58,'lead',.08)
            if q=='tpts': wind('tpt',solo(pr,n,60,79,.9),b0,.48,'lead',-.1)
            if q=='saxC': wind('sax',TC,b0,.60,'lead',.08); pluck('rh2',solo(pr,8,67,86),b0+8,.42,'pno',.1)
            if q=='pno':
                s=solo(pr,n,67,89); pluck('pno11',s,b0,.55,'pno',.1); keys_l=[keys(b0+i,pr,i,'pno8','c',.15,'pno') for i in range(n) if i%2]
            if q=='gtr': pluck('gtr',solo(pr,n,60,77),b0,.42,'gtr',-.12,octv=True,rel=.08)
            if q=='out': wind('sax',P('G5:2 F5:1 Eb5:1 D5:3 r:1 Eb5:1.5 D5:.5 C5:2 G4:3 r:1'),b0,.5,'lead',.08); pluck('pno11',solo('E',4,67,84),b0+4,.42,'pno',.1)
        if b0 and 'k' in F: put('drums',b0*BAR,rr('crash'),.26,-.2)
        if b0 and si in(3,6,9,12,14,18): swell(b0)
        b0+=n
def master(out,a,z):
    x0=int(a*BAR*SR); x1=min(L,int(z*BAR*SR)) if z<NB else L; X={k:v[x0:x1] for k,v in B.items()}; n=x1-x0
    # pump: everything tonal leans back a little on each kick
    kt=np.abs(X['kick']).max(1) if 'kick' in X else np.zeros(n); duck=np.ones(n,np.float32); e=np.concatenate([np.ones(int(.004*SR)),]); on=np.where((kt[1:]>.02)&(kt[:-1]<=.02))[0]; last=-SR
    w=int(.26*SR); cur=(np.linspace(0,1,w)**1.6).astype(np.float32)
    for i in on:
        if i-last<.2*SR: continue
        last=i; m=min(w,n-i); g=np.clip(kt[i:i+400].max()/.76,0,1) if m>400 else 1; duck[i:i+m]=np.minimum(duck[i:i+m],1-g*(1-cur[:m]))
    duck=sosfiltfilt(bw(1,60,'low'),duck).astype(np.float32)[:,None]
    def dk(x,amt): return x*(1-amt*(1-duck))
    def G(k): return X.get(k,np.zeros((n,2),np.float32))
    t=np.arange(n)/SR
    bass=filt(G('bass'),2,38,'high'); bass=filt(np.tanh(bass*2.2)/2.2,2,2600,'low'); mono=bass.mean(1,keepdims=True); bass=dk(np.repeat(mono,2,1),.55)
    trem=np.stack([1+.13*np.sin(2*np.pi*t*2),1-.13*np.sin(2*np.pi*t*2)],1).astype(np.float32)
    ky=dk(filt(G('keys'),2,150,'high')*trem,.40); pn=dk(filt(G('pno'),2,170,'high'),.22); st=dk(filt(filt(G('str'),2,180,'high'),1,6500,'low'),.42); gt=dk(filt(filt(G('gtr'),2,200,'high'),1,5200,'low'),.25)
    ld=filt(filt(G('lead'),2,190,'high'),1,6800,'low'); dr=filt(G('drums'),1,170,'high'); dr=filt(dr,1,13500,'low'); pc=filt(G('perc'),2,110,'high'); kk=G('kick')
    if a==0:  # the opening comes up out of a low-pass, like doors opening
        m=int(16*BAR*SR); m=min(m,n)
        lo=filt(ky[:m],2,700,'low'); r=np.linspace(0,1,m)[:,None].astype(np.float32)**1.5; ky[:m]=lo*(1-r)+ky[:m]*r
    def rev(x,sec,pre,lo,hi,seed):
        q=np.random.default_rng(seed); m=int(sec*1.6*SR); tt=np.arange(m)/SR; ir=q.standard_normal((m,2)).astype(np.float32)*np.exp(-6.9*tt/sec)[:,None]*np.minimum(1,tt/.012)[:,None]; ir=sosfilt(bw(2,[lo,hi],'band'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0)); ir=np.concatenate([np.zeros((int(pre*SR),2)),ir]); 
        return np.stack([fftconvolve(x[:,c].astype(np.float32),ir[:,c].astype(np.float32))[:n] for c in(0,1)],1).astype(np.float32)
    d=int(.75*BEAT*SR); dl=np.zeros((n,2),np.float32); src=filt((ld+.5*gt+.35*pn).mean(1,keepdims=True),2,[350,3200],'band')[:,0]; g=.34
    for r in range(1,5): dl[d*r:,(r%2)]+=src[:n-d*r]*g; g*=.5
    plate=rev(ld*.34+pn*.22+ky*.13+st*.30+gt*.14+dl*.35,2.1,.022,280,6500,1); room=rev(dr*.22+pc*.32+ky*.10+gt*.1+ld*.06,.55,.006,300,8500,2)
    mix=kk*.66+bass*1.55+dr*1.30+pc*1.25+ky*1.45+pn*1.10+st*1.15+gt*1.0+ld*1.18+dl*.45+dk(plate,.30)*1.3+room*1.1
    for k,v in dict(kick=kk*.66,bass=bass*1.55,drums=dr*1.3,perc=pc*1.25,keys=ky*1.45,pno=pn*1.1,str=st*1.15,gtr=gt,lead=ld*1.18,plate=plate*1.3,room=room*1.1).items():
        q=v[np.abs(v).max(1)>.004]; print(k,'rms dB %.1f'%(20*np.log10(np.sqrt((q**2).mean())+1e-9) if len(q) else -99),'peak %.2f'%np.abs(v).max())
    if z>=NB: m=int(5*SR); mix[-m:]*=np.linspace(1,0,m)[:,None]**1.4
    mix=mix.astype(np.float32)
    subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','highpass=f=28,equalizer=f=320:t=q:w=0.9:g=-2,equalizer=f=1800:t=q:w=0.8:g=1.5,highshelf=f=5500:g=2.5,acompressor=threshold=-14dB:ratio=2:attack=25:release=160:knee=6:makeup=1','-c:a','pcm_f32le',out],input=mix.tobytes(),check=True)
if __name__=='__main__':
    a,z=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,NB)
    load(); loadd(); build(); print('events done',flush=True); master(sys.argv[1],a,z)
