// SPDX-License-Identifier: GPL-3.0-or-later
// Private stdin/stdout bridge for a local editor playtest. No sockets or game rules.
#include "shoal.hpp"
#include <cstdint>
#include <fstream>
#include <iterator>
#include <unistd.h>
#include <cerrno>
#include <cstdio>

HostAssets assets;HostAssets* acAssets=&assets;
namespace {
bool transfer(int fd,void* data,size_t count){
    auto* p=static_cast<uint8_t*>(data);
    while(count){
        ssize_t n=fd==0 ? ::read(0,p,count) : ::write(1,p,count);
        if(n<0 && errno==EINTR)continue;
        if(n<=0)return false;
        count-=size_t(n);p+=n;
    }
    return true;
}
bool response(const void* data,uint32_t bytes){
    return transfer(1,&bytes,sizeof bytes)&&transfer(1,const_cast<void*>(data),bytes);
}
bool status(int32_t v){return response(&v,sizeof v);}
template<typename T> bool array(const std::vector<T>& v){return response(v.data(),uint32_t(v.size()*sizeof(T)));}
}
int main(int argc,char* argv[]){
    if(argc!=2)return 2;
    std::unique_ptr<Shoal> bay;
    std::vector<uint8_t> plate;
    for(;;){
        int32_t cmd[5];
        if(!transfer(0,cmd,sizeof cmd)||cmd[0]==0)return 0;
        if(cmd[0]==16){
            int n=cmd[1],count=cmd[2]%10,seat=cmd[2]/10%10000,lab=(cmd[2]/100000)%10;
            if(n<1||n>50||count<2||count>6){if(!status(0))return 0;continue;}
            std::string name(argv[1]);char asset[40];std::snprintf(asset,sizeof asset,"bay%02d.bin",n);
            name=name.substr(0,name.find_last_of("/")+1)+asset;
            std::ifstream map(name,std::ios::binary);
            std::vector<uint8_t> raw(std::istreambuf_iterator<char>(map),{});
            if(!Shoal::valid(raw.data(),int(raw.size()))){if(!status(0))return 0;continue;}
            bay.reset();
            bay.reset(new Shoal(raw.data(),count,cmd[3],cmd[4],seat,lab!=0));
            if(!status(1))return 0;
            continue;
        }
        if(cmd[0]==21){bay.reset();if(!status(1))return 0;continue;}
        if(cmd[0]>=17&&cmd[0]<=20){
            if(!bay){if(!response(nullptr,0))return 0;continue;}
            bool ok=false;
            switch(cmd[0]){
            case 17:ok=status(bay->act(cmd[1],cmd[2],cmd[3],cmd[4]));break;
            case 18:bay->advance(std::min(cmd[1],240));ok=array(bay->facts());break;
            case 19:ok=array(bay->path(0,cmd[1]));break;
            case 20:plate.resize(Shoal::IMAGE+Shoal::QUADS);bay->paint(plate.data());ok=array(plate);break;
            }
            if(!ok)return 0;
            continue;
        }
        return 5;
    }
}
