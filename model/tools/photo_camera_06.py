"""Solve the camera of photo 06 (saddle, from the right rear) and read saddle, post and tail light positions in mm."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rn
v=lambda *a:np.array(a,float); r=np.radians
BB=v(0,0,.271); V=v(-np.cos(r(73.5)),0,np.sin(r(73.5))); F=v(V[2],0,-V[0]); ST=BB+V*.505
HT=BB+v(.376,0,.580); U=v(-np.cos(r(72.5)),0,np.sin(r(72.5))); TTF=HT-U*.045; TTR=BB+V*.470
j=BB+V*.492+v(0,-.020,0); d=v(-.419,-.0675,.343)
f1=lambda x,y:(440+.48*x,1140+.48*y); f2=lambda x,y:(.48*x,1480+.48*y); f3=lambda x,y:(460+.48*x,1480+.48*y)
P=[(ST+V*.0095,f1(245,90)),(j+(d-j)*.17+v(0,-.0105,0),f1(69,416)),(v(-.373,-.0655,.318),f2(212,440)),(d+(j-d)/np.linalg.norm(j-d)*.036,f2(100,315)),
   (BB+v(0,-.075,0),f3(460,722)),(BB+v(.081,-.048,0),f3(730,650)),(BB+v(-.081,-.048,0),f3(200,610))]
X=np.array([p for p,_ in P]); x=np.array([q for _,q in P])
def proj(q,X):
    c=Rn.from_rotvec(q[:3]).apply(np.atleast_2d(X))+q[3:6]; return c[:,:2]/c[:,2:]*q[6]+[473,1024]
c1=lambda x,y:(20+.6385*x,600+.6385*y)
# saddle points from the maker's side view: mm forward of the tail, y, above the rail centre; its pose (x, z, pitch) is solved too
SAD=[((1,-36,52),c1(18,235)),((280,0,27),c1(1270,330)),((84,-67,2),c1(330,523)),((193,-25,42),c1(935,300)),((224,-24,41),c1(1085,310)),((212,0,52),c1(1010,232)),((174,-22,0),c1(790,455)),((262,-14,15),c1(1115,420))]
def sad(q,p):
    c,s_=np.cos(q[9]),np.sin(q[9]); p=np.array(p,float)*.001; return v(q[7]+p[0]*c+p[2]*s_,p[1],q[8]-p[0]*s_+p[2]*c)
def res(q):
    a=(proj(q,X)-x).ravel(); l=[]
    for A,B,p in ((BB,ST,f1(365,600)),(TTR,TTF,f1(1000,203))):
        s,t=proj(q,np.array([A,B])); n=(t-s)/np.hypot(*(t-s)); l.append(np.dot(v(-n[1],n[0]),np.array(p)-s))
    b=(proj(q,np.array([sad(q,p) for p,_ in SAD]))-np.array([w for _,w in SAD])).ravel()
    return np.r_[a,l,b*.7,q[9]*150,(q[6]-1500)/60]
R0=np.array([[1,0,0],[0,0,-1],[0,1,0.]]); best=None
for yaw in (-40,-20,0,20,40):
  for pit in (0,25,50):
    for f in (1200,1600):
      for dist in (.9,1.5):
        R=Rn.from_euler('x',pit,degrees=True)*Rn.from_matrix(R0)*Rn.from_euler('z',yaw,degrees=True)
        t=v(0,0,dist)-R.apply(v(-.15,0,.6))
        s=least_squares(res,np.r_[R.as_rotvec(),t,f,-.30,.90,0],loss='soft_l1',f_scale=6)
        if (Rn.from_rotvec(s.x[:3]).apply(X)+s.x[3:6])[:,2].min()>0 and (best is None or s.cost<best.cost): best=s
q=best.x; R=Rn.from_rotvec(q[:3]).as_matrix(); C=-R.T@q[3:6]
def at(px,y):
    e=R.T@v((px[0]-473)/q[6],(px[1]-1024)/q[6],1); return C+e*(y-C[1])/e[1]
if __name__=='__main__':
    print('f',q[6].round(),'cam',C.round(3),'cost',best.cost); print(res(q).round(1)); print('saddle tail x-ST %.1f  rail z-ST %.1f  pitch %.1f deg (nose down +)'%((q[7]-ST[0])*1000,(q[8]-ST[2])*1000,np.degrees(q[9])))
    c2=lambda x,y:(250+.4667*x,840+.4667*y); d1=lambda x,y:(370+.1818*x,840+.1818*y)
    def show(n,p,y): w=at(p,y)-ST; print(f'{n:16s} y{y*1000:4.0f}  x-ST {w[0]*1000:7.1f}  z-ST {w[2]*1000:7.1f}   along post {np.dot(w,V)*1000:6.1f} fwd {np.dot(w,F)*1000:6.1f}')
    for n,p,y in [('tail lobe',c1(18,235),-.038),('nose tip',c1(1270,330),0),('wing bottom',c1(330,523),-.066),('fischer start',c1(935,300),-.026),('fischer end',c1(1085,310),-.024),
      ('slot rear',c1(405,190),0),('slot front',c1(1010,232),0),('rail at clamp',d1(610,300),-.022),('rail kink',d1(790,265),-.022),('clamp rear',d1(105,350),-.030),('clamp front',d1(610,330),-.030),
      ('rod top',d1(640,60),0),('rod bottom',d1(615,250),0),('head low rear',d1(250,490),-.015),('neck joint',d1(560,570),0),('shoulder',d1(890,420),0),
      ('light rear top',c2(50,245),-.014),('light front top',c2(410,270),-.014),('light front bot',c2(410,415),-.014),('light rear bot',c2(60,385),-.014),('band',c2(575,440),0),('knob',c2(435,510),-.018),('collar top',c2(645,690),0),('collar bolt',c2(560,778),-.018)]: show(n,p,y)
