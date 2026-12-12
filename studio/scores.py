"""Render the 12-second Yingke cues. Needs ffmpeg with flite, FluidSynth,
TimGM6mb, scipy & numpy. Run from site root. Video frames are stream copied.
Each score is arranged separately. No network audio, service keys, or samples
from the films are used.
"""
import os, sys, math, subprocess as sp, hashlib, ctypes as C, tempfile
from pathlib import Path
import numpy as np
from scipy import signal as sig
from scipy.ndimage import maximum_filter1d, uniform_filter1d

SR=44100
N=SR*12
TAU=math.tau
duration=lambda s:round(s*SR)
time=lambda s:np.arange(duration(s))/SR
T=time(12)
def ff(*args, raw=None):
    return sp.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y',*map(str,args)],input=raw,stdout=sp.PIPE,check=True).stdout
def hz(note):return 440*2**((note-69)/12)
def db(x):return 10**(x/20)
def amp(x):return np.sqrt(np.mean(x*x)+1e-15)
def norm(x,d):return x*db(d)/amp(x)
def ramp(t,a,b):
    return np.clip((t-a)/(b-a),0,1)
def fades(t,a,b):return np.sin(np.pi*.5*ramp(t,0,a))*np.sin(np.pi*.5*ramp(t,t[-1],t[-1]-b))
def curve(t,y):return np.interp(t,np.linspace(0,t[-1],len(y)),y)
def osc(freq):return np.sin(TAU*np.cumsum(freq)/SR)
def filt(x,low,high,order=2):
    if low and high:f=sig.butter(order,(low,high),'bandpass',fs=SR,output='sos')
    elif low:f=sig.butter(order,low,'highpass',fs=SR,output='sos')
    else:f=sig.butter(order,high,fs=SR,output='sos')
    return sig.sosfilt(f,x,axis=0)
def noise(t,lo,hi):return norm(filt(rng.normal(size=len(t)),lo,hi),0)
def stereo(x,pan):
    p=(np.asarray(pan)+1)*np.pi/4
    return np.column_stack((x*np.cos(p),x*np.sin(p)))*1.414
def add(buf,at,x,pan=0):
    i=duration(at)
    if i>=len(buf):return
    if x.ndim==1:x=stereo(x,pan)
    m=min(len(x),len(buf)-i)
    buf[i:i+m]+=x[:m]
def space(x,sec,pre=.025,lo=160,hi=5700):
    t=time(sec)
    out=np.zeros_like(x)
    for ch in range(2):
        h=noise(t,lo,hi)*ramp(t,pre,pre+.018)*np.exp(-6*t/sec)
        h/=np.linalg.norm(h)
        out[:,ch]=sig.fftconvolve(.65*x[:,ch]+.35*x[:,1-ch],h)[:len(x)]
    return out

# Small sample-based orchestral and rhythm section. All event times in beats.
L=C.CDLL('libfluidsynth.so.3')
P,I,F,S=C.c_void_p,C.c_int,C.c_double,C.c_char_p
def link(name,ret,*args):
    fun=getattr(L,name);fun.argtypes=args;fun.restype=ret
    return fun
settings=link('new_fluid_settings',P)()
link('fluid_settings_setnum',I,P,S,F)(settings,b'synth.sample-rate',SR)
link('fluid_settings_setnum',I,P,S,F)(settings,b'synth.gain',.48)
link('fluid_settings_setint',I,P,S,I)(settings,b'synth.reverb.active',0)
link('fluid_settings_setint',I,P,S,I)(settings,b'synth.chorus.active',0)
synth=link('new_fluid_synth',P,P)(settings)
assert link('fluid_synth_sfload',I,P,S,I)(synth,b'/usr/share/sounds/sf2/TimGM6mb.sf2',1)>=0
prog=link('fluid_synth_program_change',I,P,I,I)
cc=link('fluid_synth_cc',I,P,I,I,I)
start=link('fluid_synth_noteon',I,P,I,I,I)
end=link('fluid_synth_noteoff',I,P,I,I)
silence=link('fluid_synth_all_sounds_off',I,P,I)
render=link('fluid_synth_write_float',I,P,I,P,I,I,P,I,I)
def instrument(n,pan=0,vol=100):
    if n=='dr':return 9
    ch=len(channels)
    if ch>=9:ch+=1
    channels.append(n)
    prog(synth,ch,n);cc(synth,ch,10,int(64+pan*62));cc(synth,ch,7,vol)
    return ch
def play(ch,b,n,d=1,v=84):
    if isinstance(n,(tuple,list)):
        for j,pitch in enumerate(n):play(ch,b+.012*j,pitch,d,v)
    else:
        at=max(.02,.08+b*beat+rng.uniform(-.008,.008))
        events.append((duration(at),1,ch,n,int(np.clip(v+rng.integers(-3,4),1,127))))
        if ch!=9:events.append((duration(at+d*beat*.97),0,ch,n,0))
def seq(ch,notes):
    for note in notes:play(ch,*note)
def track(wet=.25,rt=1.8):
    out=np.zeros((N,2),'f')
    k=0
    for at,on,ch,key,v in sorted(events+[(N,0,0,0,0)]):
        if at>N:break
        if at>k:
            ptr=out[k:].ctypes.data
            render(synth,at-k,ptr,0,2,ptr,1,2)
            k=at
        if at==N:break
        if on:start(synth,ch,key,v)
        else:end(synth,ch,key)
    for ch in range(16):silence(synth,ch)
    x=out.astype(float)
    if wet:x+=wet*space(x,rt)
    return norm(x,-21)

# Stereo effects and synthesized instruments
def fx(at,x,level,pan=0):
    add(amb,at,norm(x,level),pan)
def wind(dbv,lo,hi,speed=1):
    for side in [-.86,.86]:
        gain=curve(T,rng.uniform(.24,1,int(12*speed)+3))
        fx(0,noise(T,lo,hi)*gain,dbv-3,side)
def ping(at,f,level,dur,pan=0,dec=5):
    t=time(dur);x=np.sin(TAU*f*t)+.18*np.sin(TAU*f*2.001*t)+.055*np.sin(TAU*f*3.97*t)
    fx(at,x*np.exp(-dec*t/dur)*fades(t,.008,.08),level,pan)
def deep(at,level,target,tail):
    t=time(tail)
    x=osc(target+135*np.exp(-t*25)+20*np.exp(-t*4))+.24*noise(t,42,185)
    fx(at,np.tanh(x*1.6)*fades(t,.005,.2)*np.exp(-5*t/tail),level)
def sweep(at,dur,level,lo,hi,pan=0):
    t=time(dur);x=noise(t,lo,hi)
    fx(at,x*fades(t,dur*.85,dur*.2)**3,level,pan)
def waves():
    for at,d,side in [(.0,3.7,-.6),(1.6,4.1,.55),(4.3,4.8,-.25),(7.82,4.8,.6)]:
        t=time(d)
        fx(at,(noise(t,65,520)+.35*noise(t,1400,4550))*fades(t,d*.33,d*.7)**1.7,-34,side)
def pad(at,d,chord,level):
    t=time(d)
    for j,n in enumerate(chord):
        f=hz(n)
        a=np.sin(TAU*f*t)+.46*np.sin(TAU*f*2.003*t)+.31*np.sin(TAU*f*3*t)
        a+=np.sin(TAU*f*1.004*t)+.19*np.sin(TAU*f*4.001*t)
        fx(at,a*fades(t,d*.41,d*.44),level-10,j/(len(chord)-1)-.50)
def heart(at,lv):
    for k in [0,.205]:
        t=time(.21)
        fx(at,(noise(t,55,138)+osc(50+40*np.exp(-t*19)))*fades(t,.028,.18)**2,lv-k*12)
def bird(at,n,side):
    t=time(.36)
    fx(at,osc(curve(t,[n,n*1.24,n*1.15,n*1.56,n*1.35]))*(.55+.45*np.sin(35*t))*fades(t,.038,.14),-42,side)

def compose(i):
    global beat
    beat=60/[68,96,108,82,74,66,60,82,156,132,72][i]
    dr=9
    if i==0: # orbit, a distant beacon & sub-bass impact
        wind(-34,40,240,.65)
        for at in [.12,.47,3.78,4.13,9.25,9.6]:
            for j in range(3):ping(at+j*.27,880 if at in [.12,3.78,9.25] else 1318.5,-32-7*j,.45,j*.35-.35)
        for at in [.94,2.56,6.35,8.48]:
            t=time(.19)
            fx(at,noise(t,600,4400)*np.exp(-t*23)*fades(t,.003,.02),-36,-.13)
        pad(0,6,[38,45,50,53,64],-21);pad(4.15,8.1,[34,41,50,57,60],-20)
        sweep(2.64,2.46,-26,130,3100);deep(4.81,-19,46.25,3.0)
        bells=instrument(14,.35);strings=instrument(50,-.1);horn=instrument(60)
        seq(bells,[(0,74,3,52),(3,69,3,47),(5.5,65,4,54),(10,72,3,43)])
        play(strings,0,[50,57,64,65],5.5,57);play(strings,5.45,[46,53,57,62],8,75)
        play(horn,5.55,[34,41],5,54)
        return track(.39,4)
    if i==1: # neon, minor ninths against a restless drum machine
        wind(-35,1350,7200,1.3)
        for j in range(85):
            t=time(.063)
            fx(rng.uniform(.03,11.8),osc(rng.uniform(700,1800)+t*3100)*np.exp(-t*92)*fades(t,.002,.01),rng.uniform(-53,-41),rng.uniform(-.94,.94))
        bass=instrument(38);keys=instrument(4,-.28,76);saw=instrument(81,.36,53)
        for k,root in enumerate([37,33,42,32,37]):
            b=k*4
            for q in [0,1.5,2.75,3.5]:
                play(bass,b+q,root+(12 if q==2.75 else 0),.65 if not q else .44,91)
            play(keys,b+.47,[[52,59,63,68],[52,56,61,68],[52,57,61,66],[51,56,60,63],[52,59,63,68]][k],2.1,87)
            for q in [0,1.5,2.5]:play(dr,b+q,36,.17,103)
            for q in [1,3]:play(dr,b+q,37,.2,104)
            for q in range(8):play(dr,b+q*.5,42,.12,44+14*(q%2))
        seq(saw,[(0,80,.38,72),(.75,76,.6,71),(3.5,75,.35,62),(7,68,.5,71),(7.5,73,.25,70),(8,76,2,54),(14,75,.5,62),(15.5,72,.4,62),(16,73,2,65)])
        return track(.16,1.05)
    if i==2: # railway, sea breeze, a bright acoustic pop theme
        waves()
        for a in [0,.5,1,1.5]:ping(a,1174.66 if a%1==0 else 880,-37,.84,-.56)
        piano=instrument(0,.13);guitar=instrument(25,-.42);bass=instrument(32);mallet=instrument(11,.48,69)
        for k,(root,ch) in enumerate([(43,[59,62,66,69]),(45,[57,61,64,69]),(42,[57,61,64,66]),(47,[59,62,66,69]),(43,[59,62,66,69]),(38,[57,62,66,69])]):
            b=k*4
            play(bass,b,root,1.85,76);play(bass,b+2,root+7,1.6,62)
            for j in range(8):play(guitar,b+j*.5,ch[[0,2,1,3,2,1,2,3][j]],1.12,82 if j%2==0 else 68)
            for j in [1,3]:play(dr,b+j,37,.18,58)
            for j in [0,2.5]:play(dr,b+j,36,.25,59)
        melody=[(0,78,.7),(1,81,.45),(1.5,83,1.45),(3,81,.5),(3.5,78,.4),(4,76,1.5),(6,73,.4),(6.5,74,.4),(7,76,.4),(7.5,81,1.9),(10,78,1),(11,76,.5),(11.5,78,.5),(12,74,1.6),(14,69,1),(15,73,.7),(16,74,1.3),(17.5,78,.8),(18.5,81,.7),(19.5,86,2.4)]
        seq(piano,melody)
        for b,n,d in melody[::3]:play(mallet,b,n+12,d,54)
        return track(.22,1.6)
    if i==3: # desert, Phrygian dominant, hand drums, layered brass
        wind(-31,210,1750,.6);sweep(2.1,2.53,-26,120,2100,.26);deep(4.55,-21,55,2.3)
        oud=instrument(24,-.42);low=instrument(42,-.15);reed=instrument(111,.25,74);horn=instrument(60,.12);timp=instrument(47)
        for b,n in enumerate([38,38,39,38,38,45,39,38]):
            play(low,2*b,[n,n+7],2,67)
            play(timp,b*2,n,1.0,95 if b%3==0 else 66)
            for j,k in enumerate([50,57,51,54,55,57]):play(oud,2*b+j/3,k,.37,83-j*5)
            play(dr,b*2+.985,64,.2,105);play(dr,b*2+1.66,63,.2,90)
        seq(reed,[(0,74,1.25),(1.33,75,.33),(1.66,78,.34),(2,79,1.55),(3.6,78,.4),(4,75,.7),(4.7,74,1.3),(7,81,2.1),(9.3,79,.35),(9.65,78,.35),(10,75,1.6),(12,74,3)])
        play(horn,6,[38,45,50],4,85);play(horn,10,[39,46,51],2,86);play(horn,12,[38,45,54],4,87)
        return track(.32,2.9)
    if i==4: # cold open: rustling leaves, heartbeat and a projector
        wind(-35,620,4900,2)
        for a in [.15,.64,2.95,8.1]:bird(a,rng.uniform(2450,3250),.6)
        for a in [.5,1.85,3.21,4.48,5.57,6.51,7.43,8.22,8.96,9.66]:
            heart(a,-25 if a<6 else -22)
        for a in np.arange(.1,3.26,.082):
            t=time(.037);fx(a,noise(t,600,2100)*fades(t,.002,.033)**3,-37,-.47)
        sweep(3.7,1.16,-27,280,5200);deep(4.68,-23,42,1.8)
        for a in [3.38,3.46,9.99,10.08]:
            t=time(.11);fx(a,noise(t,1100,5700)*fades(t,.002,.105)**4,-30,.34)
        strings=instrument(44,.2);piano=instrument(0,-.35);glass=instrument(98,.27)
        seq(piano,[(0,40,4,64),(.4,59,2,50),(.85,60,2,52),(4.1,83,2,39),(6,33,5,74),(9.5,72,1,51),(10.1,71,2,46),(12,40,2,65)])
        play(strings,0,[52,59],4,39);play(strings,5,[57,64,65],5,43);play(glass,8,[83,84],4,36)
        return track(.44,2.7)
    if i==5: # maple leaves and falling bamboo, plucked strings in D
        wind(-37,270,1600,.9)
        for a in [.2,2.94,5.15,7.74,9.6]:
            deep(a,-26,71,.84)
            t=time(.24)
            fx(a,osc(450+150*np.exp(-t*50))*np.exp(-t*34)*fades(t,.002,.08),-32,.33)
        sweep(4.69,.66,-27,530,4400,np.linspace(-.85,.88,duration(.66)))
        zither=instrument(107,-.23);flute=instrument(77,.26);drum=instrument(116)
        seq(zither,[(0,50,1.2),(0.16,57,1.5),(.38,62,1.9),(.82,69,2),(2.1,67,.5),(2.65,64,.8),(3,62,2),(4.5,45,1.2),(4.85,52,.7),(5.4,59,.9),(6.1,62,1.5),(7,64,1.1),(7.65,62,1.4),(8,55,1.4),(8.5,59,1.1),(9.1,62,2),(10,50,2),(10.12,57,2),(10.26,62,2)])
        for j,n in enumerate([50,52,55,57,59,62,64,67,69,71,74]):play(zither,5.08+j*.052,n,.84,55+j*3)
        seq(flute,[(1.2,81,.18,75),(1.37,79,1.2,70),(2.6,76,.39,71),(3,74,1.4,77),(5.7,81,1.3,81),(7,83,.42,66),(7.42,81,.58,78),(8,79,1.4,77),(9.42,76,.58,72),(10,74,2.55,64)])
        for b in [0,3,5.7,8.55,10]:play(drum,b,43,1,80)
        return track(.32,2.45)
    if i==6: # underwater calls crossing the stereo field
        wind(-31,60,380,.46)
        calls=np.zeros_like(amb)
        for a,d,base,pan,lvl in [(.05,3.38,[217,244,367,399,393,351,236,177],-.55,-24),(4.05,2.43,[122,161,221,180,113],.27,-28),(7.57,3.82,[311,326,300,276,428,418,393,357,223],.6,-23)]:
            t=time(d);p=TAU*np.cumsum(curve(t,base)+2.7*np.sin(TAU*3.3*t))/SR
            x=(np.sin(p)+.32*np.sin(2*p)+.18*np.sin(3*p)+.07*np.sin(5*p))*fades(t,.55,.89)**2
            add(calls,a,norm(x,lvl),pan)
        amb[:]+=calls+.34*space(calls,3.45,.1,110,2300)
        for k in range(66):
            t=time(.095)
            fx(rng.uniform(0,11.7),osc(rng.uniform(370,1390)*(1+3*t))*np.exp(-55*t)*fades(t,.002,.04),rng.uniform(-54,-44),rng.uniform(-.9,.9))
        harp=instrument(46,.2);choir=instrument(91,-.23);chimes=instrument(8,.44)
        for a,n in [(0,[43,50,54,59,66]),(4,[40,47,54,59,62]),(8,[36,43,52,59,62])]:
            play(choir,a,n,4.4,60)
            for j,key in enumerate(n):play(harp,a+j*.31,key+12,2.2,59)
            play(chimes,a+1.46,n[-1]+12,2.6,42)
        return track(.43,3.24)
    if i==7: # carriage wheels, laid-back electric piano with guitar answers
        wind(-36,42,510,.34)
        for at in np.arange(0,11.6,.79):
            for delay in [0,.134]:
                t=time(.13);fx(at+delay,noise(t,80,750)*np.exp(-24*t)*fades(t,.005,.06),-37,-.33)
        ep=instrument(4,-.25);upright=instrument(32,-.08);gtr=instrument(26,.36);rhodes=instrument(11,.47,51)
        for k,(root,ch) in enumerate([(38,[53,60,64,69]),(43,[53,59,62,69]),(36,[52,59,62,67]),(33,[52,55,60,64])]):
            b=k*4
            for off,d,lv in [(0,1.28,77),(1.66,.48,64),(2.63,1.19,72)]:
                play(ep,b+off,ch,d,lv)
            play(upright,b,root,1.74,88);play(upright,b+2,root+7,1.36,73)
            for off in [0,1,1.66,2,3,3.66]:play(dr,b+off,51,.25,47)
            for off in [1,3]:play(dr,b+off,37,.25,66)
            for off in [0,2.67]:play(dr,b+off,36,.2,56)
        seq(gtr,[(0,69,.59),(0.67,72,.31),(1,76,1.38),(2.64,74,.47),(3.66,72,.35),(4,71,1.44),(6,67,.54),(6.6,69,.4),(7,71,.88),(8,72,1.85),(10,64,1.5),(12,69,1.67),(13.66,67,.48),(14.25,64,1.5)])
        seq(rhodes,[(1.68,88,1.21),(2.66,86,1.21),(8.1,84,1.6),(12.1,81,1.8)])
        return track(.19,1.36)
    if i==8: # starter lights, engine, fast pass and two gear shifts
        for a in [.45,1.41,2.37,3.38]:
            ping(a,880 if a<3 else 1760,-30,.30 if a<3 else .45)
        def engine(at,d,course,pan,level):
            t=time(d)
            f=curve(t,course)*(1+.011*np.sin(TAU*16*t))+.3*noise(t,8,50)
            p=TAU*np.cumsum(f)/SR
            x=np.sin(p)+.6*np.sin(1.5*p)+.48*np.sin(3*p)+.25*np.sin(6*p)+.19*np.sin(9*p)
            x=.8*np.tanh(x*1.46)+.12*noise(t,140,1600)
            fx(at,x*fades(t,d*.27,d*.34),level,pan)
        engine(0,3.6,[47,55,93,63,55,76,57,101,93],.2,-28)
        engine(3.42,5.1,[55,77,98,121,152,164,116,139,151,171,136,153,175,193,179],-.12,-22)
        engine(7.02,4,[142,165,185,200,213,229,233,160,125,106,93,75],np.tanh((time(4)-2.26)*3)*.9,-19)
        sweep(8.47,1.06,-25,280,5200,np.tanh((time(1.06)-.69)*3)*.88)
        g=instrument(30,-.31,76);bass=instrument(39,.23);lead=instrument(81,.25,58)
        for k,root in enumerate([40,40,43,38,40,40,43,38]):
            b=k*4
            for q in [0,1.5,2,3.5]:
                play(bass,b+q,root-12,.4,103)
                if k>=2:play(g,b+q,[root,root+7],.42,91)
            for q in [0,1.5,2.5,3.5]:play(dr,b+q,36,.2,109)
            for q in [1,3]:
                if k>1:play(dr,b+q,38,.22,107)
            for j in range(8):play(dr,b+j/2,42,.1,55 if j%2 else 72)
            if k in [2,6]:play(dr,b,49,.25,85)
            if k>2:play(lead,b,root+36,1.38,66)
        return track(.1,.51)
    if i==9: # three-quarter time, celesta, plucked strings, a small meow
        for a in [.07,1.5,3.12,7.86,9.46]:
            for j in [0,.063,.15]:ping(a+j,2350+j*2124,-42,.21,.6)
        t=time(.73);p=TAU*np.cumsum(curve(t,[461,549,732,767,736,670,564,490,449]))/SR
        x=(np.sin(p)+.59*np.sin(2*p)+.43*np.sin(3*p)+.18*np.sin(4*p))*fades(t,.16,.34)
        fx(4.31,x,-29,-.32)
        box=instrument(10,.12,92);plucks=instrument(45,-.34);bassoon=instrument(70,.18,84);clarinet=instrument(71,.26,73)
        for k,(root,ch) in enumerate([(48,[64,67]),(47,[62,67]),(45,[60,64]),(43,[59,64]),(41,[57,60]),(40,[55,60]),(38,[53,57]),(43,[59,62]),(48,[64,67])]):
            b=k*3
            play(bassoon,b,root,.7,70);play(plucks,b,root,.64,75)
            for off in [1,2]:play(plucks,b+off,ch,.6,79)
        mel=[(0,76,.5),(0.5,79,.5),(1,84,1.1),(2.5,83,.42),(3,81,1),(4,79,1.7),(6,76,.5),(6.5,79,.5),(7,81,1.4),(9,76,1.4),(10.5,72,.5),(11,76,.8),(12,77,1),(13,81,.5),(13.5,84,.5),(14,86,1),(15,84,1.6),(17,79,.85),(18,77,1.2),(19.5,76,.46),(20,74,1),(21,71,1),(22,74,.5),(22.5,79,.5),(23,83,1),(24,84,2.9)]
        seq(box,mel)
        for b,n,d in mel[10:]:play(clarinet,b,n-12,d,69)
        return track(.27,1.49)
    if i==10: # summit, snow crunch and orchestral lift
        wind(-31,125,1340,.53)
        for k,a in enumerate([.15,.95,1.85,2.68,4.12,5.34,8.61]):
            t=time(.44)
            pack=curve(t,rng.uniform(0,1,76))
            fx(a,(noise(t,62,272)+.51*noise(t,880,6500)*pack)*fades(t,.035,.38)**2,-29,.28*(-1)**k)
        for a in [4.86,4.952]:
            t=time(.105)
            fx(a,noise(t,750,4100)*fades(t,.004,.095)**3,-28,.25)
        piano=instrument(0,-.35);cello=instrument(42,-.1);horn=instrument(60,.22);strings=instrument(48,.13)
        for b,ch in [(0,[39,46,55,62]),(4,[34,41,53,62]),(8,[36,43,51,58]),(10,[32,39,48,55]),(12,[39,46,55,62])]:
            d=4 if b<8 else 2
            play(cello,b,ch[:2],d,50+b*2);play(strings,b,[n+12 for n in ch[1:]],d,44+b*3)
            for k,n in enumerate(ch):play(piano,b+k*.36,n+12,1.92,58)
        seq(horn,[(5.75,58,1.1,62),(7,60,1,60),(8,63,2,79),(10,65,2,80),(12,67,2.42,84)])
        sweep(4,2.51,-30,140,2380);deep(6.54,-23,49,2.1)
        return track(.36,3.32)

# Onset, caption end, cast, pitch & pace ratios, line, translation, treatment.
lines=[
 [(1.04,3.53,'rms',.96,.99,'Control, do you copy?','指挥中心，收到吗？','radio'),
  (6.37,9.82,'rms',.86,.88,'I can hear you. Beneath the ice.','我听得见。就在冰层下面。','echo')],
 [(1.12,3.67,'slt',.94,1.05,'Last ferry. Pier nine.','末班渡轮，九号码头。','phone'),
  (5.9,9.18,'awb',.93,.96,'That man died three years ago.','那个人三年前就死了。','dark')],
 [(1.24,3.97,'slt',1.12,1.02,'I got a letter this morning.','今天早上，我收到了一封信。','light'),
  (5.55,8.99,'slt',1.12,1.02,'From myself, ten years from now.','是十年后的我寄来的。','light')],
 [(.86,3.76,'awb',.87,.93,'Follow the setting sun.','跟着落日走。','hall'),
  (6.13,9.84,'awb',.87,.91,'The lost city will rise again.','失落的古城将再度浮现。','hall')],
 [(1.6,3.45,'slt',.92,.96,'Stop the film.','停一下。','hush'),
  (5.75,9.46,'slt',.92,.89,'Behind the trees. That little girl is me.','树后面那个小女孩，是我。','hush')],
 [(1.01,3.67,'rms',.88,.78,'Ten autumns.','十年了。','wood'),
  (6.51,9.42,'awb',1.05,.84,'You kept your word.','你果然守约。','wood')],
 [(1.78,4.76,'rms',1.01,.94,'A thousand miles away,','千里之外，','ocean'),
  (5.52,8.47,'rms',1.01,.93,'another whale answers.','另一头鲸回应了它。','ocean')],
 [(1.57,4.27,'slt',1.01,.97,'You missed your train.','你错过这班车了。','near'),
  (5.16,6.84,'rms',1.11,.97,'I know.','我知道。','near'),
  (7.18,9.97,'rms',1.11,.97,'I was waiting for you.','我在等你。','near')],
 [(.36,1.26,'kal16',1.07,1.1,'Three.','三。','race'),(1.32,2.21,'kal16',1.07,1.1,'Two.','二。','race'),
  (2.28,3.19,'kal16',1.07,1.1,'One.','一。','race'),(3.34,4.95,'kal16',1.12,1.18,'Go, go, go!','出发！','race'),
  (6.31,8.46,'awb',1.1,1.17,'Take the inside line!','切内线！','radio')],
 [(1.05,3.43,'slt',1.23,1.08,'Hey, little star!','嘿，小星星！','magic'),
  (5.37,8.38,'slt',1.23,1.06,'Let us take you home.','我们送你回家吧。','magic')],
 [(1.06,4.61,'awb',1.01,.94,'Up here, summer lasts a week.','这里的夏天，只有七天。','high'),
  (6.31,9.73,'awb',1.01,.88,'Today is the last day.','今天，是最后一天。','high')]]
def spoken(i):
    voice=np.zeros((N,2));duck=np.zeros(N)
    for at,stop,cast,pitch,tempo,phrase,zh,fxname in lines[i]:
        raw=ff('-f','lavfi','-i',f"flite=text='{phrase}':voice={cast}",'-af',f'aresample=44100,rubberband=tempo={tempo}:pitch={pitch}:pitchq=quality', '-ar',SR,'-ac',1,'-f','f32le','-')
        x=np.frombuffer(raw,dtype='f').astype(float)
        useful=np.flatnonzero(abs(x)>.008*max(abs(x)))
        x=x[max(useful[0]-400,0):useful[-1]+1200]
        maxlen=duration(stop-at-.09)
        if len(x)>maxlen:
            print('shortening',i,phrase,round(len(x)/maxlen,2))
            x=sig.resample(x,maxlen)
        x=filt(x,82,7420,2)
        if fxname in ['phone','race','radio']:
            x=filt(x,325,3450,3)
            x=np.tanh(norm(x,-5))+.038*noise(x,470,4350)
        if fxname in ['dark','wood','high']:x=filt(x,72,5400)
        if fxname=='hush':x=filt(x,154,6300)+noise(x,4300,6800)*uniform_filter1d(abs(x),1051)*.22
        x=norm(x,-18)
        x=np.tanh(x*1.63)
        x=norm(x,-17 if fxname not in ('hush','echo') else -18.6)
        x*=fades(np.arange(len(x))/SR,.004,.017)
        pan={'near':-.11 if cast=='slt' else .11,'radio':-.09,'echo':.12}.get(fxname,0)
        add(voice,at,x,pan)
        for j in range(1,4):
            if fxname in ['echo','magic','hall','radio','high']:
                lag,amt={'echo':(.35,.36),'magic':(.214,.16),'hall':(.26,.19),'radio':(.078,.13),'high':(.33,.16)}[fxname]
                add(voice,at+j*lag,filt(x,200,4650)*amt**j,.6*(-1)**j)
        duck=np.maximum(duck,ramp(T,at-.24,at)*ramp(T,at+len(x)/SR+.39,at+len(x)/SR))
    room=[.115,.061,.093,.179,.138,.139,.104,.042,.038,.111,.138][i]
    voice+=room*space(voice,room*16.4+.27,.038,240,5400)
    return voice,duck

def stamp(sec):
    return f'00:00:{sec:06.3f}'
def limit(mx):
    x=filt(mx,33,18000)
    x*=fades(T,.069,.98)[:,None]
    env=maximum_filter1d(np.max(abs(x),axis=1),size=2205)
    gain=uniform_filter1d(np.minimum(.81/np.maximum(env,.0001),1),size=1301)
    return x*gain[:,None]
def mux(src,dest,wav):
    # Both variants carry their own stereo audio for frame-accurate seeking.
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        tmp=Path(folder)/'render.mp4'
        ff('-i',src,'-f','f32le','-ar',SR,'-ac','2','-i','-','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t','12','-movflags','+faststart',tmp,raw=wav.astype('<f').tobytes())
        os.replace(tmp,dest)
def create(i):
    global events,channels,amb,rng
    rng=np.random.default_rng(18403+i)
    events=[];channels=[];amb=np.zeros((N,2))
    out=Path('dist')
    score=compose(i)
    mix=score+[.78,1.2,1.35,.92,.95,1,.82,1.26,.91,1.2,1][i]*amb
    bed=norm(mix,-19.8)
    voice,duck=spoken(i)
    dialogue=limit(bed*(1-.54*duck[:,None])+voice)
    plain=limit(bed)
    print(i,round(20*np.log10(amp(dialogue)),2),round(20*np.log10(amp(plain)),2),flush=True)
    src=out/f'{i}.mp4'
    mux(src,out/f'{i}-score.mp4',plain)
    mux(src,src,dialogue)
    captions='WEBVTT\n\n'+''.join(f'{stamp(a)} --> {stamp(b)}\n{z}\n\n' for a,b,_,_,_,_,z,_ in lines[i])
    (out/f'{i}.vtt').write_text(captions,encoding='utf-8')
if __name__=='__main__':
    for idx in (map(int,sys.argv[1:]) if len(sys.argv)>1 else range(11)):
        create(idx)
