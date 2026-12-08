#include "rgb.h"

static void setColor(bool r, bool g, bool b) {
    digitalWrite(RGB_RED_PIN, r ^ RGB_COMMON_ANODE);
    digitalWrite(RGB_GREEN_PIN, g ^ RGB_COMMON_ANODE);
    digitalWrite(RGB_BLUE_PIN, b ^ RGB_COMMON_ANODE);
}

void rgbBegin() {
    pinMode(RGB_RED_PIN, OUTPUT);
    pinMode(RGB_GREEN_PIN, OUTPUT);
    pinMode(RGB_BLUE_PIN, OUTPUT);

    rgbSetStatus(RgbStatus::Booting);

    Serial.println("RGB status LED initialized.");
}

void rgbSetStatus(RgbStatus status) {
    switch (status) {
        case RgbStatus::Booting:
            setColor(false, false, true);
            break;

        case RgbStatus::Editing:
            setColor(true, true, false);
            break;

        case RgbStatus::ResponseSuccess:
            setColor(false, true, false);
            break;

        case RgbStatus::ResponseError:
            setColor(true, false, false);
            break;
    }
}