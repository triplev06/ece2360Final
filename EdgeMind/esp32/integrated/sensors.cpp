
#include "sensors.h"
#include <DHT.h>
#include <math.h>
#include <string.h>

static DHT dht(DHT_PIN, DHT11);

static float temperature = NAN;
static float humidity = NAN;

static unsigned long lastRead = 0;
static bool sensorReady = false;

void sensorsBegin() {
  pinMode(LIGHT_PIN, INPUT);
  Serial.println("Photoresistor initialized on GPI34.");
  dht.begin();
  lastRead = millis();

  Serial.println("DHT11 initialized on GPIO21.");
}

void sensorsUpdate() {
  unsigned long now = millis();

  if (now - lastRead < SENSOR_INTERVAL_MS) {
    return;
  }

  lastRead = now;

  float t = dht.readTemperature();
  float h = dht.readHumidity();

  if (isnan(t) || isnan(h)) {
    sensorReady = false;
    Serial.println("[DHT11] Reading failed.");
    return;
  }

  temperature = t;
  humidity = h;
  sensorReady = true;

  Serial.printf(
    "[DHT11] Temperature: %.1f C | Humidity: %.1f%%\n",
    temperature, humidity
  );
}

bool readEdgeSensor(const char* topic, float& value) {

    // Photoresistor is independent of the DHT11.
    if (strcmp(topic, "light") == 0) {
        uint32_t total = 0;

        for (int i = 0; i < 16; i++) {
            total += analogRead(LIGHT_PIN);
        }

        value = total / 16.0f;

        Serial.printf("[Light] ADC: %.0f\n", value);

        return true;
    }

    if (!sensorReady) {
        return false;
    }

    if (strcmp(topic, "temperature") == 0) {
        value = temperature;
        return true;
    }

    if (strcmp(topic, "humidity") == 0) {
        value = humidity;
        return true;
    }

    return false;
}
  