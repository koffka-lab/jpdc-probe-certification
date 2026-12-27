// All counts are actual individual calls except the batch charge.
// Only the censoring rule may see future route labels. Target choices
// and the decision to route follow a fixed uncensored policy.
#include "../releases/switch.cpp"
constexpr int CAP=768;
// Only the veto can count future labels, and only in scheduled mode.
// No API gives the allocator a choice of labels or permits skipping one.
class RouteStream {
 const uint8_t* labels;
 int used=0;
 const bool scheduled;
public:
 RouteStream(const uint8_t* a,bool schedule): labels(a),scheduled(schedule){}
 int next_routed(){assert(used<CAP);return labels[used++];}
 bool may_run(int rem,int s,const int* need,bool direct)const{
    if(s>rem)return false;
    // A routed call can also satisfy one local requirement. In live
    // mode, no label is read or even counted when deciding to stop.
    if(!scheduled)return max(s,need[0]+need[1]+need[2])<=rem;
    int end=direct?rem:s, occ[3]={};
    assert(used+end<=CAP);
    for(int k=0;k<end;k++)occ[labels[used+k]]++;
    int lower=end;
    for(int i=0;i<3;i++)lower+=max(0,need[i]-occ[i]);
    assert(lower>=max(s,need[0]+need[1]+need[2]));
    return lower<=rem;
 }
};
struct Trial: State {
 int pooled=0,pfail=0,target=0,spent=0;
 bool passed=false;
 bool done()const{return passed&&*max_element(u,u+3)<=T;}
 int need(int j)const{return u[j]<=T?0:distance_to_local(n[j],f[j]);}
 bool possible(int rem,const RouteStream& route,bool direct)const{
    int s=0;
    if(!passed){
      for(s=H;s<=rem;s+=H)if(up(pooled+s,pfail,1)<=E)break;
      if(s>rem)return false;
    }
    int d[3]={need(0),need(1),need(2)};
    return route.may_run(rem,s,d,direct);
 }
 int highest()const{return max_element(u,u+3)-u;}
 int priced()const{
    int j=0;
    for(int i=1;i<3;i++)if(need(i)*(1<<j)>need(j)*(1<<i))j=i;
    return j;
 }
 void run(int m,int cap,const uint8_t*fail,RouteStream& route,int*out) {
    bool just_targeted=false;
    while(spent<cap && !done()){
      // Plan the next batch from the past alone before applying a veto.
      int local=-1;
      if(!passed){
        if(m==2 && spent<3*H)local=spent/H;
        if(m>=3 && pooled>0 && pooled%(2*H)==0 && !just_targeted && u[highest()]>T)
          local=(m==3?highest():priced());
      }
      // The result can only end this proposal. There are no retries.
      if(!possible(cap-spent,route,m==0))break;
      just_targeted=local>=0;
      for(int k=0;k<H && !done();k++){
        int j=(passed && m>0)?highest():(local>=0?local:route.next_routed());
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
static void simulate_queue(int total,const uint8_t*f,const uint8_t*a,int*out,bool scheduled){
  for(int m=0;m<5;m++){
    int left=total;
    for(int k=0;k<16;k++){
       RouteStream route(a+k*CAP,scheduled);
       Trial t;t.run(m,min(CAP,left),f+k*3*CAP,route,out);
       left-=out[1];assert(left>=0);out+=8;
    }
  }
}

extern "C" void queue_study(int total,const uint8_t*f,const uint8_t*a,int*out){
 simulate_queue(total,f,a,out,true);
}
extern "C" void queue_live(int total,const uint8_t*f,const uint8_t*a,int*out){
 simulate_queue(total,f,a,out,false);
}
