#pragma once
#include <Arduino.h>

// Caller owns and initializes a dedicated HardwareSerial at 115200, SERIAL_8N1.
// One request at a time; do not share this UART with other tasks or peripherals.
class EdgeFpga {
public:
    explicit EdgeFpga(HardwareSerial& port) : port_(port) {}
    bool infer(const uint8_t features[128], int32_t logits[8]);
    const char* error() const { return error_; }
private:
    HardwareSerial& port_;
    uint8_t seq_ = 0;
    const char* error_ = "not tested";
    static uint8_t crc8(const uint8_t* data, size_t n);
};
