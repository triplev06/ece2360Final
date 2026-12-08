
#pragma once
#include <Arduino.h>

#define LIGHT_PIN 34
#define DHT_PIN 21
#define SENSOR_INTERVAL_MS 2000

void sensorsBegin();
void sensorsUpdate();
bool readEdgeSensor(const char* topic, float& value);
                        