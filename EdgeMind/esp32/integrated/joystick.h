
#pragma once
#include "input_events.h"

// ESP32 GPIO assignments
#define JOY_PIN_X  25
#define JOY_PIN_Y  33
#define JOY_PIN_SW 23

// Directional sensitivity
#define JOY_X_LEFT_DELTA   180
#define JOY_X_RIGHT_DELTA  200
#define JOY_Y_UP_DELTA     600
#define JOY_Y_DOWN_DELTA   220
// Orientation
#define JOY_SWAP_XY  0
#define JOY_INVERT_X 0
#define JOY_INVERT_Y 0

// Timing
#define JOY_REPEAT_DELAY_MS 400
#define JOY_REPEAT_RATE_MS  120
#define JOY_DEBOUNCE_MS     30

// Startup calibration
#define JOY_CALIBRATION_SAMPLES 64

void joystickBegin();
bool joystickPoll(InputEvent& ev, unsigned long nowMs);
void joystickPrintRaw();
