"""Smelter site study (2026-12-12): three candidate sites for the Mount Royal smelter and their approach tracks, drawn on the
in-game terrain with profiles. Sketch geometry only (fillet polylines, straight-line grades), nothing goes into Data/Map.json.
usage (from the mod folder): python lore/wellington/smelter_sites.py   -> lore/wellington/smelter-site*.jpg"""
import sys,os,json,math,numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
os.environ.setdefault('UW_PRISTINE',ROOT+'/Terrain')
sys.path.insert(0,ROOT+'/lore/terrain-survey');from gameground import Ground
M=json.load(open(ROOT+'/Data/Map.json',encoding='utf-8'));N=M['graph']['nodes'];SEG=M['graph']['segments']
ml=sorted([k for k in N if k.startswith('N-ml-')],key=lambda k:int(k.rsplit('-',1)[1]))
MP=np.array([[N[k]['position'][0],N[k]['position'][2],N[k]['position'][1]] for k in ml[:200]])
MS=np.array([int(k.rsplit('-',1)[1]) for k in ml[:200]])/1000.
G=Ground(-59000,-73300,-55500,-69000,res=1)
def main(km,off=0.0):
    """point on the main at km, off m to the right of northbound (+ east-ish)"""
    x=np.interp(km,MS,MP[:,0]);z=np.interp(km,MS,MP[:,1]);y=np.interp(km,MS,MP[:,2])
    x2=np.interp(km+.01,MS,MP[:,0]);z2=np.interp(km+.01,MS,MP[:,1]);u=np.array([x2-x,z2-z]);u/=np.linalg.norm(u)
    r=np.array([u[1],-u[0]])   # right of northbound
    return np.array([x,z])+off*r,y
def fillet(wp,R,step=4.0):
    """polyline through waypoints with circular fillets of radius R (scalar or per-vertex)"""
    wp=[np.array(p,float) for p in wp];Rs=R if isinstance(R,(list,tuple)) else [R]*len(wp)
    out=[wp[0]];rad=[]
    for i in range(1,len(wp)-1):
        a,b,c=wp[i-1],wp[i],wp[i+1];u=(b-a)/np.linalg.norm(b-a);v=(c-b)/np.linalg.norm(c-b)
        th=math.acos(np.clip(u@v,-1,1))
        if th<1e-3: out.append(b);continue
        r=Rs[i];T=r*math.tan(th/2);p0=b-u*T;p1=b+v*T
        s=np.sign(u[0]*v[1]-u[1]*v[0]);nrm=np.array([-u[1],u[0]])*s;cen=p0+nrm*r
        a0=math.atan2(*(p0-cen)[::-1]);a1=math.atan2(*(p1-cen)[::-1])
        da=(a1-a0+math.pi)%(2*math.pi)-math.pi;n=max(2,int(abs(da)*r/step))
        out+= [cen+r*np.array([math.cos(a0+da*k/n),math.sin(a0+da*k/n)]) for k in range(n+1)];rad.append(r)
    out.append(wp[-1]);P=np.array(out)
    # resample
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];s=np.arange(0,d[-1],step)
    return np.c_[np.interp(s,d,P[:,0]),np.interp(s,d,P[:,1])],s,min(rad) if rad else None
def profile(P,s,ctrl):
    """rail height: piecewise linear in s through ctrl [(s,y)] ('end' = s[-1])"""
    cs=[c[0] if c[0]!='end' else s[-1] for c in ctrl];ys=[c[1] for c in ctrl]
    y=np.interp(s,cs,ys);g=G(P[:,0],P[:,1]);return y,g
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.patches import Polygon,FancyArrow
from matplotlib.lines import Line2D
OUT=os.path.dirname(os.path.abspath(__file__))
plan=json.load(open(ROOT+'/lore/wellington/plan.json'));osm=json.load(open(ROOT+'/lore/wellington/osm-site.json'))
def P2(k,o): return tuple(main(k,o)[0])
def par(P,off):                      # offset a polyline (+ = right of travel)
    d=np.gradient(P,axis=0);d/=np.linalg.norm(d,axis=1)[:,None];return P+off*np.c_[d[:,1],-d[:,0]]
def seg(P,s,a,b): m=(s>=a)&(s<=b);return P[m]
C={}
# ---- A: west valley, bench toe beside the main -----------------------------------------------------------------------
wp=[P2(1.95,0),P2(1.82,-45),P2(1.58,-105),P2(1.30,-96),P2(1.02,-105)]
P,s,r=fillet(wp,[0,200,250,400,0]);y0=main(1.95)[1]
y,g=profile(P,s,[(0,y0),(250,1670.6),('end',1670.6)])
L=s[-1];C['A']=dict(name='A. West valley: on the bench toe beside the main',P=P,s=s,y=y,g=g,r=r,tre=(L-300,L),run=(L-640,L-320),runside=+1,
  jct=('main km 1.95',P[0]),
  plant=[P2(1.38,-90),P2(1.03,-98),P2(1.03,-22),P2(1.38,-22)],
  rg=[(-57850,-72352),(-57700,-72200),(-57560,-71950),(-57450,-71680),(-57390,-71560),P2(1.15,-45)],rgy=(1653,1664),
  view=(-57900,-56950,-72420,-70300))
# ---- B: the draw (the original site), new connector across the fan ---------------------------------------------------
wp=[P2(2.45,0),P2(2.30,70),(-57000,-70330),(-56550,-70470),(-56250,-70700),(-56205,-71000),(-56200,-71750)]
P,s,r=fillet(wp,[0,250,250,250,250,250,0]);L=s[-1]
y,g=profile(P,s,[(0,main(2.45)[1]),(1350,1674.0),(L-300,1661.5),('end',1661.5)])
pl=[f for f in plan['features'] if f['name'].startswith('Mount Royal')][0]
x,z,w,l=pl['x'],pl['z'],pl['w'],pl['l']
C['B']=dict(name='B. The draw (the 2026-12-09 site), with a connector across the fan',P=P,s=s,y=y,g=g,r=r,tre=(L-300,L),run=(L-700,L-380),runside=-1,
  jct=('main km 2.45',P[0]),plant=[(x-l/2,z-w/2),(x+l/2,z-w/2),(x+l/2,z+w/2),(x-l/2,z+w/2)],
  rg=[tuple(p) for p in [t for t in plan['tracks'] if t['name'].startswith('Rio Grande smelter')][0]['points']],rgy=None,
  view=(-57800,-55600,-72600,-69700))
# ---- C: the bench nose above the Rio Grande, west end of town ---------------------------------------------------------
wp=[P2(0.97,0),P2(0.85,-30),(-57450,-71640),(-57700,-71770),(-57960,-71850),(-58040,-71950),(-57905,-72170)]
P,s,r=fillet(wp,[0,150,150,200,150,120,0]);L=s[-1]
y,g=profile(P,s,[(0,main(0.97)[1]),(480,1667.0),('end',1667.0)])
T0=np.array((-58040,-71950.));T1=np.array((-57905,-72170.));t=(T1-T0)/np.linalg.norm(T1-T0);nr=np.array([t[1],-t[0]])  # right of SSE travel = WSW (toward RG)
C['C']=dict(name='C. The bench nose above the Rio Grande, west end of town',P=P,s=s,y=y,g=g,r=r,tre=(L-300,L),run=(500,820),runside=+1,
  jct=('main km 0.97',P[0]),plant=[tuple(T0+18*nr),tuple(T1+18*nr),tuple(T1+95*nr-40*t),tuple(T0+110*nr+40*t)],
  rg=None,rgsid=True,view=(-58400,-57000,-72500,-71300))
for k,c in C.items():
    m=(c['s']>=c['tre'][0]);h=c['y']-c['g'];gr=np.diff(c['y'])/np.diff(c['s'])*100
    c['stats']=dict(length=c['s'][-1],minR=c['r'],maxgrade=gr.max(),mingrade=gr.min(),trestle_h=(h[m].min(),h[m].max()),
                    cut=-h[~m].min(),fill=h[~m].max())
    print(k,{a:(np.round(b,1) if not isinstance(b,tuple) else tuple(np.round(b,1))) for a,b in c['stats'].items()})
# RG spur for A: ground
c=C['A'];Pr,sr,_=fillet(c['rg'],[0,150,200,200,200,0]);c['rgP']=Pr;c['rgs']=sr;c['rgyy']=np.interp(sr,[0,sr[-1]],c['rgy']);c['rgg']=G(Pr[:,0],Pr[:,1])
print('A RG spur len %.0f grade %.2f%% cut %.1f fill %.1f'%(sr[-1],(c['rgy'][1]-c['rgy'][0])/sr[-1]*100,(c['rgg']-c['rgyy']).max(),(c['rgyy']-c['rgg']).max()))
# C: RG siding alongside the plant
rgt=[t for t in plan['tracks'] if t['name'].startswith('Rio Grande main')][0];R_=np.array(rgt['points'])
COL={'A':'#d4006a','B':'#008a5a','C':'#e07000'}

def base(ax,X0,X1,Z0,Z1,res,ci):
    G2=Ground(X0,Z0,X1,Z1,res=res);XX=np.arange(X0,X1,res);ZZ=np.arange(Z1,Z0,-res)
    gx,gz=np.meshgrid(XX,ZZ);h=G2(gx.ravel(),gz.ravel()).reshape(gx.shape)
    ax.imshow(LightSource(315,35).shade(h,cmap=plt.cm.gist_earth,vert_exag=7,blend_mode='soft',dx=res,dy=res,vmin=np.nanmin(h)-40,vmax=np.nanmax(h)+10),extent=[X0,X1,Z0,Z1],alpha=.9)
    lo=math.floor(np.nanmin(h)/ci)*ci
    ax.contour(XX,ZZ,h,levels=np.arange(lo,np.nanmax(h),ci),colors='k',linewidths=0.25,alpha=.4)
    c2=ax.contour(XX,ZZ,h,levels=np.arange(lo,np.nanmax(h),ci*5),colors='k',linewidths=0.6,alpha=.7);ax.clabel(c2,fmt='%d m',fontsize=7)
    for w in osm['ways']:
        p=np.array(w['points'])
        if w['kind']=='river': ax.plot(p[:,0],p[:,1],color='#2a6fdb',lw=3,alpha=.9)
    for t in plan['tracks']:
        if 'Smelter' in t['name'] or t['name'].startswith('Rio Grande smelter') or t['name'].startswith('Main line, as located'): continue
        p=np.array(t['points']);ax.plot(p[:,0],p[:,1],color='#505050' if t['kind']=='sg' else '#b00000',lw=1.6 if t['kind'] in('main','sg') else 0.9)
    ax.plot(MP[:,0],MP[:,1],color='#b00000',lw=3)
    for k in ml[:200]:
        st=int(k.rsplit('-',1)[1])
        p=N[k]['position']
        if st%500<50 and X0<p[0]<X1 and Z0<p[2]<Z1:
            ax.plot(p[0],p[2],'o',color='#b00000',ms=3);ax.annotate(f'km {st/1000:.1f}',(p[0],p[2]),xytext=(5,-3),textcoords='offset points',fontsize=7,color='#800000')
    tw=[f for f in plan['features'] if f['name']=='Town of Wellington'][0]
    ax.add_patch(Polygon([(tw['x']-tw['w']/2,tw['z']-tw['l']/2),(tw['x']+tw['w']/2,tw['z']-tw['l']/2),(tw['x']+tw['w']/2,tw['z']+tw['l']/2),(tw['x']-tw['w']/2,tw['z']+tw['l']/2)],
             fc=(1,1,1,.15),ec='0.3',ls='--',hatch='..',lw=.6))
    ax.set_xlim(X0,X1);ax.set_ylim(Z0,Z1);ax.set_aspect('equal')

def draw(ax,k,c,lab=True,lw=2.6):
    col=COL[k];P,s=c['P'],c['s']
    ax.plot(P[:,0],P[:,1],color=col,lw=lw,solid_capstyle='butt',zorder=5)
    T=seg(P,s,*c['tre']);ax.plot(T[:,0],T[:,1],color='k',lw=lw+3.5,zorder=4);ax.plot(T[:,0],T[:,1],color='#f4d27a',lw=lw+1,zorder=5)
    Rr=par(seg(P,s,*c['run']),4.5*c['runside']);ax.plot(Rr[:,0],Rr[:,1],color=col,lw=lw*.6,zorder=5)
    ax.add_patch(Polygon(c['plant'],fc='#c9a46a',ec='k',lw=.8,alpha=.85,zorder=3,hatch='///'))
    if c.get('rgP') is not None: ax.plot(c['rgP'][:,0],c['rgP'][:,1],color='#505050',lw=1.8,ls=(0,(4,2)),zorder=4)
    elif c.get('rg'): p=np.array(c['rg']);ax.plot(p[:,0],p[:,1],color='#505050',lw=1.8,ls=(0,(4,2)),zorder=4)
    if c.get('rgsid'):
        d=np.hypot(R_[:,0]-np.mean(np.array(c['plant'])[:,0]),R_[:,1]-np.mean(np.array(c['plant'])[:,1]));m=d<230
        Sd=par(R_[m],-14);ax.plot(Sd[:,0],Sd[:,1],color='#505050',lw=1.8,ls=(0,(4,2)),zorder=4)
    ax.plot(*c['jct'][1],'o',ms=7,mfc='w',mec=col,mew=2,zorder=6)
    if lab:
        cx,cz=np.mean(np.array(c['plant']),axis=0)
        ax.annotate(k,(cx,cz),fontsize=16,weight='bold',color=col,ha='center',va='center',zorder=7,bbox=dict(fc='w',ec=col,lw=1.5,alpha=.9,pad=2))

def legend(ax):
    ax.legend(handles=[Line2D([],[],color='#b00000',lw=3,label='3 ft main line (Data/Map.json) and Wellington plan'),
        Line2D([],[],color='#505050',lw=1.6,label='Rio Grande (standard gauge)'),
        Line2D([],[],color='#505050',lw=1.8,ls=(0,(4,2)),label='Rio Grande smelter spur / siding (coke in, copper out)'),
        Line2D([],[],color='k',lw=1,label='3 ft smelter spur (colour per site), thin = run-around'),
        Line2D([],[],color='#f4d27a',lw=5,label='Ore trestle and bins, 300 m'),
        matplotlib.patches.Patch(fc='#c9a46a',ec='k',hatch='///',label='Smelter plant'),
        Line2D([],[],color='#2a6fdb',lw=3,label='Price River')],loc='lower right',fontsize=8,framealpha=.9)
def wind(ax,x,z,L=250):
    b=math.radians(240+180);ax.add_patch(FancyArrow(x,z,L*math.sin(b),L*math.cos(b),width=18,head_width=60,head_length=70,fc='#3060a0',ec='none',alpha=.8,zorder=8))
    ax.annotate('wind from 240°\n(src/Weather.cs)\nsmoke drifts NE',(x,z),xytext=(-10,-30),textcoords='offset points',fontsize=8,color='#3060a0',ha='right')

# overview
fig,ax=plt.subplots(figsize=(15,15.5),dpi=110)
base(ax,-58500,-55600,-72700,-69700,2.5,2)
for k,c in C.items(): draw(ax,k,c)
wind(ax,-56350,-70050);legend(ax)
ax.set_title('Wellington smelter: three candidate sites and their approach tracks (on the in-game terrain; OSM river (c) OpenStreetMap contributors)',fontsize=11)
fig.tight_layout();fig.savefig(OUT+'/smelter-sites.jpg',pil_kwargs={'quality':88});plt.close(fig)

for k,c in C.items():
    X0,X1,Z0,Z1=c['view'];asp=(Z1-Z0)/(X1-X0)
    fig=plt.figure(figsize=(13,13*asp*0.95+4.2),dpi=110)
    gs=fig.add_gridspec(2,1,height_ratios=[13*asp*0.95,3.4])
    ax=fig.add_subplot(gs[0]);base(ax,X0,X1,Z0,Z1,1.0,1);draw(ax,k,c,lw=3);legend(ax)
    for j,(lbl,sv) in enumerate([('junction',0),('run-around',c['run'][0]),('trestle',c['tre'][0]),('bumper',c['s'][-1])]):
        i=np.searchsorted(c['s'],sv);i=min(i,len(c['s'])-1)
        ax.annotate(f"{lbl}\n{c['y'][i]:.0f} m",c['P'][i],xytext=(8,8),textcoords='offset points',fontsize=8,zorder=9,bbox=dict(fc='w',ec='0.4',lw=.5,alpha=.9))
    ax.set_title(c['name'],fontsize=12)
    a2=fig.add_subplot(gs[1]);s=c['s']
    a2.fill_between(s,c['g'].min()-5,c['g'],color='#c8b48a',alpha=.8,label='ground (pre-carve)')
    a2.plot(s,c['y'],color=COL[k],lw=2.2,label='rail, 3 ft spur')
    a2.axvspan(*c['tre'],color='#f4d27a',alpha=.6,label='ore trestle');a2.axvspan(*c['run'],color=COL[k],alpha=.12,label='run-around')
    a2.set_xlim(0,s[-1]);a2.set_ylim(min(c['g'].min(),c['y'].min())-4,max(c['g'].max(),c['y'].max())+4)
    a2.set_xlabel('m from the junction on the main');a2.set_ylabel('m');a2.grid(alpha=.3);a2.legend(fontsize=8,loc='upper right',ncol=4)
    st=c['stats'];a2.set_title(f"length {st['length']:.0f} m, sharpest curve R {st['minR']:.0f}, steepest {st['maxgrade']:+.1f}% / {st['mingrade']:+.1f}%, "
        f"trestle {st['trestle_h'][0]:.0f}-{st['trestle_h'][1]:.0f} m above ground, worst cut {st['cut']:.0f} m, fill {st['fill']:.0f} m (outside the trestle)",fontsize=9)
    fig.tight_layout();fig.savefig(OUT+f'/smelter-site-{k.lower()}.jpg',pil_kwargs={'quality':88});plt.close(fig)
