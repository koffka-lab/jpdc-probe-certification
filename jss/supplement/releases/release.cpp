// CPU release gates with a common prefix for matched policies. 0=none,
// 1=reserve-local marginal, 2=joint, 3=fixed, 4=round-robin,
// 5=pooled only, 6=labelled direct, 7=pooled + local, 8=intersection-union.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
using namespace std;
constexpr int B=96,H=16,N=B*H;
constexpr double W[3]={.6,.3,.1}, E=.15, T=.25, TOL=1.e-12;
static double memo[4][N+1][N+1];
double up(int n,int f,int a=0){
 if(n==f)return 1.;
 double& z=memo[a][n][f];if(z>0)return z;
 double alpha=.05/(a==0?3:a==1?2:a==2?6:1);
 double target=lgamma(f+.5)+lgamma(n-f+.5)-lgamma(n+1.)-log(acos(-1.))+log(alpha);
 double l=(double)f/n,r=1;
 for(int it=0;it<55;it++){
  double m=(l+r)/2;
  if(target-f*log(m)-(n-f)*log1p(-m)>0)r=m;else l=m;
 }
 return z=r;
}
struct State{
 int n[3]={},f[3]={};double u[3]={1,1,1};
 bool pass() const{
  return *max_element(u,u+3)<=T && W[0]*u[0]+W[1]*u[1]+W[2]*u[2]<=E;
 }
 int adaptive() const{
  int k=max_element(u,u+3)-u;
  if(u[k]>T)return k;
  double best=-1;
  for(int i=0;i<3;i++){
   double v=W[i]*max(0.,u[i]-double(f[i])/n[i])/(n[i]/H);
   if(v>best){k=i;best=v;}
  }
  return k;
 }
 bool feasible(int b,int method) const{
  double g[3][B+1];int l[3]={};int rem=b;
  for(int i=0;i<3;i++){
   double v=u[i];
   while(v>T+TOL && rem>0){
    ++l[i];--rem;v=min(v,up(n[i]+l[i]*H,f[i]));
   }
   if(v>T+TOL)return false;
   g[i][0]=W[i]*v;
  }
  for(int i=0;i<3;i++){
   for(int r=1;r<=rem;r++)g[i][r]=min(g[i][r-1],W[i]*up(n[i]+(l[i]+r)*H,f[i]));
  }
  if(method==1){
   double sum=g[0][rem]+g[1][rem]+g[2][rem];int need=0;
   for(int i=0;i<3;i++){
    int r=0;
    while(r<=rem && g[i][r]+sum-g[i][rem]>E+TOL)r++;
    need+=r;
   }
   return need<=rem;
  }
  // For three actions, filling the remaining allowance suffices by monotonicity.
  for(int i=0;i<=rem;i++)
   for(int j=0;j<=rem-i;j++)
    if(g[0][i]+g[1][j]+g[2][rem-i-j]<=E+TOL)return true;
  return false;
 }
};
void record(int *out,const State& s,bool good){
 out[0]=s.n[0]+s.n[1]+s.n[2];out[1]=good;
 for(int i=0;i<3;i++)out[2+i]=s.n[i];
}
void batches(int mode,int cap,const uint8_t* failures,int *out){
 State s;int seq[B]={},nn[3]={};
 if(mode>=3){
  double denom=sqrt(W[0])+sqrt(W[1])+sqrt(W[2]);
  for(int t=0;t<cap;t++){
   int j=0;double best=-1e6;
   for(int i=0;i<3;i++){
    double v=(t+1)*sqrt(W[i])/denom-nn[i];
    if(v>best){best=v;j=i;}
   }
   seq[t]=(mode==4?t%3:j);nn[seq[t]]++;
  }
 }
 for(int t=0;t<=cap;t++){
  bool ok=s.pass();
  if(t==cap||ok){record(out,s,ok);return;}
  if(mode==1||mode==2){
   if(!s.feasible(cap-t,mode)){record(out,s,false);return;}
  }
  if(mode>=3){
   State z=s;
   for(int r=t;r<cap;r++){
    int j=seq[r];z.n[j]+=H;
    z.u[j]=min(z.u[j],up(z.n[j],z.f[j]));
   }
   if(!z.pass()){record(out,s,false);return;}
  }
  int j=mode>=3?seq[t]:s.adaptive();
  for(int x=0;x<H;x++){s.f[j]+=failures[N*j+s.n[j]];s.n[j]++;}
  s.u[j]=min(s.u[j],up(s.n[j],s.f[j]));
 }
}
struct Log: State {
 int count=0,F=0;double pooled=1;
 void see(int m,int j,int y){
  n[j]++;f[j]+=y;count++;F+=y;
  if(count%H==0){
   if(m!=6)pooled=min(pooled,up(count,F,m==7?1:3));
   if(m!=5)for(int i=0;i<3;i++)u[i]=min(u[i],up(n[i],f[i],m==6?0:m==7?2:3));
  }
 }
 bool good(int m)const{
  if(m==6)return pass();
  return pooled<=E && (m==5||*max_element(u,u+3)<=T);
 }
};
void direct(int m,int cap,const uint8_t*failures,const uint8_t*actions,int*out){
 Log s;
 for(int t=0;t<=cap;t++){
  if(t==cap||s.good(m)){record(out,s,s.good(m));return;}
  Log z=s;
  for(int q=s.count;q<cap*H;q++)z.see(m,actions[q],0);
  if(!z.good(m)){record(out,s,false);return;}
  for(int k=0;k<H;k++){
   int j=actions[s.count];s.see(m,j,failures[j*N+s.n[j]]);
  }
 }
}
extern "C" void gate(int m,int cap,int rows,const uint8_t *f,const uint8_t *a,int*out){
 for(int k=0;k<rows;k++){
  if(m<5)batches(m,cap,f+k*3*N,out+k*5);
  else direct(m,cap,f+k*3*N,a+k*N,out+k*5);
 }
}
// Evaluate all locked final count vectors, including clairvoyant ordering
// chosen using the observed sample pass totals within a build.
extern "C" void locked(int cap,int rows,const uint8_t*f,int*counts,int*any){
 int width=cap+1;
 for(int k=0;k<rows;k++){
  double g[3][B+1];
  for(int j=0;j<3;j++){
   double v=1.;int z=0;g[j][0]=1;
   for(int h=1;h<=cap;h++){
    for(int x=0;x<H;x++)z+=f[(k*3+j)*N+(h-1)*H+x];
    v=min(v,up(h*H,z));g[j][h]=v<=T?W[j]*v:1;
   }
  }
  for(int i=0;i<=cap;i++)for(int j=0;j<=cap-i;j++){
   if(g[0][i]+g[1][j]+g[2][cap-i-j]<=E){
    ++counts[i*width+j];any[k]=1;
   }
  }
 }
}
