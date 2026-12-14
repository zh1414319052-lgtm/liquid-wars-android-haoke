// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <GLES/gl.h>
#include "assets.hpp"
#include "log.hpp"
#include "lodepng.hpp"

class ACLib {
    public:
        ACLib() = default;
        ~ACLib() = default;
        void glOrthogonal(float, float, float, float, float, float) {}
        void finish() {}
};

extern ACLib* acLib;
