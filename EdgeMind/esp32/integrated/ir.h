
#pragma once
#include "input_events.h"

#define IR_PIN 22

void irBegin();
bool irPoll(InputEvent& ev);
