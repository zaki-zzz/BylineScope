// Enumerate all individual subsets once each, with no pair or sentence pruning.
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
using namespace std;
using I=int64_t;
using State=array<I,13>; // G and the twelve hit counts
State predicted, endpoint[2], effects[186];
int direction[13][13];
struct Stats {
    I freq[67]{}, ties{}, pairs[13][13]{};
};
Stats out[2][4][2][2];
int sign(const State &x,int i,int j) {
    I z=x[i]*(x[0]+predicted[j])-x[j]*(x[0]+predicted[i]);
    return (z>0)-(z<0);
}
void record(int b,int k,const State &x) {
    int fmax=x[0]==endpoint[b][0], inv=0;
    bool tied=false;
    for(int j=2;j<=12;++j) {
        for(int i=1;i<j;++i) {
            int order=sign(x,i,j);
            if(order==0) tied=true;
            if(order*direction[i][j]<0) {
                ++inv;
                for(int f=0;f<=fmax;++f){
                    if(j<=10)++out[b][k][0][f].pairs[i][j];
                    ++out[b][k][1][f].pairs[i][j];
                }
            }
        }
        if(j==10||j==12) for(int f=0;f<=fmax;++f){
            Stats &a=out[b][k][j==12][f];
            ++a.freq[inv];
            a.ties+=tied;
        }
    }
}
void enumerate(int b,int k,int next,const State &x){
    record(b,k,x);
    if(k==3)return;
    for(int r=next;r<186;++r) {
        State y=x;
        for(int h=0;h<=12;++h)y[h]+=(1-2*b)*effects[r][h];
        enumerate(b,k+1,r+1,y);
    }
}
int main(){
    for(int i=1;i<=12;++i)cin>>predicted[i];
    for(auto &e:endpoint)for(auto &v:e)cin>>v;
    for(auto &e:effects)for(auto &v:e)cin>>v;
    if(!cin)return 1;
    for(int b=0;b<2;++b){
        for(int i=1;i<=12;++i)for(int j=i+1;j<=12;++j) {
            direction[i][j]=sign(endpoint[b],i,j);
            if(!direction[i][j])throw runtime_error("endpoint tie");
        }
        enumerate(b,0,0,endpoint[b]);
        for(int k=0;k<=3;++k)for(int m=0;m<=1;++m)for(int f=0;f<=1;++f) {
            Stats &a=out[b][k][m][f];
            int n=10+2*m;
            cout<<b<<' '<<k<<' '<<n<<' '<<f<<' '<<a.ties;
            for(auto u:a.freq)cout<<' '<<u;
            for(int i=1;i<=n;++i)for(int j=i+1;j<=n;++j)cout<<' '<<a.pairs[i][j];
            cout<<'\n';
        }
    }
}
