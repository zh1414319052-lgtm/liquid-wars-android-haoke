// SPDX-License-Identifier: GPL-3.0-or-later
#include "state_guard.hpp"
#include "../application/shoal.hpp"
#include <memory>
#include <cstdio>
#include <cstdlib>
#include <jni.h>

namespace {
std::unique_ptr<Shoal> bay;
std::vector<uint8_t> plate;
jintArray integers(JNIEnv* env,const std::vector<int>& d){
    auto array=env->NewIntArray(jsize(d.size()));
    if(array&&!d.empty())env->SetIntArrayRegion(array,0,jsize(d.size()),d.data());
    return array;
}
jbyteArray bytes(JNIEnv* env,const std::vector<uint8_t>& data){
    auto result=env->NewByteArray(jsize(data.size()));
    if(result&&!data.empty())env->SetByteArrayRegion(result,0,jsize(data.size()),reinterpret_cast<const jbyte*>(data.data()));
    return result;
}
}

#define FJ_METHOD(x) Java_com_xenris_liquidwarsos_NativeInterface_fjord##x
extern "C" void FJ_METHOD(Stop)(JNIEnv*,jclass){
    std::lock_guard<std::mutex> lock(nativeStateMutex);bay.reset();
}

extern "C" jboolean FJ_METHOD(Bay)(JNIEnv*,jclass,jint number,jint teams,jint difficulty,jint seed,jint seat,jboolean practice){
    std::lock_guard<std::mutex> lock(nativeStateMutex);
    if(acAssets==nullptr||(!bay&&state!=nullptr)||number<1||number>50||teams<2||teams>6)return JNI_FALSE;
    int count=0;char path[48];
    std::snprintf(path,sizeof path,"shoals/bay%02d.bin",int(number));
    auto* data=acAssets->getFile(path,&count);
    if(!Shoal::valid(data,count)){std::free(data);return JNI_FALSE;}
    bay.reset();
    bay.reset(new Shoal(data,teams,difficulty,seed,seat,practice));
    std::free(data);
    return JNI_TRUE;
}
extern "C" jint FJ_METHOD(Helm)(JNIEnv*,jclass,jint kind,jint a,jint b,jint c){
    std::lock_guard<std::mutex> lock(nativeStateMutex);
    if(!bay||(bay->network&&kind!=Shoal::PROBE_HOLE))return -1;
    return bay->act(kind,a,b,c,bay->viewerSeat);
}
extern "C" jintArray FJ_METHOD(Tide)(JNIEnv* env,jclass,jint ticks){
    std::lock_guard<std::mutex> lock(nativeStateMutex);
    if(!bay)return env->NewIntArray(0);
    if(!bay->network)bay->advance(std::min(240,int(ticks)));
    return integers(env,bay->facts(bay->viewerSeat));
}
extern "C" jintArray FJ_METHOD(Lane)(JNIEnv* env,jclass,jint group){
    std::lock_guard<std::mutex> lock(nativeStateMutex);
    if(!bay)return env->NewIntArray(0);
    return integers(env,bay->path(bay->viewerSeat,group));
}
extern "C" jbyteArray FJ_METHOD(Ocean)(JNIEnv* env,jclass){
    std::lock_guard<std::mutex> lock(nativeStateMutex);
    if(!bay)return env->NewByteArray(0);
    plate.resize(Shoal::IMAGE+Shoal::QUADS);
    bay->paint(plate.data(),bay->viewerSeat);
    return bytes(env,plate);
}

extern "C" jlong FJ_METHOD(Seats)(JNIEnv*,jclass,jint mask,jint viewer){
    std::lock_guard<std::mutex> lock(nativeStateMutex);
    if(!bay||!bay->joinRoom(mask,viewer))return -1;
    return jlong(bay->digest());
}
extern "C" jlong FJ_METHOD(Frame)(JNIEnv* env,jclass,jint ticks,jintArray input,jboolean check){
    if(input==nullptr)return -1;
    int count=env->GetArrayLength(input);
    if(count>240||count%5)return -1;
    jint ops[240];
    if(count)env->GetIntArrayRegion(input,0,count,ops);
    if(env->ExceptionCheck())return -1;
    std::lock_guard<std::mutex> lock(nativeStateMutex);
    if(!bay)return -1;
    int status=bay->roomFrame(ticks,ops,count);
    if(status<0)return -1;
    return (jlong(status)<<32)|(check?jlong(bay->digest()):0);
}
