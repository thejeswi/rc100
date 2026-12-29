import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rn
r=np.radians; v=lambda *a:np.array(a,float)
BB=v(0,0,.271); U=v(-np.cos(r(72.5)),0,np.sin(r(72.5))); N=v(np.sin(r(72.5)),0,np.cos(r(72.5)))
HT=BB+v(.376,0,.580); HB=HT-U*.165; V=v(-np.cos(r(73.5)),0,np.sin(r(73.5))); F=v(V[2],0,-V[0])
DT=HB+U*.05; a=(DT-BB); L=np.linalg.norm(a); a/=L; n=v(-a[2],0,a[0]); Y=v(0,1,0)
def meet(h): # DT edge (height h) with the rear of the head tube
    p=BB+n*h+Y*-.0135; q=HB-N*.0215; A=np.array([[a[0],-U[0]],[a[2],-U[2]]]); s=np.linalg.solve(A,(q-p)[[0,2]]); return p+a*s[0]
A=lambda x,y:(800+x/1.465,y/1.465); B=lambda x,y:(800+x/1.465,473+y/1.465)
P=[(HT,A(1337,95)),(HB,A(1364,567)),(BB+V*.505,A(122,190)),(BB+Y*-.075,B(140,520)),(v(-.419,-.045,.343),(553,548)),
   (meet(.027),A(1277,378)),(meet(-.027),A(1300,520)),(BB+V*.47,A(133,247)),(HT-U*.045,A(1345,178))]
X=np.array([p for p,_ in P]); x=np.array([q for _,q in P])
def proj(q,X):
    Xc=Rn.from_rotvec(q[:3]).apply(np.atleast_2d(X))+q[3:6]; return Xc[:,:2]/Xc[:,2:]*q[6]+[1024,473]
R0=np.array([[1,0,0],[0,0,-1],[0,1,0.]]) # cam x=X, y=-Z, z=+Y
best=None
for yaw in (-50,-30,30,50):
  for f in (1000,1500):
    q0=np.r_[(Rn.from_matrix(R0)*Rn.from_euler('z',yaw,degrees=True)).as_rotvec(),0,.3,1.3,f]
    s=least_squares(lambda q:(proj(q,X)-x).ravel(),q0,loss='soft_l1',f_scale=6)
    if (Rn.from_rotvec(s.x[:3]).apply(X)+s.x[3:6])[:,2].min()>0 and (best is None or s.cost<best.cost): best=s
q=best.x; R=Rn.from_rotvec(q[:3]).as_matrix(); C=-R.T@q[3:6]
def ray(px): d=R.T@v((px[0]-1024)/q[6],(px[1]-473)/q[6],1); return C,d
def onplane(px,p0,nn): c,d=ray(px); return c+d*np.dot(p0-c,nn)/np.dot(d,nn)
if __name__=='__main__':
    print('f',q[6],'cam',C.round(3)); print((proj(q,X)-x).round(1).tolist())
    dt=lambda X:[round(float(t)*1000,1) for t in (np.dot(X-BB,a),X[1],np.dot(X-BB,n))]
    st=lambda X:[round(float(t)*1000,1) for t in (np.dot(X-BB,F),X[1],np.dot(X-BB,V))]
    k3=lambda x,y:(1000+x*420/1100,470+y*420/1100); h1=lambda x,y:(880+x*170/1100,320+y*170/1100); h4=lambda x,y:(1190+x*120/1100,490+y*120/1100)
    print('DT frame: along, y, above axis   (box top = 23.5+)')
    for nm,pts,y in (('near wire y-37',dict(leg=(290,425),low=(65,380),bend=(60,335),along=(160,290),end=(290,215)),-.037),
                     ('mid spine y0',dict(sp0=(322,372),sp1=(600,195)),0),('far wire y+37',dict(leg=(290,385),bend=(168,300),along0=(200,250),along1=(330,185),end=(395,140)),.037),
                     ('arch y0',dict(top=(345,58),a2=(400,95)),0),('riser y-30',dict(m=(306,150),t=(312,90)),-.030)):
        for k,p in pts.items(): print(nm,k,dt(onplane(k3(*p),v(0,y,0),Y)))
    for k,p in dict(neck=(400,500),necktop=(520,370),earN=(435,225),valley=(590,225),earF=(675,105),earFb=(745,215)).items(): print('hook y0',k,dt(onplane(h4(*p),v(0,0,0),Y)))
    print('ST frame: forward, y, up')
    for y in (-.025,-.030):
        for k,p in dict(headTL=(250,150),headTR=(430,120),notchL=(235,350),notchbot=(390,630),notchR=(500,470),crease_mid=(560,900),badgeT=(430,1000),badgeB=(460,1340),edgeL=(265,700),slit=(610,1230)).items(): print('side y',y,k,st(onplane(h1(*p),v(0,y,0),Y)))
        for k,p in dict(botL=(203,190),botC=(238,208)).items(): print('side y',y,k,st(onplane(B(*p),v(0,y,0),Y)))
    for d in (.060,.070):
        for k,p in dict(topL=(520,460),topR=(738,430),midR=(765,900),stud=(650,565),badgeL=(635,1300),badgeR=(770,1255),slitTop=(735,890),slitL=(610,1200)).items(): print('front f',d,k,st(onplane(h1(*p),BB+F*d,F)))
        for k,p in dict(botC=(238,208),botR=(306,185),slit2=(262,162),slit2b=(300,95)).items(): print('front f',d,k,st(onplane(B(*p),BB+F*d,F)))
    for k,p in dict(s0=(310,110),s1=(480,45),s2=(640,60),s3=(760,180),hole=(865,305),e=(1010,480),e2=(1050,410)).items(): print('strap y0',k,st(onplane(h1(*p),v(0,0,0),Y)))
    for k,p in dict(bandTL=(140,275),bandTR=(238,258),bandB=(240,293)).items(): print('band',k,st(onplane(B(*p),v(0,-.017,0),Y)))
