// SPDX-License-Identifier: GPL-3.0-or-later
#include "state_guard.hpp"
#include "lifecycle.hpp"
#include "../application/state.hpp"
#include "../application/garden3d.hpp"
#include "../application/modes_ext.hpp"
#include <chrono>

extern "C" jfloatArray Java_com_xenris_liquidwarsos_NativeInterface_godotFrame(
    JNIEnv* env,jclass,jfloat x,jfloat y,jfloat w,jfloat h,jboolean all) {
    // Reads a completed immutable presentation snapshot, never the live State.
    auto data=garden3d::godotFrame(x,y,w,h,all);
    auto result=env->NewFloatArray(data.size());
    if(result)env->SetFloatArrayRegion(result,0,data.size(),data.data());
    return result;
}
extern "C" jbyteArray Java_com_xenris_liquidwarsos_NativeInterface_godotFog(JNIEnv* env,jclass,jint lastVersion){
    int ver=0;std::vector<uint8_t> bytes;
    if(!garden3d::fogData(ver,bytes)){
        std::lock_guard<std::mutex> g(nativeStateMutex);
        if(state&&!state->garden3D&&state->modes&&(state->modes->flags&ModesExt::FLAG_FOG)&&!state->modes->fogSmooth.empty()){
            ver=state->modes->fogVersion;
            if(ver==lastVersion)return env->NewByteArray(0);
            bytes=state->modes->fogSmooth;
        }else return env->NewByteArray(0);
    }
    if(ver==lastVersion||bytes.empty())return env->NewByteArray(0);
    std::vector<jbyte> out(4+bytes.size());
    out[0]=jbyte(ver&255);out[1]=jbyte((ver>>8)&255);out[2]=jbyte((ver>>16)&255);out[3]=jbyte((ver>>24)&255);
    for(size_t i=0;i<bytes.size();i++)out[4+i]=static_cast<jbyte>(bytes[i]);
    auto arr=env->NewByteArray(int(out.size()));
    if(arr)env->SetByteArrayRegion(arr,0,int(out.size()),out.data());
    return arr;
}
extern "C" jfloatArray Java_com_xenris_liquidwarsos_NativeInterface_godotStorm(JNIEnv* env,jclass){
    std::vector<float> s;
    {
        std::lock_guard<std::mutex> g(nativeStateMutex);
        if(state&&!state->garden3D&&state->modes&&(state->modes->flags&ModesExt::FLAG_TERRAIN_STORM)){
            s={float(state->modes->stormStage),float(state->modes->stormX),float(state->modes->stormY),float(state->modes->stormRadius),float(state->modes->stormTarget)};
        }
    }
    if(s.empty())garden3d::stormState(s);
    auto arr=env->NewFloatArray(int(s.size()));
    if(arr)env->SetFloatArrayRegion(arr,0,int(s.size()),s.data());
    return arr;
}
