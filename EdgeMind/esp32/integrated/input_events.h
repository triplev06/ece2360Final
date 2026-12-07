#pragma once
// Shared contract (Person 1 -> Person 2). Drivers only produce these named events;
// they never touch text. The editor never touches pins.
//
//   IR remote:  digits 1-9 -> EV_DIGIT, 0 -> EV_SPACE, delete -> EV_DELETE, send -> EV_SUBMIT
//   Joystick:   left/right/up/down -> EV_LEFT/RIGHT/UP/DOWN, center click -> EV_PRESS
//
// One event per deliberate press (debounce + ignore held repeats in the driver).

enum EventType {
  EV_NONE,
  EV_DIGIT,    // value 1..9 (0 is also accepted and treated as space)
  EV_SPACE,
  EV_DELETE,
  EV_SUBMIT,
  EV_LEFT,     // move cursor left
  EV_RIGHT,    // move cursor right
  EV_UP,       // cycle suggestion (or page up on a reply)
  EV_DOWN,     // accept suggestion (or page down on a reply)
  EV_PRESS     // reserved for word selection, no action yet
};

struct InputEvent {
  EventType type;
  int value;
};

inline const char* eventName(EventType t) {
  switch (t) {
    case EV_DIGIT:  return "DIGIT";
    case EV_SPACE:  return "SPACE";
    case EV_DELETE: return "DELETE";
    case EV_SUBMIT: return "SUBMIT";
    case EV_LEFT:   return "LEFT";
    case EV_RIGHT:  return "RIGHT";
    case EV_UP:     return "UP";
    case EV_DOWN:   return "DOWN";
    case EV_PRESS:  return "PRESS";
    default:        return "NONE";
  }
}
