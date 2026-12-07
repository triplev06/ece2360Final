#ifndef ARDUINO
#include "inference.h"
#include "vectors.h"
#include <iostream>
int main(){int passed=0,total=0;for(const auto& v:VECTORS){uint8_t x[128];int16_t h[16];int32_t z[8];int raw;double score;bool ok=true;if(v.question){edge::encode(v.question,x);ok=std::equal(x,x+128,v.x);}edge::inferCPU(v.x,h,z);int final=edge::select(z,raw,score);ok=ok&&std::equal(h,h+16,v.h)&&std::equal(z,z+8,v.z)&&raw==v.raw&&final==v.final;if(!ok)std::cout<<"FAIL "<<total<<"\n";passed+=ok;++total;}std::cout<<passed<<"/"<<total<<" exact matches\n";return passed!=total;}
#endif
