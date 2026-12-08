
#pragma once
#include <Arduino.h>

#define BUZZER_PIN 5
#define BUZZER_DURATION_MS 250

void buzzerBegin();
void buzzerUpdate();

bool writeEdgeHardware(
    const char* device,
    const char* action
);
