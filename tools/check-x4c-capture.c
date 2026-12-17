#include "xmv200.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
int x4c_capture(struct xmv200_venc *, FILE *, unsigned, size_t, uint64_t (*)(void), uint64_t);
static unsigned n, released, active, metered, mode;
static uint64_t tick(void){return mode==2 && n==144 && !active ? 25000 : n*80;}
int xmv200_frame_get(struct xmv200_frame *f){
 if(active || n>=144)abort();
 *f=(struct xmv200_frame){.width=1920,.height=1080,.pts=++n};
 active=1;return 0;
}
void xmv200_frame_release(struct xmv200_frame *f){
 if(!active || f->pts!=n)abort();
 active=0; released++;
}
void xmv200_ae_frame(const struct xmv200_frame *f){
 if(!active||f->pts!=++metered)abort();
}
int xmv200_venc_encode(struct xmv200_venc *v,const struct xmv200_frame *f,uint8_t *b,int cap){
 if(!active || !v || f->pts!=metered || cap!=2097152)abort();
 if(mode==3 && n==144)return 0;
 for(unsigned i=0;i<n;i++) b[i]=n;
 return n;
}
int main(void){
 int dummy=0;
 for(mode=0;mode<4;mode++){
  FILE *fp=tmpfile();
  if(!fp) return 1;
  n=active=metered=released=0;
  int rc=x4c_capture((void*)&dummy,fp,144,10440-(mode==1),tick,25000);
  if((rc==0)!=(mode==0) || active || released!=144 || metered!=144)return 2;
  if((mode==1||mode==3)&&ftell(fp)!=10296)return 3;
  if(!mode){
   rewind(fp);
   for(int i=1;i<=144;i++)for(int j=0;j<i;j++)if(fgetc(fp)!=i)return 4;
   if(fgetc(fp)!=EOF)return 5;
  }
  fclose(fp);
 }
 puts("capture checks passed");
}
