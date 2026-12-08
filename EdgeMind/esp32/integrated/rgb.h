#pragma once
#include <Arduino.h>

#define RGB_RED_PIN   13
#define RGB_GREEN_PIN 32
#define RGB_BLUE_PIN  14

#define RGB_COMMON_ANODE false

enum class RgbStatus {
    Booting,
    Editing,
    ResponseSuccess,
    ResponseError
};

void rgbBegin();
void rgbSetStatus(RgbStatus status);