from ctypes import *
from pathlib import Path
import wave,espeakng_loader as e
dll=e.load_library()
rate=dll.espeak_Initialize(2,0,str(Path(e.get_data_path()).parent).encode(),0)
assert rate>0
chunks=[]
@CFUNCTYPE(c_int,POINTER(c_short),c_int,c_void_p)
def collect(data,n,events):
    if data and n:chunks.append(string_at(data,n*2))
    return 0
dll.espeak_SetSynthCallback(collect)
def generate(lang,msg,path,speed=154):
    chunks.clear()
    assert dll.espeak_SetVoiceByName(lang.encode())==0
    dll.espeak_SetParameter(1,speed,0)
    raw=msg.encode()
    assert dll.espeak_Synth(raw,c_size_t(len(raw)+1),0,1,0,1,None,None)==0
    dll.espeak_Synchronize()
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,rate,0,'NONE','NONE'))
        f.writeframes(b''.join(chunks))
    duration=sum(map(len,chunks))/(2*rate)
    assert duration>0.5
    return duration
if __name__=='__main__':
    d=Path('frontend/voices')
    d.mkdir(exist_ok=True)
    for lang,words in [('te',['అధిక ప్రమాదం. చెల్లింపు చేయకండి.','మధ్యస్థ ప్రమాదం. ముందుగా సరిచూడండి.','తక్కువ ప్రమాదం. స్వతంత్రంగా సరిచూడండి.','మరింత సమాచారం అవసరం.']),('hi',['उच्च जोखिम। भुगतान रोकें।','मध्यम जोखिम। पहले पुष्टि करें।','कम जोखिम। स्वतंत्र रूप से जाँचें।','अधिक जानकारी चाहिए।']),('en',['High risk. Pause before paying.','Medium risk. Verify first.','Low risk. Verify independently.','More information needed.'])]:
        for key,msg in zip(['High','Medium','Low','Insufficient'],words):
            print(key,lang,generate(lang,msg,d/(lang+'-'+key+'.wav')))

