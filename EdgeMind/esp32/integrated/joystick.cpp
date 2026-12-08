
#include <Arduino.h>
#include "joystick.h"

static EventType heldDir = EV_NONE;

static unsigned long dirSince = 0;
static unsigned long lastRepeat = 0;

static int btnStable = HIGH;
static int btnLastRaw = HIGH;
static unsigned long btnChangedAt = 0;

static int centerX = 2048;
static int centerY = 2048;

static void readXY(int& x, int& y) {
  x = analogRead(JOY_PIN_X);
  y = analogRead(JOY_PIN_Y);

  if (JOY_SWAP_XY) {
    int t = x;
    x = y;
    y = t;
  }

  if (JOY_INVERT_X) x = 4095 - x;
  if (JOY_INVERT_Y) y = 4095 - y;
}

void joystickBegin() {
  pinMode(JOY_PIN_SW, INPUT_PULLUP);
  analogReadResolution(12);

  Serial.println("Calibrating joystick...");
  Serial.println("Leave joystick centered.");

  delay(500);

  long sumX = 0;
  long sumY = 0;

  for (int i = 0; i < JOY_CALIBRATION_SAMPLES; i++) {
    int x, y;
    readXY(x, y);

    sumX += x;
    sumY += y;

    delay(5);
  }

  centerX = sumX / JOY_CALIBRATION_SAMPLES;
  centerY = sumY / JOY_CALIBRATION_SAMPLES;

  btnStable = digitalRead(JOY_PIN_SW);
  btnLastRaw = btnStable;
  btnChangedAt = millis();

  heldDir = EV_NONE;

  Serial.printf(
    "Joystick calibrated: X=%d Y=%d SW=%d\n",
    centerX, centerY, btnStable
  );
}

static EventType readDirection() {
  int x, y;
  readXY(x, y);

  int dx = x - centerX;
  int dy = y - centerY;

  // Normalize each direction independently.
  float nx = (dx < 0)
    ? (float)dx / JOY_X_LEFT_DELTA
    : (float)dx / JOY_X_RIGHT_DELTA;

  float ny = (dy < 0)
    ? (float)dy / JOY_Y_UP_DELTA
    : (float)dy / JOY_Y_DOWN_DELTA;

  // Neither axis has left its dead zone.
  if (fabsf(nx) < 1.0f && fabsf(ny) < 1.0f) {
    return EV_NONE;
  }

  // Stronger normalized axis wins.
  if (fabsf(nx) >= 1.0f &&
    fabsf(nx) * 1.3f >= fabsf(ny)) {
      return nx < 0 ? EV_LEFT : EV_RIGHT;
  }

  return ny < 0 ? EV_UP : EV_DOWN;
}

bool joystickPoll(InputEvent& ev, unsigned long now) {
  // Debounce joystick button.
  int raw = digitalRead(JOY_PIN_SW);

  if (raw != btnLastRaw) {
    btnLastRaw = raw;
    btnChangedAt = now;
  }

  if (now - btnChangedAt >= JOY_DEBOUNCE_MS
      && raw != btnStable) {

    btnStable = raw;

    if (btnStable == LOW) {
      ev = {EV_PRESS, 0};
      return true;
    }
  }

  EventType dir = readDirection();

  // Register new directional movement.
  if (dir != heldDir) {
    heldDir = dir;
    dirSince = lastRepeat = now;

    if (dir != EV_NONE) {
      ev = {dir, 0};
      return true;
    }

    return false;
  }

  // Repeat only left/right when held.
  bool repeats = (dir == EV_LEFT || dir == EV_RIGHT);

  if (repeats
      && now - dirSince >= JOY_REPEAT_DELAY_MS
      && now - lastRepeat >= JOY_REPEAT_RATE_MS) {

    lastRepeat = now;
    ev = {dir, 0};
    return true;
  }

  return false;
}

void joystickPrintRaw() {
  int x, y;
  readXY(x, y);

  Serial.printf(
    "X=%4d Y=%4d SW=%d | dX=%5d dY=%5d\n",
    x, y, digitalRead(JOY_PIN_SW),
    x - centerX, y - centerY
  );
}
