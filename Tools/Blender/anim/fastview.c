// z-buffer triangle raster with interpolated colour. Used only for motion review and review videos.
#include <math.h>
void tris(const float*P,const float*C,const int*T,int nt,float*img,float*zb,int W,int H,int shadow,float dark){
  for(int i=0;i<nt;i++){ const float*a=P+3*T[3*i],*b=P+3*T[3*i+1],*c=P+3*T[3*i+2];
    if(a[2]<=.05f||b[2]<=.05f||c[2]<=.05f) continue;
    float d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]); if(fabsf(d)<1e-7f) continue;
    float mx=fminf(a[0],fminf(b[0],c[0])),Mx=fmaxf(a[0],fmaxf(b[0],c[0])),my=fminf(a[1],fminf(b[1],c[1])),My=fmaxf(a[1],fmaxf(b[1],c[1]));
    int x0=mx<0?0:(int)ceilf(mx-.5f),x1=Mx>W-1?W-1:(int)floorf(Mx+.5f),y0=my<0?0:(int)ceilf(my-.5f),y1=My>H-1?H-1:(int)floorf(My+.5f);
    float za=1/a[2],zc=1/c[2],zbv=1/b[2];
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){ float px=x-a[0],py=y-a[1];
      float u=(px*(c[1]-a[1])-py*(c[0]-a[0]))/d,v=(py*(b[0]-a[0])-px*(b[1]-a[1]))/d; if(u<-1e-4f||v<-1e-4f||u+v>1.0001f) continue;
      float w=1-u-v,z=w*za+u*zbv+v*zc; int k=y*W+x;
      if(shadow){ if(zb[k]>=0){zb[k]=-1; img[3*k]*=dark;img[3*k+1]*=dark;img[3*k+2]*=dark;} continue; }
      if(z<=zb[k]) continue; zb[k]=z; const float*ca=C+3*T[3*i],*cb=C+3*T[3*i+1],*cc=C+3*T[3*i+2];
      for(int q=0;q<3;q++) img[3*k+q]=w*ca[q]+u*cb[q]+v*cc[q]; } } }
