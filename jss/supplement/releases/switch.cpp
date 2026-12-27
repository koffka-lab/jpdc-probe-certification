// Compare direct and switched gates with the same local inspection times.
#include "release.cpp"
// Cache the next local crossing after a run of successes. No monotonicity of
// raw endpoints along the run is required. Search only up to the largest cap.
int distance_to_local(int n,int f){
 static int dist[N+1][N+1];
 if(n>=N)return N+1;
 if(dist[n][f])return dist[n][f];
 int q=n+1;
 while(q<=N&&up(q,f,2)>T)q++;
 int result=q> N?N+1:q-n;
 for(int r=n;r<q;r++)dist[r][f]=(q>N?N+1:q-r);
 return result;
}
struct SwitchState: State{
 int count=0,F=0; double pool=1;
 bool done()const{return pool<=E && *max_element(u,u+3)<=T;}
 void observe(int j,const uint8_t*failures,bool routed){
  int y=failures[j*N+n[j]];
  n[j]++;f[j]+=y;count++;
  u[j]=min(u[j],up(n[j],f[j],2));
  if(routed&&pool>E){
   F+=y;if(count%H==0)pool=min(pool,up(count,F,1));
  }
 }
 bool possible(int maxcalls,const uint8_t*route,bool fixed)const{
  int t=count;
  if(pool>E){
   for(t=count+H;t<=maxcalls;t+=H)if(up(t,F,1)<=E)break;
   if(t>maxcalls)return false;
  }
  int occ[3]={};int end=fixed?maxcalls:t;
  for(int i=count;i<end;i++)occ[route[i]]++;
  int need=end;
  for(int i=0;i<3;i++)if(u[i]>T)need+=max(0,distance_to_local(n[i],f[i])-occ[i]);
  return need<=maxcalls;
 }
};
void operate(int method,int cap,const uint8_t*f,const uint8_t*a,int*out){
 SwitchState v;int maxcalls=cap*H;
 while(v.count<maxcalls&&!v.done()){
  if(method!=1&&!v.possible(maxcalls,a,method==0))break;
  if(method==0||v.pool>E){
   // Pool checks occur at batch boundaries. A retained pass permits
   // either policy to stop inside a paid batch on the last local pass.
   for(int k=0;k<H&&!v.done();k++)v.observe(a[v.count],f,true);
  }else{
   for(int k=0;k<H&&!v.done();k++)v.observe(max_element(v.u,v.u+3)-v.u,f,false);
  }
 }
 record(out,v,v.done());out[0]=((v.count+H-1)/H)*H;
}
extern "C" void compare_switch(int m,int cap,int reps,const uint8_t*f,const uint8_t*a,int*out){
 for(int k=0;k<reps;k++)operate(m,cap,f+k*3*N,a+k*N,out+k*5);
}
