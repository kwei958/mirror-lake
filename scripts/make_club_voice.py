import soundfile as sf,numpy as np
from kokoro_onnx import Kokoro
k=Kokoro('/home/user/dl/kokoro/kokoro-v1.0.onnx','/home/user/dl/kokoro/voices-v1.0.bin')
L=dict(
v1a="Eight o'clock. The light is low.",v1b="I left my phone, somewhere by the door.",v1c="You pour the coffee. I choose the record.",v1d="Nobody here is in a hurry.",
h1="Stay. A little longer.",h2="Let the water move for us.",h3="Stay. A little longer.",h4="There is nowhere else to go.",
v2a="The city talks. We don't answer.",v2b="The mirror on the lake is perfectly still.",v2c="You say, one more song. I say, maybe three.",v2d="And the floor begins to breathe.",
b1="Close your eyes.",b2="Count with me.",b3="Breathe in.",b4="And let it go.",b5="This is the quiet part.",b6="Do you hear it?",b7="This is where the night comes in.",
v3a="We were strangers at the bar.",v3b="Now you know my favorite song.",v3c="Don't say anything clever.",v3d="Just move, a little closer.",
c1="Stay.",c2="Longer.",c3="Move.",c4="A little closer.")
a=k.get_voice_style('af_nicole'); b=k.get_voice_style('af_bella'); c=k.get_voice_style('af_heart')
S=(a*.45+b*.30+c*.25)
for n,t in L.items():
    for tag,st,sp in(('',S,.92),('w',a,1.0)):
        x,sr=k.create(t,voice=st,speed=sp,lang='en-us'); q=np.abs(x)>.02*np.abs(x).max(); i=np.argmax(q); j=len(q)-np.argmax(q[::-1]); x=x[max(0,i-200):j+1500]
        sf.write(f'vox/{n}{tag}.wav',x,sr)
    print(n,'%.2f'%(len(x)/sr),end=' ')
