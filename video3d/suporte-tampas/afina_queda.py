"""Procura sozinho os números da queda (cena A) em que nenhuma tampa atravessa outra nem o armário. Uso, dentro desta pasta: python3 afina_queda.py 1"""
import sys,math,random
sys.path.insert(0,'.')
import cena as C, numpy as np
F=C.Filme()
an=np.linspace(0,math.tau,72,endpoint=False)
def nota(det=False):
    V=C.V;tot=0;L=[]
    for f in range(0,62):
        t=f/30
        F.tomadaA(t)
        Q=np.array(F.s1.r.rotation_quaternion.to_matrix());T=np.array(F.s1.r.location)
        P=[];n=[]
        for c in F.tampas:
            R=np.array(c.r.rotation_quaternion.to_matrix());l=np.array(c.r.location)
            pts=np.concatenate([np.c_[r*c.raio*np.cos(an),r*c.raio*np.sin(an),0*an+z] for r,z in((1,0),(.7,.13*c.raio),(.3,.17*c.raio+.02))])
            P.append((pts@R.T+l)@Q.T+T);n.append((Q@R,Q@l+T,c.raio))
        for i in range(6):
            voa=V['t0']+V['dt']*(5-i)-V['desl']-V['cai']<t<V['t0']+V['dt']*(5-i)
            if voa:
                w=P[i];m=(w[:,1]>-.75)&(w[:,2]>2.34)&(w[:,2]<2.45)
                if m.any(): tot+=(w[m,1]+.75).max(); L.append((f,i,'arm',round((w[m,1]+.75).max(),2)))
            for j in range(6):
                if j==i: continue
                vj=V['t0']+V['dt']*(5-j)-V['desl']-V['cai']<t<V['t0']+V['dt']*(5-j)
                if not(voa or vj): continue
                R,l,ra=n[j];q=(P[i]-l)@R
                rr=np.hypot(q[:,0],q[:,1]);sup=(.17*ra+.02)*np.sqrt(np.clip(1-(rr/ra)**2,0,1))
                s=q[:,2]-sup
                a=(rr<ra*.95)
                # cruza se os pontos da mesma tampa estão dos dois lados dentro do raio
                if (a&(s>.03)).any() and (a&(s<-.03)).any():
                    pen=min(s[a].max(),-s[a].min());tot+=pen*.6;L.append((f,i,j,round(pen,2)))
    return (tot,L) if det else tot
if __name__=="__main__":
    rnd=random.Random(int(sys.argv[1]));C.V['pulo']=.16;best=nota();bv=dict(C.V);print(best)
    lim=dict(t0=(.45,.6),dt=(.27,.31),desl=(.24,.46),cai=(.36,.46),yf=(.0,.6),ye=(1,1.8),pulo=(.08,.17),ze=(1.6,2.2),r0=(.2,1.0),r1=(.35,.85))
    import time;t0=time.time()
    while time.time()-t0<270:
        v=dict(bv)
        for k in rnd.sample(list(lim),rnd.choice((1,2,3))):
            a,b=lim[k];v[k]=min(b,max(a,bv[k]+rnd.gauss(0,.25)*(b-a)))
        if v['t0']+5*v['dt']>2.0: continue
        C.V.update(v);x=nota()
        if x<best: best,bv=x,v
    C.V.update(bv);print(best,{k:round(x,3) for k,x in bv.items()});print(nota(True)[1])
