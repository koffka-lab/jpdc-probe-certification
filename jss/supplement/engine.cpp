// C++17 CPU engine. Every cap sees only the prefix it can buy.
// The full paths are computed once to allow many counterfactual caps.
#include <algorithm>
#include <cmath>
#include <map>
#include <tuple>
#include <vector>
#include <limits>
#include <cassert>
using namespace std;
const int S=16, INF=100000000;
using Vec=vector<double>;
using VI=vector<int>;
using Mat=vector<Vec>;
static map<tuple<int,int,double>,double> cache;
double upper(int n,int f,double alpha){
 if(f==n)return 1.;
 auto key=make_tuple(n,f,alpha);
 auto it=cache.find(key); if(it!=cache.end()) return it->second;
 const double t=lgamma(f+.5)+lgamma(n-f+.5)-lgamma(n+1.)-log(acos(-1.))+log(alpha);
 double l=double(f)/n,r=1;
 for(int k=0;k<54;k++){
   double m=(l+r)*.5;
   if(t - f*log(m)-(n-f)*log1p(-m)>0) r=m; else l=m;
 }
 return cache[key]=r;
}
extern "C" double endpoint(int n,int f,double alpha){return upper(n,f,alpha);}
double total(const Vec &w,const Vec &u){double s=0;for(int i=0;i<(int)u.size();i++)s+=w[i]*u[i];return s;}
// Strict comparison is conservative within the numerical tolerance for pruning.
int joint(const Mat& g,const VI& c,int b,double eps){
 Vec old(b+1,0.),now(b+1);
 for(int j=0;j<(int)c.size();++j){
   now=old;
   for(int r=0;r<=b;r++)now[r]+=g[j][0];
   for(int l=1;l<=(b/c[j]);l++){
     if(g[j][l]>=g[j][l-1]) continue;
     for(int r=l*c[j];r<=b;r++)
         now[r]=min(now[r],old[r-l*c[j]]+g[j][l]);
   }
   old.swap(now);
 }
 for(int r=0;r<=b;r++)if(old[r]<=eps+1e-12)return r;
 return b+1;
}
int marg(const Mat& g,const VI& c,int b,double eps,bool useBudget){
 double s=0;
 if(useBudget) for(int j=0;j<(int)c.size();j++)s+=g[j][b/c[j]];
 if(s>eps+1e-12)return b+1;
 int cost=0;
 for(int j=0;j<(int)c.size();++j){
   double cutoff=eps+1e-12-s+(useBudget?g[j][b/c[j]]:0.);
   auto p=lower_bound(g[j].begin(),g[j].begin()+1+b/c[j],cutoff,greater<double>());
   cost+=(p-g[j].begin())*c[j];
   if(cost>b)return b+1;
 }
 return cost;
}
extern "C" int bound(int k,int b,const int*cost,const double*vals,double eps,int mode){
 Mat g(k); VI c(cost,cost+k);
 for(int i=0;i<k;i++) g[i]=Vec(vals+i*(b+1),vals+i*(b+1)+1+b/c[i]);
 return mode==2?joint(g,c,b,eps):marg(g,c,b,eps,mode==1);
}
VI order(const Vec &w,const VI &c,int n){
 int k=w.size();VI h(k),seq;Vec target(k);double sum=0;
 for(int j=0;j<k;j++) sum+=target[j]=sqrt(w[j]/c[j]);
 for(int t=1;t<=n;t++){
   int best=0;double bestv=-1e10;
   for(int a=0;a<k;a++){
     double val=t*target[a]/sum-h[a];
     if(val>bestv){bestv=val;best=a;}
   }
   h[best]++;seq.push_back(best);
 }
 return seq;
}
// Mode 0 none, 1 guarded marginal, 2 budget marginal, 3 joint,
// 4 scheduled, 5 adaptive joint, 6 direct no screen, 7 direct scheduled,
// 8 adaptive no screen. c measured per individual call.
extern "C" void paths(int K,int L,const double *wp,const int *cp,double eps,double alpha,
 const int* prior,const int* counts,const int* pool,const int* fees,int bytime,int mode,
 int *spent,int *batches,int *accepted){
 bool direct=mode==6||mode==7, adaptive=mode==5||mode==8||mode==9;
 int k=direct?1:K;
 Vec w(wp,wp+k);VI c(cp,cp+k);
 if(direct){w[0]=1.;c[0]=1;}
 double a=alpha/k;
 VI seq=order(w,c,L+1),n(k),f(k),use(k); Vec u(k,1.),lo(k,0.);
 if(prior[0]>=0&&!direct)for(int i=0;i<k;i++){
    n[i]=S;f[i]=prior[i];u[i]=upper(S,f[i],a);lo[i]=1.-upper(S,S-f[i],a);
 }
 int M=L*S,x=0,h=0;
 // h = smallest total token cap for which this state is reached.
 for(int t=0;;t++){
   bool pass=total(w,u)<=eps;
   int j=seq[t];
   if(adaptive){
     double best=-1;
     for(int i=0;i<k;i++){
       double v=w[i]*max(0.,u[i]-lo[i])/c[i];
       if(v>best){best=v;j=i;}
     }
   }
   int fee=t==L?M+1:(direct?fees[t]:S*c[j]);
   int need=fee;
   if(pass||x+fee>M)need=M+1;
   else if(mode==7){
      int cost=0;need=M+1;
      for(int q=t;q<L&&cost+fees[q]<=M-x;q++){
         cost+=fees[q];
         if(upper(n[0]+(q-t+1)*S,f[0],a)<=eps+1e-12){need=cost;break;}
      }
   }else if(mode==4){
      Vec v=u; VI d=n;
      int cost=0; need=M+1;
      for(int q=t;q<L&&cost+S*c[seq[q]]<=M-x;q++){
        int i=seq[q];cost+=S*c[i];d[i]+=S;
        v[i]=min(v[i],upper(d[i],f[i],a));
        if(total(w,v)<=eps+1e-12){need=cost;break;}
      }
   }else if((mode==1&&t>=4)||mode==2||mode==3||mode==5||mode==9){
     int b=(M-x)/S;
     Mat g(k);
     for(int i=0;i<k;i++){
        g[i].push_back(w[i]*u[i]);
        for(int r=1;r<=b/c[i];r++)g[i].push_back(min(g[i].back(),w[i]*upper(n[i]+r*S,f[i],a)));
     }
     int cut=0;
     if(mode==1) cut=marg(g,c,b,eps,false);
     else if(mode==2||mode==9){
        int low=0,high=b+1;
        while(low<high){int mid=(low+high)/2;
          if(marg(g,c,mid,eps,true)<=mid)high=mid;else low=mid+1;
        }cut=low;
     }else cut=joint(g,c,b,eps);
     need=max(fee,S*cut);
   }
   int lim=min(M+1,x+need);
   for(;h<lim;h++){spent[h]=x;batches[h]=t;accepted[h]=pass;}
   if(h>M)return;
   f[j]+=direct?pool[t]:counts[j*L+(bytime?t:use[j])];
   n[j]+=S;use[j]++;x+=fee;
   u[j]=min(u[j],upper(n[j],f[j],a));
   if(adaptive)lo[j]=max(lo[j],1.-upper(n[j],n[j]-f[j],a));
 }
}
