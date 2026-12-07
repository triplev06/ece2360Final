#include <Arduino.h>
#include "joystick.h"

static EventType heldDir = EV_NONE;
static unsigned long dirSince = 0, lastRepeat = 0;
static int btnStable = HIGH, btnLastRaw = HIGH;
static unsigned long btnChangedAt = 0;

void joystickBegin() {
  pinMode(JOY_PIN_SW, INPUT_PULLUP);   // harmless if the board already has a pull-up
  analogReadResolution(12);
}

static void readXY(int& x, int& y) {
  x = analogRead(JOY_PIN_X);
  y = analogRead(JOY_PIN_Y);
  if (JOY_SWAP_XY) { int t = x; x = y; y = t; }
  if (JOY_INVERT_X) x = 4095 - x;
  if (JOY_INVERT_Y) y = 4095 - y;
}

// Which way the stick is pushed, or EV_NONE at rest. On a diagonal the stronger axis wins.
static EventType readDirection() {
  int x, y;
  readXY(x, y);
  if (abs(x - 2048) >= abs(y - 2048)) {
    if (x < JOY_LOW)  return EV_LEFT;
    if (x > JOY_HIGH) return EV_RIGHT;
  } else {
    if (y < JOY_LOW)  return EV_UP;
    if (y > JOY_HIGH) return EV_DOWN;
  }
  return EV_NONE;
}

bool joystickPoll(InputEvent& ev, unsigned long now) {
  // Button: accept a change only after it has been steady for JOY_DEBOUNCE_MS.
  int raw = digitalRead(JOY_PIN_SW);
  if (raw != btnLastRaw) { btnLastRaw = raw; btnChangedAt = now; }
  if (now - btnChangedAt >= JOY_DEBOUNCE_MS && raw != btnStable) {
    btnStable = raw;
    if (btnStable == LOW) { ev = {EV_PRESS, 0}; return true; }
  }

  // Direction: one event when the stick leaves center. Left/right repeat while held,
  // so you can sweep the cursor; up/down fire once per push (cycling, paging).
  EventType dir = readDirection();
  if (dir != heldDir) {
    heldDir = dir;
    dirSince = lastRepeat = now;
    if (dir != EV_NONE) { ev = {dir, 0}; return true; }
    return false;
  }
  bool repeats = (dir == EV_LEFT || dir == EV_RIGHT);
  if (repeats && now - dirSince >= JOY_REPEAT_DELAY_MS && now - lastRepeat >= JOY_REPEAT_RATE_MS) {
    lastRepeat = now;
    ev = {dir, 0};
    return true;
  }
  return false;
}

void joystickPrintRaw() {
  int x, y;
  readXY(x, y);
  Serial.printf("joystick X=%4d Y=%4d SW=%d\n", x, y, digitalRead(JOY_PIN_SW));
}
