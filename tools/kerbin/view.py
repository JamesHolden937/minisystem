#!/usr/bin/env python3
"""Pictures of the space center region with greenery and ground materials (CUDA ray marching), without KSP. Run region.py first.

  .venv/bin/python tools/kerbin/view.py [name ..]      names: map, compare, snow (the range with and without), and the views in VIEWS (default: all) -> logs/procKerbin/<name>.png, sheet.png
A view is (km east, km north, search radius: the camera goes to the most prominent spot within so many km, metres above ground, heading, pitch, field of view, sun heading, sun height, caption). Trees stand only within 7 km; further off a wood is colour.
The colours are for judging the look: in the game they become vertex colours, Parallax textures and scatters."""
import os
import subprocess
import sys

import cupy as cp
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = f"{os.path.dirname(os.path.dirname(HERE))}/logs/procKerbin"
FAR = (-430000., -290000., 9375, 64.)      # x0, y0, pixels, metres
VIEWS = {
    "center": (4, -4, 0, 700, 296, -8, 58, 215, 38, "Over the space center's plain, looking west-northwest"),
    "hill": (-6, 2, 0, 90, 296, -3, 58, 215, 35, "The lone hill, 8 km ahead, from the edge of the plain"),
    "meadows": (-55, 25, 9, 45, 262, -7, 64, 205, 34, "Grasslands, 60 km west"),
    "woods": (-95, -95, 9, 60, 330, -7, 64, 215, 36, "Grasslands and woods below the southern range"),
    "highlands": (-215, 45, 12, 70, 40, -8, 64, 300, 32, "Highlands"),
    "range": (-118, -20, 9, 160, 238, -3, 60, 160, 38, "The western range from its foothills"),
    "peaks": (-160, -45, 7, 90, 300, -11, 66, 225, 36, "Among the peaks"),
    "coast": (14, 58, 3, 130, 236, -9, 64, 165, 38, "Beach 55 km north of the space center"),
    "headland": (90, 126, 4, 260, 318, -11, 64, 215, 38, "Inlet, 160 km northeast"),
    "lagoon": (-58, -62, 0, 500, 150, -11, 64, 250, 38, "Sand bar and lagoon, 85 km southwest"),
    "steppe": (-272, -30, 3, 200, 250, -9, 64, 215, 34, "From meadow over dry grass to the desert, 270 km west"),
    "desert": (-350, -30, 10, 90, 175, -7, 64, 265, 26, "Desert, on the west coast"),
}

CODE = r"""
#define V3 float3
#define F_ __device__ __forceinline__
F_ V3 v(float a,float b,float c){return make_float3(a,b,c);} F_ V3 operator+(V3 a,V3 b){return v(a.x+b.x,a.y+b.y,a.z+b.z);} F_ V3 operator-(V3 a,V3 b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
F_ V3 operator*(V3 a,float s){return v(a.x*s,a.y*s,a.z*s);} F_ V3 operator*(V3 a,V3 b){return v(a.x*b.x,a.y*b.y,a.z*b.z);} F_ float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
F_ V3 unit(V3 a){return a*(1/sqrtf(dot(a,a)+1e-20f));} F_ V3 lerp(V3 a,V3 b,float t){return a+(b-a)*t;} F_ float mixf(float a,float b,float t){return a+(b-a)*t;}
F_ float sat(float x){return x<0?0:x>1?1:x;} F_ float sm(float a,float b,float x){float t=sat((x-a)/(b-a));return t*t*(3-2*t);}
F_ unsigned hs(int x,int y,unsigned s){unsigned h=(unsigned)x*73856093u^(unsigned)y*19349663u^s*2654435761u;h^=h>>15;h*=0x7feb352du;h^=h>>14;h*=0x846ca68bu;h^=h>>16;return h;}
F_ float u1(unsigned h){return (h>>8)*(1.f/16777216);}
F_ float gd(int i,int j,unsigned s,float f,float g){float a=u1(hs(i,j,s))*6.2831853f;return cosf(a)*f+sinf(a)*g;}
F_ float vn(float x,float y,unsigned s){float X=floorf(x),Y=floorf(y),f=x-X,g=y-Y;int i=(int)X,j=(int)Y;float a=f*f*f*(f*(f*6-15)+10),b=g*g*g*(g*(g*6-15)+10);
  return sat(.5f+.85f*mixf(mixf(gd(i,j,s,f,g),gd(i+1,j,s,f-1,g),a),mixf(gd(i,j+1,s,f,g-1),gd(i+1,j+1,s,f-1,g-1),a),b));}
F_ float fbm(float x,float y,int o,unsigned s){float r=0,a=.5f,n=0;for(int k=0;k<o;k++){r+=a*vn(x,y,s+k);n+=a;a*=.5f;float t=x*1.6f-y*1.2f;y=x*1.2f+y*1.6f;x=t;}return r/n;}
struct P{float cx,cy,cz,fx,fy,fz,rx,ry,rz,ux,uy,uz,tanx,tany,sx,sy,sz,nx0,ny0,ndx,wx0,wy0,ortho,plain,bare;int w,h,aa,fn,nn,wn;float fx0,fy0,fdx,maxh;};
F_ float bil(const float*g,int n,float u,float w){u-=.5f;w-=.5f;u=fminf(fmaxf(u,0),n-1.001f);w=fminf(fmaxf(w,0),n-1.001f);int i=(int)u,j=(int)w;u-=i;w-=j;const float*q=g+(size_t)j*n+i;return (q[0]*(1-u)+q[1]*u)*(1-w)+(q[n]*(1-u)+q[n+1]*u)*w;}
struct G{const float*far_,*near_,*wt;const P*p;
  F_ float h(float x,float y)const{float u=(x-p->nx0)/p->ndx,w=(y-p->ny0)/p->ndx;if(u>2&&w>2&&u<p->nn-2&&w<p->nn-2){float a=bil(near_,p->nn,u,w),e=fminf(fminf(u,p->nn-u),fminf(w,p->nn-w))/(p->nn*.06f);if(e>=1)return a;return mixf(bil(far_,p->fn,(x-p->fx0)/p->fdx,(y-p->fy0)/p->fdx),a,e);}
    return bil(far_,p->fn,(x-p->fx0)/p->fdx,(y-p->fy0)/p->fdx);}
  F_ float cell(float x,float y)const{float u=(x-p->nx0)/p->ndx,w=(y-p->ny0)/p->ndx;return (u>2&&w>2&&u<p->nn-2&&w<p->nn-2)?p->ndx:p->fdx;}
  F_ float w(int k,float x,float y)const{return bil(wt+(size_t)k*p->wn*p->wn,p->wn,(x-p->wx0)/576,(y-p->wy0)/576);}
  F_ V3 grad(float x,float y,float e)const{return v((h(x+e,y)-h(x-e,y))/(2*e),(h(x,y+e)-h(x,y-e))/(2*e),0);} };
// how dry a place is, 0 green .. 1 bare sand; drier on slopes and in patches, so that no border is a line or a smear
F_ float arid(const G&g,float x,float y){float d=g.w(10,x,y);if(d<=.02f||d>=.98f)return d;float k=4*d*(1-d);return sat(d+k*(.55f*(fbm(x/2600,y/2600,4,101)-.5f)+.30f*(fbm(x/310,y/310,3,103)-.5f)));}
// how wooded a place is, 0..1: woods in patches, thicker in valleys and highlands, none on cliffs, beaches, above the tree line or by the space center
F_ float wood(const G&g,float x,float y,float z,float slope){
  if(z<5)return 0;float n=.5f+.95f*(.40f*(fbm(x/15000,y/15000,2,9)-.5f)+.42f*(fbm(x/4200,y/4200,3,11)-.5f)+.30f*(fbm(x/620,y/620,3,17)-.5f)+.05f*sm(.12f,.35f,slope));
  float dr=arid(g,x,y),t=.535f*g.w(0,x,y)+.475f*g.w(1,x,y)+.44f*g.w(2,x,y)+.58f*g.w(7,x,y)+.54f*(g.w(3,x,y)+g.w(4,x,y));t-=.05f*(g.w(8,x,y)-.5f);t+=.45f*sm(.10f,.50f,dr);
  float line=1750+500*(fbm(x/2500,y/2500,3,23)-.5f)*2;
  return fmaxf(sm(t-.012f,t+.03f,n),.035f*sm(.08f,.2f,dr)*sm(.62f,.45f,dr))*(1-sm(.62f,.85f,slope))*(1-sm(line-120,line+80,z))*sm(5000,8000,sqrtf(x*x+y*y));}
// trees: one per 11 m cell. Returns the canopy's height above ground, and the tree's tint and shape
F_ float tree(float x,float y,float dens,float con,float*tint,float*frac,V3*nn){float best=0;int I=(int)floorf(x/11),J=(int)floorf(y/11);
  for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){unsigned h=hs(I+i,J+j,5);if(u1(h)>dens*1.05f)continue;unsigned k=h*2246822519u;k^=k>>13;unsigned m=k*3266489917u;m^=m>>16;float q=u1(k);
    float tx=(I+i+.15f+.7f*u1(m))*11,ty=(J+j+.15f+.7f*u1(m*668265263u))*11,H=9+10*q;bool c=u1(k*374761393u)<con;float r=c?2.6f+1.6f*q:4.2f+2.8f*q;float dx=x-tx,dy=y-ty,d=sqrtf(dx*dx+dy*dy)/r;if(d>=1)continue;
    if(!c)d*=.86f+.30f*vn(x*.55f,y*.55f,h&255);if(d>=1)continue;float z=c?H*1.25f*(1-d*.97f):H*(.10f+.90f*powf(1-d*d*d,.62f));if(z>best){best=z;*tint=u1(k*2654435761u);*frac=z/(H*(c?1.25f:1));float s=c?1.0f:d/sqrtf(1.02f-d*d)*.9f;*nn=unit(v(dx/(d*r+.01f)*s,dy/(d*r+.01f)*s,c?.55f:1.f));if(c)*tint=-*tint;}}
  return best;}
F_ V3 sky(V3 d,V3 s){float z=fmaxf(d.z,0);V3 c=lerp(v(.36f,.60f,.95f),v(.05f,.18f,.60f),1-expf(-3.8f*z));float k=fmaxf(dot(d,s),0);return c+v(1,.85f,.6f)*(.10f*powf(k,8)+.35f*powf(k,180));}
F_ float shadow(const G&g,float x,float y,float z,V3 s,float t0){float r=1;for(float t=t0;t<26000;){float gap=z+s.z*t-g.h(x+s.x*t,y+s.y*t);r=fminf(r,1+gap/(t*.022f+1));if(r<=0||z+s.z*t>g.p->maxh)break;t+=fmaxf(t*.05f,g.cell(x+s.x*t,y+s.y*t)*.8f);}return sat(r);}
F_ V3 ground(const G&g,float x,float y,float z,V3 sun,float dist,float px,V3 d,float canopy,float tint,float frac,V3 tn){
  float e=fmaxf(g.cell(x,y),px);V3 gr=g.grad(x,y,e);float slope=sqrtf(gr.x*gr.x+gr.y*gr.y);float wG=g.w(0,x,y),wH=g.w(1,x,y),wM=g.w(2,x,y),wD=g.w(3,x,y),wB=g.w(4,x,y),wS=g.w(7,x,y),wet=g.w(8,x,y);
  float n1=fbm(x/1900,y/1900,3,31),n2=fbm(x/260,y/260,3,37),n3=px<12?fbm(x/23,y/23,3,41):.5f,n4=px<1.2f?fbm(x/1.7f,y/1.7f,3,43):.5f;
  V3 mead=lerp(v(.070f,.205f,.018f),v(.185f,.345f,.040f),sat(.5f+2.0f*(n1-.5f)+1.1f*(n2-.5f)));mead=lerp(mead,v(.27f,.34f,.065f),.40f*sm(.55f,.75f,fbm(x/900,y/900,3,47)));
  mead=lerp(mead,v(.055f,.200f,.022f),.55f*sat(wet-.35f));                                   // valley floors greener
  V3 moor=lerp(v(.095f,.205f,.030f),v(.215f,.265f,.070f),sat(.5f+2*(n1-.5f)+n2-.5f));moor=lerp(moor,v(.40f,.15f,.34f),.62f*sm(.56f,.70f,fbm(x/700,y/700,4,53))*(px<12?sm(.42f,.60f,.6f*n3+.4f*n4):.45f));   // heather
  V3 alp=lerp(v(.13f,.25f,.045f),v(.27f,.30f,.10f),n2);alp=lerp(alp,v(.30f,.27f,.21f),sm(1900,2700,z+500*(n2-.5f)));
  V3 dune=lerp(v(.74f,.43f,.150f),v(.86f,.56f,.235f),sat(.5f+1.6f*(n1-.5f)+n2-.5f));V3 red=lerp(v(.50f,.17f,.07f),v(.72f,.36f,.17f),.5f+.5f*sinf(z*.09f+n1*3));
  float pa=2.6f*(fbm(x/1500,y/1500,4,107)-.5f)+1.6f*(n2-.5f)+1.0f*(n3-.5f);        // the plants of one biome reach into the next in patches; heather takes the tops, meadow the hollows
  float qG=(wG+wD)*expf(-3*pa+1.2f*(wet-.4f)),qS=wS*expf(-1.5f*pa),qH=wH*expf(3*pa+sat(slope*2)-.3f),qM=wM*expf(sat((z-900)/900)*2-1+2*(n2-.5f));float sum=qG+qH+qM+qS+1e-4f;
  V3 c=(mead*(qG+.85f*qS)+moor*qH+alp*qM+v(.55f,.50f,.24f)*(.15f*qS))*(1/sum);c=lerp(c,red,wB);
  // from meadow to desert: straw, then bare sand between the tussocks, then dunes
  float dr=arid(g,x,y);V3 straw=lerp(v(.31f,.33f,.075f),v(.56f,.44f,.150f),sat(.5f+1.4f*(n2-.5f)+.9f*(n3-.5f)+1.2f*(dr-.4f)));c=lerp(c,straw,sm(.04f,.32f,dr));
  float bare=sm(.54f,.76f,dr+.45f*(n3-.5f)+.30f*(n2-.5f)+(px<1.2f?.30f*(n4-.5f):0));c=lerp(c,dune,bare);
  if(px<6)c=lerp(c,v(.13f,.17f,.050f),.8f*sm(.62f,.70f,fbm(x/7,y/7,2,109))*sm(.15f,.4f,dr)*sm(.88f,.6f,dr));
  // flowers: drifts of yellow, white and pink in the meadows
  if(px<30){float fl=sm(.60f,.70f,fbm(x/160,y/160,3,59))*sm(.35f,.6f,n3)*wG*sm(.3f,.1f,dr)*(1-sm(.25f,.4f,slope));float k=fbm(x/420,y/420,2,61);V3 f=k<.45f?v(.82f,.66f,.06f):k<.55f?v(.85f,.84f,.72f):v(.72f,.27f,.45f);c=lerp(c,f,fl*(px<1.2f?sm(.5f,.62f,n4)*.9f:.33f));}
  c=c*(.80f+.40f*n3)*(.84f+.32f*n4);
  float cv=wood(g,x,y,z,slope);float con=sat(.12f*wG+.65f*wH+.95f*wM+.05f*wS+sm(500,1300,z)*.7f);
  V3 leaf=lerp(v(.040f,.130f,.018f),v(.095f,.225f,.030f),fbm(x/500,y/500,3,67)),needle=lerp(v(.020f,.075f,.026f),v(.040f,.110f,.032f),n2);V3 wd=lerp(leaf,needle,con);
  // rock where it is steep, scree below it, snow on what is high and not too steep
  V3 rk=lerp(v(.21f,.19f,.17f),v(.40f,.37f,.33f),sat(.5f+1.1f*(fbm(x/140,y/140,4,71)-.5f)+1.1f*(fbm(x/900,y/900,4,73)-.5f)+.10f*sinf(z*.035f+14*n1+5*n2)));rk=lerp(rk,v(.60f,.33f,.16f),sat(sm(.3f,.7f,dr)+wB));rk=lerp(rk,v(.66f,.63f,.55f),.75f*sat(wS*1.5f)*(z<260));
  float rs=mixf(.62f,.50f,wM);float belt=sm(1900,3000,z+700*(n2-.5f)+500*(n1-.5f));          // above the meadows: more and more bare rock and scree
  float rock=sm(rs,rs+.24f,slope+.35f*(n2-.5f)+.25f*(n3-.5f)+.55f*belt);c=lerp(c,rk,rock);
  // snow: from about 2.9 km up, lower in gullies, in patches at its lower edge; steep faces shed it
  float ee=fmaxf(e,90),hol=(g.h(x+ee,y)+g.h(x-ee,y)+g.h(x,y+ee)+g.h(x,y-ee))*.25f-z;
  float zs=z+420*sat(hol/(ee*.12f)+.3f)-120;float sf=(zs-2900-500*(n1-.5f))/900+.55f*(n2-.5f)+.45f*(n3-.5f);
  float snow=sm(-.10f,.12f,sf)*(1-sm(.95f,1.35f,slope+.4f*(n3-.5f)-.25f*sat(sf)))*(1-g.p->bare);c=lerp(c,v(.86f,.89f,.95f),snow);
  float co=g.w(9,x,y);float bea=(1-sm(3.2f+3*(n2-.5f),7.5f+5*(n2-.5f),z))*(1-sm(.3f,.5f,slope))*sm(2.4f,1.4f,co);V3 sand=lerp(v(.80f,.67f,.42f),v(.90f,.80f,.57f),n2);sand=sand*(.62f+.38f*sm(.1f,1.0f,z));c=lerp(c,sand,bea);
  float amb=1;V3 n;
  if(g.p->plain>.5f){float l=sm(0,3000,z);c=lerp(v(.12f,.12f,.12f),v(.75f,.75f,.75f),l);cv=0;}
  if(canopy>0){bool k=tint<0;float t=fabsf(tint);c=k?lerp(v(.018f,.070f,.022f),v(.045f,.125f,.034f),t):lerp(v(.045f,.150f,.018f),v(.125f,.270f,.035f),t);c=c*(.75f+.5f*vn(x*1.3f,(y+canopy)*1.3f,3));if(!k&&t>.985f)c=v(.30f,.24f,.045f);n=tn;amb=.35f+.65f*frac*frac;}
  else{ // small bumps the grid cannot hold
    float b=px<40?1.f:0,k=mixf(.10f,.55f,rock)*b*(1-snow*.7f)*(1-bea*.8f),s=fmaxf(9,px*2);float a0=fbm(x/s/3,y/s/3,3,83),ax=fbm((x+s*.3f)/s/3,y/s/3,3,83),ay=fbm(x/s/3,(y+s*.3f)/s/3,3,83);
    float ex=g.p->ortho>0?2.2f:1.f;n=unit(v(-gr.x*ex-(ax-a0)*k*9,-gr.y*ex-(ay-a0)*k*9,1));
    if(dist>5200||g.p->ortho>0){float q=cv*(g.p->ortho>0?1.f:sm(5200,6800,dist));float sp=px<60?.55f+.75f*vn(x/9,y/9,91)*vn(x/31,y/31,93)*2:.86f;c=lerp(c,wd*sp,q);}
    else if(cv>0)amb=1-.45f*cv;}
  float sh=shadow(g,x,y,z+canopy+1,sun,fmaxf(e*1.5f,20)),l=fmaxf(dot(n,sun),0)*sh;
  if(canopy<=0&&dist<2500&&cv>0){float a,b;V3 m;float q=0;for(int i=1;i<9;i++){float t=i*3.2f;if(tree(x+sun.x*t,y+sun.y*t,wood(g,x+sun.x*t,y+sun.y*t,z,slope),con,&a,&b,&m)>sun.z*t){q=1;break;}}l*=1-.8f*q;}
  return c*(v(1.95f,1.78f,1.48f)*l+v(.22f,.31f,.46f)*(amb*(.62f+.38f*n.z))+v(.10f,.11f,.05f)*amb);}
F_ V3 water(const G&g,float x,float y,float z,V3 sun,V3 d,float px){
  float dep=-z,wob=.7f+.6f*fbm(x/700,y/700,3,97);V3 bed=lerp(v(.80f,.70f,.46f),v(.20f,.30f,.16f),.55f*sm(.5f,.62f,fbm(x/380,y/380,4,99))*sm(1,5,dep));
  V3 t=v(expf(-.42f*dep),expf(-.075f*dep),expf(-.055f*dep));V3 sc=lerp(v(.012f,.30f,.32f),v(.006f,.060f,.150f),1-expf(-dep*wob/30));V3 c=bed*t+sc*v(1-t.x,1-t.y,1-t.z);
  float sh=shadow(g,x,y,1,sun,60);c=c*(.35f+.85f*sh*sun.z*1.3f);
  float k=px<3?.10f:.05f;V3 n=unit(v((vn(x/3,y/5,1)-.5f)*k+(vn(x/21,y/33,2)-.5f)*k,(vn(x/4,y/3,3)-.5f)*k+(vn(x/27,y/19,4)-.5f)*k,1));if(g.p->ortho>0)n=v(0,0,1);
  float cs=fmaxf(-dot(d,n),0),f=.02f+.98f*powf(1-cs,5);V3 r=d+n*(2*cs);r.z=fabsf(r.z);c=lerp(c,sky(unit(r),v(0,0,-1)),f*.9f)+v(1,.92f,.75f)*(.9f*powf(fmaxf(dot(unit(r),sun),0),260)*sh);
  float foam=sm(.75f,.15f,dep)*sm(.42f,.6f,vn(x/14,y/14,7));return lerp(c,v(.85f,.90f,.90f),foam*.8f);}
extern "C" __global__ void shoot(const float*far_,const float*near_,const float*wt,const P p,float*out){
  int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y*blockDim.y+threadIdx.y;if(i>=p.w||j>=p.h)return;G g{far_,near_,wt,&p};V3 sun=v(p.sx,p.sy,p.sz),sum=v(0,0,0);const float R2=3.0e6f;
  for(int a=0;a<p.aa*p.aa;a++){float U=(i+(a%p.aa+.5f)/p.aa)/p.w*2-1,W=1-(j+(a/p.aa+.5f)/p.aa)/p.h*2;V3 c;
    if(p.ortho>0){float x=p.cx+U*p.ortho,y=p.cy+W*p.ortho*p.h/p.w,z=g.h(x,y),px=2*p.ortho/p.w/p.aa;c=z>0?ground(g,x,y,z,sun,1e6,px,v(0,0,-1),0,0,0,v(0,0,1)):water(g,x,y,z,sun,v(0,0,-1),px);if(p.plain>.5f&&z<=0)c=v(.02f,.05f,.14f);c=lerp(c,v(.45f,.62f,.85f),.03f*(1-p.plain));}
    else{V3 d=unit(v(p.fx,p.fy,p.fz)+v(p.rx,p.ry,p.rz)*(U*p.tanx)+v(p.ux,p.uy,p.uz)*(W*p.tany));float t=1,last=1,cone=p.tanx*2/p.w;bool hit=false,wat=false;float x,y,z=0;float can=0,tint=0,frac=0;V3 tn=v(0,0,1);
      for(int s=0;s<2600&&t<420000;s++){x=p.cx+d.x*t;y=p.cy+d.y*t;z=p.cz+d.z*t+t*t*(1-d.z*d.z)/R2;if(z>p.maxh+30&&d.z>=0)break;float q=g.h(x,y);
        if(z<fmaxf(q,0)){float lo=last,hi=t;for(int k=0;k<10;k++){float m=(lo+hi)/2;float X=p.cx+d.x*m,Y=p.cy+d.y*m;if(p.cz+d.z*m+m*m*(1-d.z*d.z)/R2<fmaxf(g.h(X,Y),0))hi=m;else lo=m;}t=hi;x=p.cx+d.x*t;y=p.cy+d.y*t;z=g.h(x,y);hit=true;wat=z<=0;break;}
        float gap=z-fmaxf(q,0);last=t;
        if(gap<24&&t<7000&&q>4){float e=fmaxf(g.cell(x,y),8.f);V3 gr=g.grad(x,y,e);float dn=wood(g,x,y,q,sqrtf(gr.x*gr.x+gr.y*gr.y))*(1-sm(5800,7000,t));
          if(dn>0){float con=sat(.12f*g.w(0,x,y)+.65f*g.w(1,x,y)+.95f*g.w(2,x,y)+sm(500,1300,q)*.7f);float ch=tree(x,y,dn,con,&tint,&frac,&tn);if(ch>gap){can=ch;z=q;hit=true;break;}}
          t+=fminf(fmaxf(.9f,t*.0014f),fmaxf(gap*.35f,.9f)+0.f);continue;}
        t+=fmaxf(fmaxf(gap-22,0)*.35f*(t<7000?1:0)+(t<7000?1.f:gap*.32f),t*.0011f);}
      V3 S=sky(d,sun);if(hit){float px=t*cone/p.aa;c=wat?water(g,x,y,z,sun,d,px):ground(g,x,y,z,sun,t,px,d,can,tint,frac,tn);float hz=fmaxf((p.cz+fmaxf(z,0))*.5f,0),f=1-expf(-t/150000*expf(-hz/5200));V3 hc=lerp(sky(unit(v(d.x,d.y,.03f)),sun),v(.34f,.54f,.86f),.5f);c=lerp(c,hc,f);}else c=S;}
    sum=sum+c;}
  sum=sum*(1.f/(p.aa*p.aa));float*o=out+3*((size_t)j*p.w+i);o[0]=sum.x;o[1]=sum.y;o[2]=sum.z;}
"""
FIELDS = "cx cy cz fx fy fz rx ry rz ux uy uz tanx tany sx sy sz nx0 ny0 ndx wx0 wy0 ortho plain bare".split()
P = np.dtype([(k, "f4") for k in FIELDS] + [(k, "i4") for k in ("w", "h", "aa", "fn", "nn", "wn")] + [(k, "f4") for k in ("fx0", "fy0", "fdx", "maxh")])


def patch(x0, y0, n, dx, name):
    f = f"{OUT}/tmp/{name}.f32"
    subprocess.run([f"{OUT}/ground", f"{OUT}/map", f, *map(str, (x0, y0, n, dx))], check=True)
    a = np.fromfile(f, "<f4").reshape(n, n)
    os.remove(f)
    return cp.asarray(a)


def bearing(a, up=0.):
    a, u = np.radians(a), np.radians(up)
    return np.array([np.sin(a) * np.cos(u), np.cos(a) * np.cos(u), np.sin(u)])


class World:
    def __init__(self):
        r = np.load(f"{OUT}/region.npz")
        os.makedirs(f"{OUT}/map", exist_ok=True), os.makedirs(f"{OUT}/tmp", exist_ok=True)
        for k in ("h", "coast"):
            r[k].astype("<f4").tofile(f"{OUT}/map/{k}.f32")
        for i in range(8):
            r["w"][i].astype("<f4").tofile(f"{OUT}/map/w{i}.f32")
        subprocess.run(["g++", "-O3", "-march=x86-64-v3", "-ffast-math", "-fno-finite-math-only", "-fopenmp", "--param", "max-completely-peeled-insns=4000", "-std=c++17", "-o", f"{OUT}/ground", f"{HERE}/ground.cpp"], check=True)
        from cupyx.scipy.ndimage import gaussian_filter
        a = cp.asarray(r["area"]) / 1e6                              # greener where water gathers
        wet = gaussian_filter(cp.clip(cp.log10(a + .3) / 2.6, 0, 1), 2.0)
        wet = cp.clip(wet * 1.7, 0, 1)
        self.wt = cp.concatenate([cp.asarray(r["w"]), wet[None], cp.asarray(r["coast"])[None], cp.asarray(r["dry"])[None]]).astype(cp.float32)
        self.far = patch(*FAR, "far")
        self.k = cp.RawModule(code=CODE, options=("-std=c++14", "-use_fast_math")).get_function("shoot")

    def shoot(self, w, h, aa, far=None, near=None, **o):
        p = np.zeros((), P)
        far = self.far if far is None else far
        near, nx, ny, nd = near or (cp.zeros((8, 8), cp.float32), 1e9, 1e9, 1.)
        for k, v in dict(w=w, h=h, aa=aa, fn=FAR[2], fx0=FAR[0], fy0=FAR[1], fdx=FAR[3], nn=near.shape[0], nx0=nx, ny0=ny, ndx=nd, wn=1600, wx0=-590800, wy0=-450800, maxh=float(far.max()), **o).items():
            p[k] = v
        out = cp.zeros((h, w, 3), cp.float32)
        self.k(((w + 15) // 16, (h + 15) // 16), (16, 16), (far, near, self.wt, p, out))
        x = out * .74
        c = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14)      # the usual filmic curve
        return cp.asnumpy((cp.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(cp.uint8))

    def view(self, x, y, seek, up, head, pitch, fov, sh, su, _, w=1920, h=960, bare=0.):
        x, y = x * 1e3, y * 1e3
        if seek:
            from cupyx.scipy.ndimage import uniform_filter
            i, j, m = int((x - FAR[0]) / FAR[3]), int((y - FAR[1]) / FAR[3]), int(seek * 1e3 / FAR[3])
            z = self.far[j - 2 * m:j + 2 * m, i - 2 * m:i + 2 * m]
            q = (z - uniform_filter(z, 90))[m:-m, m:-m] - 1e4 * (z[m:-m, m:-m] < 4)
            j, i = divmod(int(cp.argmax(q)), q.shape[1])
            x, y = x + (i - m) * FAR[3], y + (j - m) * FAR[3]
        n, dx = 4096, 5.
        c = bearing(head) * 8000                                     # fine ground: 20 km square, most of it ahead
        x0, y0 = x + c[0] - n * dx / 2, y + c[1] - n * dx / 2
        near = patch(x0, y0, n, dx, f"near{os.getpid()}")
        z = float(near[int((y - y0) / dx), int((x - x0) / dx)])
        f, r = bearing(head, pitch), bearing(head + 90)
        u = np.cross(r, f)
        s = bearing(sh, su)
        t = np.tan(np.radians(fov / 2))
        return self.shoot(w, h, 3, near=(near, x0, y0, dx), cx=x, cy=y, cz=max(z, 0) + up, fx=f[0], fy=f[1], fz=f[2], rx=r[0], ry=r[1], rz=r[2], ux=u[0], uy=u[1], uz=u[2], tanx=t, tany=t * h / w, sx=s[0], sy=s[1], sz=s[2], bare=bare)

    def top(self, cx, cy, half, size=1500, **o):
        s = bearing(315, 42)
        return self.shoot(size, size, 4, cx=cx * 1e3, cy=cy * 1e3, ortho=half * 1e3, sx=s[0], sy=s[1], sz=s[2], **o)


def label(a, t, at=None):
    im = Image.fromarray(a)
    d = ImageDraw.Draw(im)
    b = d.textbbox((0, 0), t, font_size=26)
    d.rectangle((0, 0, b[2] + 20, 40), fill=(0, 0, 0))
    d.text((10, 5), t, fill=(255, 255, 255), font_size=26)
    if at:
        d.ellipse((at[0] - 9, at[1] - 9, at[0] + 9, at[1] + 9), outline=(255, 40, 40), width=3)
        d.text((at[0] + 14, at[1] - 14), "Space center", fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0), font_size=22)
    return im


if __name__ == "__main__":
    want, W = sys.argv[1:] or ["map", "compare", "snow", *VIEWS], World()
    for k in want:
        if k == "map":
            label(W.top(-130, 10, 298), "New ground, 600 km across", (1500 * (.5 + 130 / 596), 1500 * (.5 + 10 / 596))).save(f"{OUT}/map.png")
        elif k == "compare":                                         # heights only, same grey scale and light: the live game on the left
            sys.path[:0] = [HERE, os.path.dirname(HERE)]
            import earthCheck
            import region
            s = (cp.arange(FAR[2], dtype=cp.float32) + .5) * FAR[3] / 1e3
            x, y = cp.meshgrid(s + FAR[0] / 1e3, s + FAR[1] / 1e3)
            live = region.stock(region.turned(earthCheck.live()), x, y).astype(cp.float32)
            at = (1500 * (.5 + 130 / 596), 1500 * (.5 + 10 / 596))
            pair = [label(W.top(-130, 10, 298, plain=1., far=f), t, at) for f, t in ((live, "Heights now (TPR)"), (W.far, "Heights new"))]
            im = Image.new("RGB", (3010, 1500), (255, 255, 255))
            im.paste(pair[0], (0, 0)), im.paste(pair[1], (1510, 0))
            im.save(f"{OUT}/compare.png")
        elif k == "snow":                                            # the same range with and without
            im = Image.new("RGB", (1920, 1930), (255, 255, 255))
            for i, t in enumerate(("With snow", "Without snow")):
                im.paste(label(W.view(*VIEWS["range"], bare=float(i)), t), (0, 970 * i))
            im.save(f"{OUT}/snow.png")
        else:
            label(W.view(*VIEWS[k]), VIEWS[k][-1]).save(f"{OUT}/{k}.png")
        print(k, flush=True)
    if len(sys.argv) < 2:
        im = Image.new("RGB", (1930, 490 * ((len(VIEWS) + 1) // 2) - 10), (255, 255, 255))
        for i, k in enumerate(VIEWS):
            im.paste(Image.open(f"{OUT}/{k}.png").resize((960, 480)), (970 * (i % 2), 490 * (i // 2)))
        im.save(f"{OUT}/sheet.png")
