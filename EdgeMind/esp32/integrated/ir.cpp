
#include <Arduino.h>
#include <IRremote.hpp>
#include "ir.h"

void irBegin() {
  IrReceiver.begin(IR_PIN, DISABLE_LED_FEEDBACK);
  Serial.println("IR receiver ready.");
}

bool irPoll(InputEvent& ev) {
  if (!IrReceiver.decode()) {
    return false;
  }

  uint16_t command = IrReceiver.decodedIRData.command;
  uint16_t address = IrReceiver.decodedIRData.address;
  uint8_t flags = IrReceiver.decodedIRData.flags;

  IrReceiver.resume();

  // Ignore held-button repeat frames.
  if (flags & IRDATA_FLAGS_IS_REPEAT) {
    return false;
  }

  // Ignore corrupted frames.
  if (flags & IRDATA_FLAGS_PARITY_FAILED) {
    return false;
  }

  // Only accept commands from our remote address.
  if (address != 0x00) {
    return false;
  }

  switch (command) {
    case 0x16: ev = {EV_SPACE, 0};  break;

    case 0x0C: ev = {EV_DIGIT, 1}; break;
    case 0x18: ev = {EV_DIGIT, 2}; break;
    case 0x5E: ev = {EV_DIGIT, 3}; break;
    case 0x08: ev = {EV_DIGIT, 4}; break;
    case 0x1C: ev = {EV_DIGIT, 5}; break;
    case 0x5A: ev = {EV_DIGIT, 6}; break;
    case 0x42: ev = {EV_DIGIT, 7}; break;
    case 0x52: ev = {EV_DIGIT, 8}; break;
    case 0x4A: ev = {EV_DIGIT, 9}; break;

    case 0x09: ev = {EV_DOWN, 0};   break;
    case 0x15: ev = {EV_DELETE, 0}; break;
    case 0x45: ev = {EV_SUBMIT, 0}; break;

    default:
      return false;
  }

  return true;
}
