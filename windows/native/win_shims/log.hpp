// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <android/log.h>
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "LWWin", __VA_ARGS__)
#define LOGW(...) __android_log_print(ANDROID_LOG_WARN, "LWWin", __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "LWWin", __VA_ARGS__)
