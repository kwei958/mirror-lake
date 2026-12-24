import mido, random, subprocess, wave
import numpy as np
random.seed(7); T=480
PC=dict(C=0,Cs=1,D=2,Eb=3,E=4,F=5,Fs=6,G=7,Ab=8,Gs=8,A=9,Bb=10,B=11)
QU={'':(0,4,7),'m':(0,3,7),'7':(0,4,7,10),'m7':(0,3,7,10),'M7':(0,4,7,11),'6':(0,4,7,9),'m6':(0,3,7,9),'dim':(0,3,6,9)}
def ch(s):
    r=s[:2] if s[:2] in PC else s[:1]; return PC[r],QU[s[len(r):]]
class Song:
    def __init__(s,bpm,name,swing=0): s.ev=[];s.bpm=bpm;s.name=name;s.sw=swing;s.prog={};s.vol={};s.pan={};s.tempo=[(0,bpm)];s.L=set()
    def inst(s,c,p,v=100,pan=64,rev=60): s.prog[c]=(p,v,pan,rev)
    def t(s,b):
        if s.sw:
            i=int(b//1);f=b-i
            f=f*(s.sw/.5) if f<=.5 else s.sw+(f-.5)*((1-s.sw)/.5); return i+f
        return b
    def n(s,c,b,d,p,v,hum=1):
        a=s.t(b);e=s.t(b+d); j=random.gauss(0,.008)*hum if c!=9 else random.gauss(0,.004)
        a=max(0,a+j); s.ev.append((a,1,c,int(p),max(1,min(127,int(v+random.gauss(0,4)))))); s.ev.append((max(a+.04,e+j-.02),0,c,int(p),0))
    def mel(s,c,b,seq,v=90,tr=0,leg=.96,acc=0):
        k=len(s.ev)
        for p,d in seq:
            if p: s.n(c,b,d*leg,p+tr,v+(6 if acc and b%1==0 else 0))
            b+=d
        s.L|=set(range(k,len(s.ev))); return b
    def render(s,ev,out):
        m=mido.MidiFile(ticks_per_beat=T);tr=mido.MidiTrack();m.tracks.append(tr)
        L=[(b,-1,mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(q))) for b,q in s.tempo]
        for c,(p,v,pan,rev) in s.prog.items():
            L.append((0,-1,mido.Message('program_change',channel=c,program=p)))
            for cc,x in((7,v),(10,pan),(91,rev),(93,18)): L.append((0,-1,mido.Message('control_change',channel=c,control=cc,value=x)))
        for a,on,c,p,v in ev: L.append((a,on,mido.Message('note_on' if on else 'note_off',channel=c,note=p,velocity=v)))
        L.sort(key=lambda x:(x[0],x[1]));last=0
        for b,_,msg in L: k=int(b*T);tr.append(msg.copy(time=max(0,k-last)));last=max(last,k)
        m.save(out+'.mid')
        subprocess.run(f"fluidsynth -ni -g .5 -r 44100 -o synth.reverb.room-size=.78 -o synth.reverb.level=.75 -o synth.reverb.width=.9 -o synth.reverb.damp=.25 -F {out}.wav /usr/share/sounds/sf2/FluidR3_GM.sf2 {out}.mid".split(),check=True,capture_output=True)
        w=wave.open(out+'.wav');x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2).astype(np.float32)/32768;w.close();return x
    def save(s):
        A=s.render([e for i,e in enumerate(s.ev) if i in s.L],'lead');B=s.render([e for i,e in enumerate(s.ev) if i not in s.L],'back')
        n=max(len(A),len(B));A=np.pad(A,((0,n-len(A)),(0,0)));B=np.pad(B,((0,n-len(B)),(0,0)))
        w=66150;K=n//w+1;db=lambda x:10*np.log10((x**2).mean()+1e-9)
        g=np.array([np.clip(1-(db(A[i*w:(i+1)*w])-db(B[i*w:(i+1)*w])),-3,13) if db(A[i*w:(i+1)*w])>-55 else 5 for i in range(K)])
        g=np.convolve(np.pad(g,2,'edge'),[.1,.25,.3,.25,.1],'valid'); G=10**(np.interp(np.arange(n),np.arange(K)*w+w/2,g)/20)
        x=A*G[:,None].astype(np.float32)+B; x=x/np.abs(x).max()*.9; e=np.where(np.abs(x).max(1)>.002)[0][-1]; x=x[:min(n,e+13000)]
        f=wave.open(s.name+'.wav','wb');f.setnchannels(2);f.setsampwidth(2);f.setframerate(44100);f.writeframes((x*32767).astype(np.int16).tobytes());f.close()
        print(s.name,'melody gain dB',np.round(g[::6]).astype(int).tolist())
        subprocess.run(['ffmpeg','-y','-v','error','-i',s.name+'.wav','-af','highpass=f=35,acompressor=threshold=-20dB:ratio=2:attack=20:release=220,loudnorm=I=-17:TP=-1.5:LRA=11','-ar','44100','-b:a','128k',s.name+'.mp3'],check=True)
def voicing(c,lo=55):
    r,q=ch(c); return sorted({lo+((r+x-lo)%12) for x in q})
def P(s): # "D4:1 B4:.5 r:1"
    o=[]
    for w in s.split():
        a,d=w.split(':'); o.append((0 if a=='r' else PC[a[:-1]]+12*(int(a[-1])+1),float(d)))
    return o
def sleigh(s,b,beats,v=52,sub=.5):
    x=0
    while x<beats: s.n(9,b+x,.2,83,v+(14 if x%1==0 else -8)); x+=sub
def bass(s,c,b,d,p,v): s.n(c,b,d,p,v)
def low(c,base=36): return base+((ch(c)[0]-base)%12)

# 1 ---------- original, bright 60s-style Christmas pop ----------
def first_snow():
    s=Song(144,'xmas_first_snow',.64)
    s.inst(0,0,96,52);s.inst(1,33,104,64,30);s.inst(2,48,74,74,80);s.inst(3,9,86,84,90);s.inst(4,14,84,44,100);s.inst(5,66,92,58,60);s.inst(6,61,76,80,60);s.inst(7,52,62,64,90);s.inst(8,11,96,64,70);s.inst(9,0,100,64,45)
    V='C Em F G C E7 Am G7'.split(); CH='F Fm C A7 Dm7 G7 C G7'.split()
    v=P('E5:1 G5:.5 E5:.5 D5:1 C5:1 B4:1.5 D5:.5 G4:2 A4:.5 C5:.5 F5:1 E5:.5 D5:.5 C5:1 D5:3 r:1 E5:1 E5:.5 G5:.5 C6:1 A5:1 Gs5:1.5 B5:.5 E5:2 A5:.5 A5:.5 G5:.5 E5:.5 C5:1 E5:1 D5:1 F5:1 G5:2')
    c=P('A5:1 A5:.5 C6:.5 A5:1 F5:1 Gs5:1.5 F5:.5 C5:2 G5:.5 E5:.5 G5:1 C6:1 E5:1 Cs5:1 E5:1 A5:2 F5:.5 F5:.5 A5:1 F5:.5 D5:.5 F5:1 G5:1 F5:.5 E5:.5 D5:1 B4:1 C5:3 r:1 G5:.5 A5:.5 B5:1 D6:2')
    ce=c[:-4]+P('G5:.5 E5:.5 G5:1 C6:2')
    b=0
    def back(b,cs,tr,full):
        for i,cd in enumerate(cs):
            B=b+i*4; vo=[x+tr for x in voicing(cd,60 if tr==0 else 58)]; r=low(cd)+tr; q=ch(cd)[1]
            for k in range(8):
                if k%2==0 or full:
                    for p in vo: s.n(0,B+k*.5,.38,p,(64 if k%2==0 else 46)+(8 if k in(2,6) else 0))
            for k,x in enumerate((0,q[1],q[2],q[1]+0)): s.n(1,B+k,.9,r+x if r+x<53 else r+x-12,88)
            for p in vo: s.n(2,B,3.95,p+(12 if full else 0),56 if full else 44)
            sleigh(s,B,4,60 if full else 46)
            for k in(0,2): s.n(9,B+k,.2,36,92 if full else 74)
            if full and i%2: s.n(9,B+2.5,.2,36,70)
            for k in(1,3): s.n(9,B+k,.2,38 if full else 37,84 if full else 58); s.n(9,B+k,.2,39,48) if full else None
            for k in range(8): s.n(9,B+k*.5,.1,42,44 if k%2==0 else 28)
        if full:
            for k,p in enumerate((38,38,45,43)): s.n(9,b+len(cs)*4-1+k*.25,.2,p,70+k*7)
            s.n(9,b,1,49,84)
    # intro
    for i,cd in enumerate(['C','Am','F','G7']):
        for k,p in enumerate(voicing(cd,72)[:3]*2+[voicing(cd,72)[2],voicing(cd,72)[1]]): s.n(3,b+i*4+k*.5,.5,p,70)
        s.n(4,b+i*4,3.5,low(cd,60),74); sleigh(s,b+i*4,4,38+i*7)
    b=16
    def sec(seq,cs,tr,full,lead,dbl=None,v0=94):
        nonlocal b
        back(b,cs,tr,full); s.mel(lead,b,seq,v0,tr,acc=1)
        if dbl is not None: s.mel(dbl,b,seq,66,tr+12 if dbl==3 else tr)
        if full:
            for i,cd in enumerate(cs):
                for k in(1.5,3.5):
                    for p in voicing(cd,64): s.n(6,b+i*4+k,.35,p+tr,58)
                s.n(4,b+i*4,3,low(cd,60)+tr,64)
                for p in voicing(cd,67): s.n(7,b+i*4,3.9,p+tr,50)
        b+=len(cs)*4
    sec(v,V,0,False,8); sec(v,V,0,False,8,3); sec(c,CH,0,True,8,3,102)
    sec(v,V,0,True,5); sec(c,CH,0,True,5,3,96)
    CH2=CH[:-1]+['A7']; 
    sec(c,CH,2,True,8,3,106); sec(ce,CH[:-1]+['C'],2,True,8,3,108)
    for p in(50,57,62,66,69,74): s.n(0,b,6,p,80);s.n(2,b,6,p,58)
    for k,p in enumerate((74,78,81,86,90,93,98)): s.n(3,b+k*.5,1.5,p,72)
    s.n(1,b,5,38,90);s.n(9,b,3,49,80);s.n(4,b,5,62,80);sleigh(s,b,4,50); s.save()

# 2 ---------- Jingle Bells (J. Pierpont, 1857) ----------
def jingle():
    s=Song(176,'xmas_jingle_bells',.62)
    s.inst(0,0,100,50);s.inst(1,32,112,64,30);s.inst(2,48,70,76,80);s.inst(3,9,92,82,90);s.inst(4,11,100,64,70);s.inst(5,71,96,56,60);s.inst(6,61,80,78,60);s.inst(9,0,96,64,45)
    va='G G G C Am D7 D7 G G G G C Am D7 D7 G'.split(); ca='G G G G7 C G A7 D7 G G G G7 C G D7 G'.split()
    v=P('D4:1 B4:1 A4:1 G4:1 D4:3 D4:.5 D4:.5 D4:1 B4:1 A4:1 G4:1 E4:4 E4:1 C5:1 B4:1 A4:1 Fs4:4 D5:1 D5:1 C5:1 A4:1 B4:4 D4:1 B4:1 A4:1 G4:1 D4:4 D4:1 B4:1 A4:1 G4:1 E4:3 E4:1 E4:1 C5:1 B4:1 A4:1 D5:1 D5:1 D5:1 D5:1 E5:1 D5:1 C5:1 A4:1 G4:2 D5:2')
    c=P('B4:1 B4:1 B4:2 B4:1 B4:1 B4:2 B4:1 D5:1 G4:1.5 A4:.5 B4:4 C5:1 C5:1 C5:1.5 C5:.5 C5:1 B4:1 B4:1 B4:.5 B4:.5 B4:1 A4:1 A4:1 B4:1 A4:2 D5:2 B4:1 B4:1 B4:2 B4:1 B4:1 B4:2 B4:1 D5:1 G4:1.5 A4:.5 B4:4 C5:1 C5:1 C5:1.5 C5:.5 C5:1 B4:1 B4:1 B4:.5 B4:.5 D5:1 D5:1 C5:1 A4:1 G4:4')
    def back(b,cs,full):
        for i,cd in enumerate(cs):
            B=b+i*4;vo=voicing(cd,59);r=low(cd);q=ch(cd)[1];nx=low(cs[(i+1)%len(cs)])
            walk=[r,r+q[1],r+q[2],nx-1 if i%2 else r+q[1]]
            for k,p in enumerate(walk): s.n(1,B+k,.88,p if p<55 else p-12,88)
            for k in((1,3) if not full else (.5,1.5,2.5,3)):
                for p in vo: s.n(0,B+k,.3,p,58 if full else 50)
            sleigh(s,B,4,62 if full else 50,1 if not full else .5)
            for k in(0,1,1.5,2,3,3.5): s.n(9,B+k,.2,51,50+(14 if k in(1,3) else 0))
            for k in(1,3): s.n(9,B+k,.1,44,54); s.n(9,B+k,.1,38,44) if full else None
            s.n(9,B,.2,36,56)
            if full:
                for p in vo: s.n(2,B,3.9,p+12,46)
    b=0
    for i in range(4):
        sleigh(s,b+i*4,4,44+i*6,1 if i<2 else .5)
        for k,p in enumerate((79,74,71,74)): s.n(3,b+i*4+k,.9,p,70)
    s.n(9,14,.2,38,50);s.n(9,15,.2,38,64);s.n(9,15.5,.2,38,70); b=16
    def sec(seq,cs,full,lead,oct=0,dbl=None,hits=False):
        nonlocal b
        back(b,cs,full); s.mel(lead,b,seq,96,oct,acc=1)
        if dbl: s.mel(dbl,b,seq,74,oct+12)
        if hits:
            for i,cd in enumerate(cs):
                if i%2:
                    for k in(2.5,3):
                        for p in voicing(cd,62): s.n(6,b+i*4+k,.3,p,66)
        b+=len(cs)*4
    sec(v,va,False,0,12); sec(c,ca,True,4,12,3); sec(v,va,False,5,12); sec(c,ca,True,6,0,3,True)
    # vibes solo-ish variation over the verse, then two final choruses
    sec(c,ca,True,4,12,3,True)
    for k,p in enumerate((67,71,74,79,83,86,91)): s.n(3,b+k*.5,1.5,p,76);s.n(4,b+k*.5,1.5,p-12,70)
    for p in(43,55,59,62,67): s.n(0,b,5,p,78)
    s.n(1,b,4,43,90);s.n(9,b,3,49,70);sleigh(s,b,4,56); s.save()

# 3 ---------- Silent Night (F. X. Gruber, 1818) ----------
def silent():
    s=Song(84,'xmas_silent_night')
    s.inst(0,0,100,56,85);s.inst(2,48,82,72,100);s.inst(3,10,104,64,105);s.inst(4,8,90,78,100);s.inst(5,46,80,42,95);s.inst(6,52,84,64,110);s.inst(7,42,86,58,90)
    cs='Bb Bb Bb Bb F7 F7 Bb Bb Eb Eb Bb Bb Eb Eb Bb Bb F7 F7 Bb Bb Bb F7 Bb Bb'.split()
    m=P('G4:1.5 A4:.5 G4:1 E4:3 G4:1.5 A4:.5 G4:1 E4:3 D5:2 D5:1 B4:3 C5:2 C5:1 G4:3 A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3 A4:2 A4:1 C5:1.5 B4:.5 A4:1 G4:1.5 A4:.5 G4:1 E4:3 D5:2 D5:1 F5:1.5 D5:.5 B4:1 C5:3 E5:3 C5:1 G4:1 E4:1 G4:1.5 F4:.5 D4:1 C4:5 r:1')
    b=0
    for i,cd in enumerate(['Bb','Eb','Bb','F7']):
        vo=voicing(cd,65)
        for k,p in enumerate((vo[0],vo[1],vo[2],vo[1]+12 if 0 else vo[2],vo[1],vo[0])): s.n(4,b+i*3+k*.5,1.2,p+12,48)
    b=12
    for r in range(3):
        for i,cd in enumerate(cs):
            B=b+i*3;vo=voicing(cd,58);ro=low(cd,34);q=ch(cd)[1]
            arp=[ro+12,vo[0],vo[1],vo[2],vo[1],vo[0]] if r!=1 else [ro+12,ro+12+q[2],vo[1]+12,vo[2]+12,vo[1]+12,vo[0]+12]
            for k,p in enumerate(arp): s.n(0 if r else 5,B+k*.5,1.6 if k else 2.8,p,48 if k else 58)
            if r:
                for p in vo: s.n(2,B,3.02,p,46+r*6)
                s.n(7,B,2.95,ro,54)
            if r==2:
                for p in voicing(cd,65): s.n(6,B,3,p,58)
                if i%2==0: s.n(4,B,2,voicing(cd,82)[0],44)
        lead=(3,0,0)[r]; s.mel(lead,b,m,(84,80,86)[r],10+(12 if r==0 else 0),1.02)
        if r==2: s.mel(3,b,m,58,22,1.0)
        if r==1: s.mel(4,b,m,40,22,1.0)
        b+=72
    s.tempo+=[(b-12,76),(b-6,66)]
    for k,p in enumerate((58,65,70,74,77,82,86,89)): s.n(5,b+k*.35,4,p,54);
    for p in(46,53,58,62,65): s.n(2,b,6,p,46)
    s.n(3,b+3,4,94,56); s.save()

# 4 ---------- We Wish You a Merry Christmas (trad. English) as a city-bells waltz ----------
def waltz():
    s=Song(132,'xmas_bells_waltz')
    s.inst(0,0,92,54,70);s.inst(1,32,104,64,40);s.inst(2,48,84,74,90);s.inst(3,14,92,50,110);s.inst(4,9,96,82,95);s.inst(5,11,98,64,85);s.inst(6,60,86,72,85);s.inst(7,73,86,48,80);s.inst(8,8,92,84,95);s.inst(9,0,84,64,50)
    A='G C A7 D7 B7 Em Am G'.split(); 
    a1=P('G4:1 G4:.5 A4:.5 G4:.5 Fs4:.5 E4:1 E4:1 E4:1 A4:1 A4:.5 B4:.5 A4:.5 G4:.5 Fs4:1 D4:1 D4:1 B4:1 B4:.5 C5:.5 B4:.5 A4:.5 G4:1 E4:1 D4:.5 D4:.5 E4:1 A4:1 Fs4:1 G4:2 D4:1')
    a2=P('G4:1 G4:1 G4:1 Fs4:2 Fs4:1 G4:1 Fs4:1 E4:1 D4:2 A4:1 B4:1 A4:1 G4:1 D5:1 D4:1 D4:.5 D4:.5 E4:1 A4:1 Fs4:1 G4:2 D4:1'); B2='G D A7 D7 G D7 Am G'.split()
    A[6]='D7';B2[6]='D7'
    def back(b,cs,tr,lv):
        for i,cd in enumerate(cs):
            B=b+i*3;vo=[p+tr for p in voicing(cd,59)];r=low(cd,38)+tr;q=ch(cd)[1]
            s.n(1,B,2.2 if lv<2 else .95,r if r<50 else r-12,86)
            if lv>=2: s.n(1,B+2,.8,(r+q[2]) if r+q[2]<52 else r+q[2]-12,66)
            for k in(1,2):
                for p in vo: s.n(0,B+k,.6,p,50+lv*3)
            for p in vo: s.n(2,B,3,p+(12 if lv>1 else 0),42+lv*6)
            for k in(0,1,2): s.n(9,B+k,.2,83,(54,40,40)[k]+lv*4)
            if lv>1:
                for k in(1,2): s.n(9,B+k,.2,44,42)
            if i%2==0: s.n(3,B,2.8,low(cd,67)+tr,62)
            s.n(3,B+1.5,1.4,low(cd,60)+tr+q[2],40) if i%4==3 else None
    b=0
    # church bells pealing in the distance
    for i,seq in enumerate([(79,74,71),(76,72,67),(74,71,67),(78,74,69)]):
        for k,p in enumerate(seq): s.n(3,b+i*3+k,2.5,p,52+i*5); s.n(8,b+i*3+k+.5,1,p+12,42)
        for k in range(3): s.n(9,b+i*3+k,.2,83,26+i*6)
    b=11; s.n(5,b,1,62,80); b=12
    def sec(seq,cs,tr,lv,lead,oct,dbl=None,do=12,v=90):
        nonlocal b
        back(b,cs,tr,lv); s.mel(lead,b,seq,v,tr+oct,1.0,1)
        if dbl is not None: s.mel(dbl,b,seq,62,tr+oct+do)
        b+=24
    sec(a1,A,0,1,5,12);sec(a2,B2,0,1,7,12);sec(a1,A,0,1,5,12,4)
    sec(a1,A,0,2,6,0,8,24);sec(a2,B2,0,2,2,12,4,12,92);sec(a1,A,0,2,5,12,4)
    sec(a1,A,2,3,0,12,4);sec(a2,B2,2,3,6,0,8,24,88);sec(a1,A,2,3,5,12,4,12,96)
    s.tempo+=[(b-9,122),(b-3,96)]
    for k,p in enumerate((69,73,76,81,85,88)): s.n(3,b+k,4,p,66 if k<3 else 50);s.n(8,b+k*.5,3,p+12,56)
    for p in(45,57,61,64,69): s.n(2,b,7,p,56);s.n(0,b,6,p,60)
    s.n(1,b,5,45,80); s.save()
for f in (first_snow,jingle,silent,waltz): f()
