#pragma once
#include "input_events.h"

// SunFounder ESP32 kit joystick module -> named events.
// Wiring (kit example 5.11): VRX -> IO34, VRY -> IO35, SW -> IO33, +5V -> 3.3V, GND -> GND.
// Power it from 3.3 V so the analog outputs stay within the ESP32's 0-3.3 V ADC range.
#define JOY_PIN_X   25
#define JOY_PIN_Y   33
#define JOY_PIN_SW  32     // LOW when pressed (built-in pull-up on the kit board)

// Raw readings are 0-4095. Rest position sits near the middle; past these limits = a push.
#define JOY_LOW     1000
#define JOY_HIGH    3000

// Fix orientation here if a direction comes out wrong (check with the "j" Serial command).
#define JOY_SWAP_XY   0    // 1 if left/right and up/down are swapped
#define JOY_INVERT_X  0    // 1 if left and right are reversed
#define JOY_INVERT_Y  0    // 1 if up and down are reversed

#define JOY_REPEAT_DELAY_MS 400   // hold left/right this long to start repeating
#define JOY_REPEAT_RATE_MS  120   // then one move every this many ms
#define JOY_DEBOUNCE_MS     30

void joystickBegin();
bool joystickPoll(InputEvent& ev, unsigned long nowMs);   // true = one event produced
void joystickPrintRaw();                                  // X/Y/SW readings to Serial
