// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdlib>
#include <string>

class ACAssets {
    private:
        std::string rootDir;
        std::string pcMapsDir;
    public:
        explicit ACAssets(const std::string& root = "");
        void setRoot(const std::string& root);
        void setPcMapsDir(const std::string& dir);
        const std::string& getRoot() const { return rootDir; }
        const std::string& getPcMapsDir() const { return pcMapsDir; }
        unsigned char* getFile(const char* fileName, int* size);
        unsigned int getFileSize(const char* fileName);
};

extern ACAssets* acAssets;
