package com.carriez.flutter_hbb;

interface IDisplayPowerService {
    void destroy() = 16777114;
    boolean setDisplayPowerMode(int mode) = 1;
    int getUid() = 2;
}
