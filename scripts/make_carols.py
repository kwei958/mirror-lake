"""Four calm solo-piano carols. Samples: Salamander Grand Piano (Alexander Holm, CC BY 3.0) via the @audio-samples/piano-velocity* npm packages in ./s."""
import numpy as np, subprocess, glob, re, random
from scipy.signal import fftconvolve, butter, sosfilt
SR=44100; random.seed(11); rng=np.random.default_rng(5)
PC=dict(C=0,Cs=1,D=2,Eb=3,E=4,F=5,Fs=6,G=7,Ab=8,Gs=8,A=9,Bb=10,B=11)
QU={'':(0,4,7),'m':(0,3,7),'7':(0,4,7,10),'m7':(0,3,7,10),'m6':(0,3,7,9)}
def ch(s): r=s[:2] if s[:2] in PC else s[:1]; return PC[r],QU[s[len(r):]]
def P(s):
    o=[]
    for w in s.split(): a,d=w.split(':'); o.append((0 if a=='r' else PC[a[:-1]]+12*(int(a[-1])+1),float(d)))
    return o
S={}
def load():
    N={'C':0,'D#':3,'F#':6,'A':9}
    for v in (4,6,8):
        for f in glob.glob(f's/*velocity{v}-*/package/audio/*.ogg'):
            m=re.match(r'([A-G]#?)(\d)v',f.split('/')[-1]); 
            if not m or m[1] not in N: continue
            raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout
            x=np.frombuffer(raw,np.float32).reshape(-1,2); k=np.argmax(np.abs(x).max(1)>.004); S[(v,N[m[1]]+12*(int(m[2])+1))]=x[max(0,k-60):]
load(); KEYS={v:np.array(sorted(k for a,k in S if a==v)) for v in(4,6,8)}
def note(p,sec,vel):
    v=4 if vel<42 else 6 if vel<62 else 8; k=int(KEYS[v][np.argmin(np.abs(KEYS[v]-p))]); x=S[(v,k)]; r=2**((p-k)/12)
    n=int(min(sec+.55,len(x)/r/SR-.01)*SR); i=np.arange(n)*r; j=i.astype(int); f=(i-j)[:,None].astype(np.float32); y=x[j]*(1-f)+x[j+1]*f
    rel=int(.5*SR); a=max(0,n-rel); y=y.copy(); y[a:]*=np.exp(-np.linspace(0,6,n-a))[:,None].astype(np.float32)
    y[:90]*=np.linspace(0,1,90)[:,None]
    return y*(10**((vel-{4:36,6:54,8:70}[v])*.28/20))
class Piece:
    def __init__(s,name,bpm,beats_bar,total): 
        s.name=name;s.N=[];s.bb=beats_bar;g=np.arange(0,total+16,.25);d=np.full(len(g),60/bpm*.25)
        ph=beats_bar*4
        for i,b in enumerate(g):   # breathe at the end of each four-bar phrase, settle at the close
            u=(b%ph)/ph; d[i]*=1+.10*max(0,(u-.84)/.16)-.02*np.sin(u*np.pi)
            if b>total-beats_bar*2: d[i]*=1+.45*(b-(total-beats_bar*2))/(beats_bar*2)
        s.g=g;s.c=np.concatenate([[0],np.cumsum(d)])[:len(g)]
    def t(s,b): return float(np.interp(b,s.g,s.c))
    def n(s,b,e,p,v): s.N.append((max(0,s.t(b)+random.gauss(0,.009)),s.t(e),int(p),v+random.gauss(0,2)))
    def save(s):
        L=max(e for _,e,_,_ in s.N)+3.5; out=np.zeros((int(L*SR),2),np.float32)
        for a,e,p,v in s.N:
            y=note(p,max(.25,e-a),v); i=int(a*SR); y=y[:len(out)-i]; pan=(p-60)/110; out[i:i+len(y)]+=y*np.array([1-pan*.5,1+pan*.5],np.float32)
        ir=rng.standard_normal((int(2.6*SR),2)).astype(np.float32)*np.exp(-np.arange(int(2.6*SR))/SR*2.9)[:,None]; ir=sosfilt(butter(2,[180,3200],'band',fs=SR,output='sos'),ir,axis=0); ir/=np.sqrt((ir**2).sum(0))
        wet=np.stack([fftconvolve(out[:,k],ir[:,k])[:len(out)] for k in(0,1)],1); x=out+wet*.2
        x=sosfilt(butter(1,5200,'low',fs=SR,output='sos'),x,axis=0); x/=np.abs(x).max()*1.12
        k=int(2.2*SR); x[-k:]*=np.linspace(1,0,k)[:,None]
        p=subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','loudnorm=I=-20:TP=-2:LRA=9','-ar',str(SR),'-b:a','128k',s.name+'.mp3'],input=x.astype(np.float32).tobytes(),check=True); print(s.name,round(L,1),'s',len(s.N),'notes')
def left(P_,b,cd,bb,style,tr,v):
    r,q=ch(cd); r=(r+tr)%12; lo=36+((r-4)%12)+4; lo=lo if lo<=47 else lo-12; five=q[2]; ten=q[1]+12; end=b+bb
    top=(q[3] if len(q)>3 else 12)
    if bb==3: pat={0:[(0,0),(1,ten-12+0 if lo>43 else ten-12+12),(2,five)],1:[(0,0),(.5,five),(1,12),(1.5,ten),(2,12),(2.5,five)]}[style]
    else: pat={0:[(0,0),(1,five),(2,ten),(3,five)],1:[(0,0),(.5,five),(1,top),(1.5,ten),(2,five+12 if lo<40 else ten),(2.5,ten if lo<40 else 12),(3,top),(3.5,five)]}[style]
    for k,(o,d) in enumerate(pat): P_.n(b+o,end+.08,lo+d,v+(5 if k==0 else -3 if k%2 else 0))
def right(P_,b,seq,cds,bb,tr,v,rich):
    b0=b
    for p,d in seq:
        if p:
            m=p+tr; on=(b-b0)%bb; vv=v+(4 if on==0 else 0)+(m-68)*.25; P_.n(b,b+d+.12,m,vv)
            if (rich and d>=1 and on in(0,bb//2+bb%2-0)) or (d>=2):
                r,q=ch(cds[int((b-b0)//bb)]); T={(r+x+tr)%12 for x in q}
                c=[m-k for k in range(3,10) if (m-k)%12 in T and m-k>=57]
                for h in c[:2 if rich and d>=2 else 1]: P_.n(b+.015,b+d+.1,h,vv-15)
        b+=d
    assert abs(b-b0-len(cds)*bb)<1e-6,(b-b0,len(cds)*bb); return b
def intro(P_,b,cds,bb,tr,v=40):
    for i,cd in enumerate(cds):
        left(P_,b,cd,bb,1,tr,v); r,q=ch(cd); t=(r+tr+q[1+(i%2)])%12; m=67+((t-67)%12); m=m if m<=76 else m-12; P_.n(b+(1 if bb==4 else 0),b+bb,m,v+4); b+=bb
    return b
def outro(P_,b,tonic,bb,minor4=True):
    for k,(o,p) in enumerate([(0,36+tonic%12 if tonic%12>4 else 48+tonic%12),(.6,0),(1.2,0),(1.9,0),(2.7,0)]):
        base=36+(tonic%12); base=base if base>=39 else base+12
        P_.n(b+o,b+9,base+(0,7,12,16,19)[k],44-k*3)
def bars(*a): return a
va='G G G C Am D7 D7 G G G G C Am D7 D7 G'.split(); ca='G G G G7 C G A7 D7 G G G G7 C G D7 G'.split()
JV=P('D4:1 B4:1 A4:1 G4:1 D4:3 D4:.5 D4:.5 D4:1 B4:1 A4:1 G4:1 E4:4 E4:1 C5:1 B4:1 A4:1 Fs4:4 D5:1 D5:1 C5:1 A4:1 B4:4 D4:1 B4:1 A4:1 G4:1 D4:4 D4:1 B4:1 A4:1 G4:1 E4:3 E4:1 E4:1 C5:1 B4:1 A4:1 D5:1 D5:1 D5:1 D5:1 E5:1 D5:1 C5:1 A4:1 G4:2 D5:2')
JC=P('B4:1 B4:1 B4:2 B4:1 B4:1 B4:2 B4:1 D5:1 G4:1.5 A4:.5 B4:4 C5:1 C5:1 C5:1.5 C5:.5 C5:1 B4:1 B4:1 B4:.5 B4:.5 B4:1 A4:1 A4:1 B4:1 A4:2 D5:2 B4:1 B4:1 B4:2 B4:1 B4:1 B4:2 B4:1 D5:1 G4:1.5 A4:.5 B4:4 C5:1 C5:1 C5:1.5 C5:.5 C5:1 B4:1 B4:1 B4:.5 B4:.5 D5:1 D5:1 C5:1 A4:1 G4:4')
def play(name,bpm,bb,introc,secs,tonic,tr):
    tot=len(introc)*bb+sum(len(c) for _,c,_,_,_ in secs)*bb; p=Piece(name,bpm,bb,tot); b=intro(p,0,introc,bb,tr)
    for seq,cds,style,rich,v in secs:
        for i,cd in enumerate(cds): left(p,b+i*bb,cd,bb,style,tr,v-14)
        b=right(p,b,seq,cds,bb,tr,v,rich)
    outro(p,b,tonic,bb); p.save()
play('xmas_jingle_bells',82,4,['G','Em7','Am7','D7'],[(JV,va,0,False,52),(JC,ca,1,False,55),(JC,ca,1,True,58)],7,0)
WA='G C A7 D7 B7 Em Am D7'.split()
W1=P('G4:1 G4:.5 A4:.5 G4:.5 Fs4:.5 E4:1 E4:1 E4:1 A4:1 A4:.5 B4:.5 A4:.5 G4:.5 Fs4:1 D4:1 D4:1 B4:1 B4:.5 C5:.5 B4:.5 A4:.5 G4:1 E4:1 D4:.5 D4:.5 E4:1 A4:1 Fs4:1 G4:2 D4:1')
W2=P('G4:1 G4:1 G4:1 Fs4:2 Fs4:1 G4:1 Fs4:1 E4:1 D4:2 A4:1 B4:1 A4:1 G4:1 D5:1 D4:1 D4:.5 D4:.5 E4:1 A4:1 Fs4:1 G4:2 D4:1')
A='G C A7 D7 B7 Em D7 G'.split(); B2='G D A7 D7 G D7 D7 G'.split(); W1e=W1[:-2]+[(67,3)]
play('xmas_bells_waltz',88,3,['G','Em7','Am7','D7'],[(W1,A,0,False,52),(W2,B2,0,False,50),(W1,A,1,False,55),(W1,A,1,True,56),(W2,B2,1,False,52),(W1e,A,1,True,56)],0,5)
cs='C C C C G7 G7 C C F F C C F F C C G7 G7 C C C G7 C C'.split()
SN=P('G4:1.5 A4:.5 G4:1 E4:3 G4:1.5 A4:.5 G4:1 E4:3 D5:2 D5:1 B4:3 C5:2 C5:1 G4:3 A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3 A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3 D5:2 D5:1 F5:1.5 D5:.5 B4:1 C5:3 E5:3 C5:1 G4:1 E4:1 G4:1.5 F4:.5 D4:1 C4:5 r:1')
play('xmas_silent_night',72,3,['C','F','C','G7'],[(SN,cs,1,False,50),(SN,cs,1,True,55)],10,-2)
V='C Em F G C E7 Am G7'.split(); CH='F Fm C A7 Dm7 G7 C C'.split()
v=P('E5:1 G5:.5 E5:.5 D5:1 C5:1 B4:1.5 D5:.5 G4:2 A4:.5 C5:.5 F5:1 E5:.5 D5:.5 C5:1 D5:3 r:1 E5:1 E5:.5 G5:.5 C6:1 G5:1 Gs5:1.5 B5:.5 E5:2 A5:.5 A5:.5 G5:.5 E5:.5 C5:1 E5:1 D5:1 F5:1 D5:2')
c=P('A5:1 A5:.5 C6:.5 A5:1 F5:1 Gs5:1.5 F5:.5 C5:2 G5:.5 E5:.5 G5:1 C6:1 E5:1 Cs5:1 E5:1 A5:2 F5:.5 F5:.5 A5:1 F5:.5 D5:.5 F5:1 G5:1 F5:.5 E5:.5 D5:1 B4:1 C5:3 r:1 r:4')
play('xmas_first_snow',69,4,['C','Am7','F','G7'],[(v,V,0,False,52),(c,CH,1,False,55),(v,V,1,True,54),(c,CH,1,True,57)],3,-9)
