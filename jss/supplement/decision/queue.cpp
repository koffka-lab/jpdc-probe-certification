// All counts are actual individual calls except the batch charge.
// Only the censoring rule may see future route labels. Target choices
// and the decision to route follow a fixed uncensored policy.
#include "../releases/switch.cpp"
constexpr int CAP=768;
struct Trial: State {
 int pooled=0,pfail=0,target=0,spent=0,r=0;
 bool passed=false;
 bool done()const{return passed&&*max_element(u,u+3)<=T;}
 int need(int j)const{return u[j]<=T?0:distance_to_local(n[j],f[j]);}
 bool possible(int rem,const uint8_t*route,bool direct)const{
    int s=0;
    if(!passed){
      for(s=H;s<=rem;s+=H)if(up(pooled+s,pfail,1)<=E)break;
      if(s>rem)return false;
    }
    int end=direct?rem:s, occ[3]={};
    for(int k=0;k<end;k++)occ[route[r+k]]++;
    int lower=end;
    for(int i=0;i<3;i++)lower+=max(0,need(i)-occ[i]);
    return lower<=rem;
 }
 int highest()const{return max_element(u,u+3)-u;}
 int priced()const{
    int j=0;
    for(int i=1;i<3;i++)if(need(i)*(1<<j)>need(j)*(1<<i))j=i;
    return j;
 }
 void run(int m,int cap,const uint8_t*fail,const uint8_t*route,int*out) {
    bool just_targeted=false;
    while(spent<cap && !done()){
      if(!possible(cap-spent,route,m==0))break;
      int local=-1;
      if(!passed){
        if(m==2 && spent<3*H)local=spent/H;
        if(m>=3 && pooled>0 && pooled%(2*H)==0 && !just_targeted && u[highest()]>T)
          local=(m==3?highest():priced());
      }
      just_targeted=local>=0;
      for(int k=0;k<H && !done();k++){
        int j=(passed && m>0)?highest():(local>=0?local:route[r++]);
        int y=fail[j*CAP+n[j]];
        ++spent;++n[j];f[j]+=y;u[j]=min(u[j],up(n[j],f[j],2));
        if(!passed){
           if(local>=0)++target;
           else{
             ++pooled;pfail+=y;
             if(pooled%H==0 && up(pooled,pfail,1)<=E)passed=true;
           }
        }
      }
    }
    out[0]=cap;out[1]=(spent+H-1)/H*H;out[2]=done();
    for(int j=0;j<3;j++)out[3+j]=n[j];
    out[6]=pooled;out[7]=target;
 }
};
extern "C" void queue_study(int total,const uint8_t*f,const uint8_t*a,int*out){
  for(int m=0;m<5;m++){
    int left=total;
    for(int k=0;k<16;k++){
       Trial t;t.run(m,min(CAP,left),f+k*3*CAP,a+k*CAP,out);
       left-=out[1];assert(left>=0);out+=8;
    }
  }
}
