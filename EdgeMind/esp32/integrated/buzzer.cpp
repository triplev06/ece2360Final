
#include "buzzer.h"
#include <string.h>

static bool beeping = false;
static unsigned long beepStart = 0;

void buzzerBegin() {
    pinMode(BUZZER_PIN, OUTPUT);
    digitalWrite(BUZZER_PIN, LOW);

    Serial.println("Buzzer initialized on GPIO5.");
}

void buzzerUpdate() {
    if (beeping &&
        millis() - beepStart >= BUZZER_DURATION_MS) {

        digitalWrite(BUZZER_PIN, LOW);
        beeping = false;
    }
}

bool writeEdgeHardware(
    const char* device,
    const char* action
) {
    if (strcmp(device, "buzzer") != 0) {
        return false;
    }

    if (strcmp(action, "on") == 0) {
        beeping = false;
        digitalWrite(BUZZER_PIN, HIGH);
    }
    else if (strcmp(action, "off") == 0) {
        beeping = false;
        digitalWrite(BUZZER_PIN, LOW);
    }
    else if (strcmp(action, "beep") == 0) {
        digitalWrite(BUZZER_PIN, HIGH);
        beepStart = millis();
        beeping = true;
    }
    else {
        return false;
    }

    Serial.printf("[Buzzer] %s\n", action);
    return true;
}
