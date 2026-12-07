#pragma once
#include "model.h"
#include <string>
#include <vector>
#include <cmath>
#include <cstring>
#include <algorithm>
namespace edge {
inline bool letter(char c){return c>='a'&&c<='z';}
inline bool digit(char c){return c>='0'&&c<='9';}
inline bool word(char c){return letter(c)||digit(c)||c=='_';}
inline void encode(std::string s,uint8_t x[128]){
 std::fill(x,x+128,0); for(char& c:s) if(c>='A'&&c<='Z') c+=32;
 for(size_t p=0;(p=s.find("\xe2\x80\x99",p))!=std::string::npos;) s.replace(p,3,"'");
 std::vector<std::string> t; int words=0,numbers=0,unknown=0;
 for(size_t i=0;i<s.size();){size_t a=i; if(letter(s[i])){while(i<s.size()&&letter(s[i]))++i; ++words;} else if(digit(s[i])){while(i<s.size()&&digit(s[i]))++i; if(i+1<s.size()&&s[i]=='.'&&digit(s[i+1])){++i;while(i<s.size()&&digit(s[i]))++i;} ++numbers;} else if(std::strchr("+*/-",s[i])&&s[i]!=0) ++i; else {++i;continue;} t.push_back(s.substr(a,i-a));}
 for(auto& a:t){std::string n=digit(a[0])?"num":a; bool found=false;for(int j=0;j<112;j++)if(n==VOCAB[j]){x[j]=1;found=true;} if(!found)++unknown;}
 for(size_t i=1;i<t.size();i++)for(int j=0;j<8;j++)if(t[i-1]+" "+t[i]==PHRASES[j])x[112+j]=1;
 x[120]=unknown>=1;x[121]=unknown>=3;x[122]=words>=4;x[123]=words>=7;x[124]=numbers>=1;x[125]=numbers>=2;x[126]=s.find('?')!=std::string::npos;
 const char* neg[]={"not","never","no","don't","dont","cannot","can't","cant","won't","wont","shouldn't","shouldnt","stop"};
 for(auto n:neg){size_t len=std::strlen(n);for(size_t p=0;(p=s.find(n,p))!=std::string::npos;++p)if((p==0||!word(s[p-1]))&&(p+len==s.size()||!word(s[p+len])))x[127]=1;}
}
inline void inferCPU(const uint8_t x[128],int16_t h[16],int32_t z[8]){
 for(int j=0;j<16;j++){int32_t a=NN_B1[j];for(int i=0;i<128;i++)if(x[i])a+=NN_W1[j*128+i];h[j]=a>0?a:0;}
 for(int j=0;j<8;j++){int32_t a=NN_B2[j];for(int i=0;i<16;i++)a+=int32_t(NN_W2[j*16+i])*h[i];z[j]=a;}
}
inline int select(const int32_t z[8],int& raw,double& score){raw=0;for(int j=1;j<8;j++)if(z[j]>z[raw])raw=j;double sum=0,second=0;for(int j=0;j<8;j++){double e=std::exp((double(z[j])-z[raw])*SCALE);sum+=e;if(j!=raw)second=std::max(second,e);}score=1/sum;return score<THRESHOLD||(1-second)/sum<MARGIN?7:raw;}
}
