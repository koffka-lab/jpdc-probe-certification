// Independent CPU generator for the known-risk experiment.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
using namespace std;
constexpr int R=4096, B=768, H=16, O=256, N=B+O, INF=4*N;
constexpr double L=.25, E=.15;
constexpr double laws[][3]={
 {.025,.04,.08}, {.14,.15,.20}, {.14,.15,.22},
 {.03,.05,.249}, {.03,.05,.251}, {.18,.21,.32},
 {.1464,.164,.2696}, {.01,.02,.03}
};
double cache[2][N+1][N+1];
double upper(int pool, int n,int f){
 if(f==n)return 1.;
 auto &answer=cache[pool][n][f];
 if(answer>0.)return answer;
 double logc=lgamma(f+.5)+lgamma(n-f+.5)-lgamma(n+1.)-log(acos(-1.))
             +log(pool?.025:.025/3.);
 double lo=double(f)/n,hi=1.;
 for(int k=0;k<54;k++){
   double mid=(lo+hi)/2;
   if(mid==1. || logc>f*log(mid)+(n-f)*log1p(-mid))hi=mid;
   else lo=mid;
 }
 return answer=hi;
}
// First favourable crossing after the current observation, on the correct grid.
int gap(int pool,int n,int f){
 static int memo[2][N+1][N+1];
 int step=pool?H:1;
 if(memo[pool][n][f])return memo[pool][n][f];
 int k=n+step;
 while(k<=N && upper(pool,k,f)>(pool?E:L))k+=step;
 for(int j=n;j<k;j+=step)memo[pool][j][f]=k>N?INF:k-j;
 return memo[pool][n][f];
}
struct Random {
 mt19937_64 gen;
 explicit Random(uint64_t seed):gen(seed){}
 double u(){return (gen()>>11)*0x1p-53;}
 int route(){double a=u();return a<.6?0:(a<.9?1:2);}
};
struct State {
 int n[3]={}, f[3]={}, total=0, failures=0;
 double u[3]={1,1,1}, pool=1;
 void update(int i,int y){
  n[i]++; f[i]+=y;
  u[i]=min(u[i],upper(0,n[i],f[i]));
  if(pool>E){
   total++; failures+=y;
   if(total%H==0)pool=min(pool,upper(1,total,failures));
  }
 }
 bool pass()const{return pool<=E && *max_element(u,u+3)<=L;}
};
struct Tape {
 int label[B], y[3][B], count[B/H+1][3]={};
 bool shared;
 Tape(int law, int r):shared(law==13){
  Random rand(12262026ULL+10000ULL*law+r);
  auto p=laws[law<12?law%6:6];
  for(int t=0;t<B;t++){
   label[t]=rand.route();
   if(t%H==0)copy_n(count[t/H],3,count[t/H+1]);
   count[t/H+1][label[t]]++;
  }
  bool incident=false;
  for(int t=0;t<B;t++){
   if(shared && (!t || rand.u()>=.95))incident=rand.u()<.12;
   constexpr double clean[]={.03,.05,.17};
   for(int i=0;i<3;i++){
    if(shared)y[i][t]=incident || rand.u()<clean[i];
    else if(law>=6 && law<12 && t>0 && rand.u()<.90)y[i][t]=y[i][t-1];
    else y[i][t]=rand.u()<p[i];
   }
  }
 }
 bool possible(const State& v,int t,bool redirect)const{
  int s=v.pool<=E?0:gap(1,v.total,v.failures);
  if(t+s>B)return false;
  int end=redirect?t+s:B;
  int need=end;
  for(int i=0;i<3;i++)if(v.u[i]>L){
   int supply=count[end/H][i]-count[t/H][i];
   need+=max(0,gap(0,v.n[i],v.f[i])-supply);
  }
  return need<=B;
 }
};
void run(int law,int r){
 int base=law==14?5:law==15?0:law;
 auto p=laws[base<12?base%6:6];
 double mu=.6*p[0]+.3*p[1]+.1*p[2];
 Tape tape(base,r);
 State initial;
 if(law>=14){
  Random prior(12262026ULL+10000ULL*law+r);
  for(int t=0;t<O;t++){
   int i=prior.route();
   initial.update(i,prior.u()<laws[law==14?7:5][i]);
  }
 }
 for(int redirect=0;redirect<=1;redirect++){
  State v=initial;
  int t=0;
  auto step=[&](){
   int j=redirect && v.pool<=E?int(max_element(v.u,v.u+3)-v.u):tape.label[t];
   int k=tape.shared?t:v.n[j]-initial.n[j];
   v.update(j,tape.y[j][k]);
   t++;
  };
  while(t<B && !v.pass()){
   if(t%H==0 && !tape.possible(v,t,redirect))break;
   step();
  }
  // Running minima make this terminal comparison equivalent to ever missing.
  int mask=0;
  for(int j=0;j<3;j++)if(v.u[j]<p[j])mask|=1<<j;
  if(v.pool<mu)mask|=8;
  printf("%d %d %d %d\n",int(v.pass()),t,H*((t+H-1)/H),mask);
  if(!v.pass()){
   while(t<B && !v.pass())step();
   assert(!v.pass()); // removal of the futility check must not add approvals
  }
 }
}
int main(){
 for(int law=0;law<16;law++)for(int r=0;r<R;r++)run(law,r);
}
