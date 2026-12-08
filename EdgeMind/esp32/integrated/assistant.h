#pragma once
#include <Arduino.h>

// Return true only after a real successful reading/action.
// temperature: Celsius; humidity: percent; light: raw ADC count.
using EdgeSensorReader = bool (*)(const char* topic, float& value);
using EdgeHardwareWriter = bool (*)(const char* device, const char* action);
void setEdgeHardware(EdgeSensorReader reader, EdgeHardwareWriter writer);
String askEdgeMind(const String& question);

#include "fpga_backend.h"
enum class EdgeBackend { CPU, FPGA, Auto };
// FPGA object must outlive the chatbot. CPU is the default until configured.
void setEdgeBackend(EdgeBackend mode, EdgeFpga* fpga = nullptr);
const char* edgeLastBackend(); // CPU, FPGA, CPU fallback, FPGA error, or none
bool edgeLastResponseSuccessful();