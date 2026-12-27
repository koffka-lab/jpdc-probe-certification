#include "release.cpp"
// Row stores the final approval of the adaptive selector plus the
// frequencies (fixed pass, both pass) of each fixed allocation.
extern "C" void exhaustive(int n,const uint8_t* x,int* adaptive,int* both,int* fixed){
 constexpr int B0=48;
 for(int k=0;k<n;k++){
  auto p=x+k*3*B0;
  State s;
  for(int t=0;t<B0 && !s.pass();t++){
   int j=s.adaptive();
   s.f[j]+=p[B0*j+s.n[j]/H];s.n[j]+=H;s.u[j]=min(s.u[j],up(s.n[j],s.f[j]));
  }
  int pass=adaptive[k]=s.pass();
  double cost[3][B0+1];
  for(int j=0;j<3;j++){
   double u=1.;int f=0;cost[j][0]=1;
   for(int t=1;t<=B0;t++){
    f+=p[B0*j+t-1];u=min(u,up(t*H,f));
    cost[j][t]=u>T?1.:W[j]*u;
   }
  }
  int pos=0;
  for(int a=0;a<=B0;a++)for(int b=0;b<=B0-a;b++){
   if(cost[0][a]+cost[1][b]+cost[2][B0-a-b]<=E){fixed[pos]++;both[pos]+=pass;}
   pos++;
  }
 }
}
