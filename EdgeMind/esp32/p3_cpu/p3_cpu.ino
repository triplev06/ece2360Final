#include "assistant.h"

// Set to 1 only after confirming wiring and free ESP32 GPIOs.
#define EDGE_USE_FPGA 0
#if EDGE_USE_FPGA
// Replace these placeholders with verified, unused GPIO numbers.
constexpr int FPGA_RX = -1;
constexpr int FPGA_TX = -1;
static_assert(FPGA_RX >= 0 && FPGA_TX >= 0 && FPGA_RX != FPGA_TX,
              "Set verified ESP32 UART RX and TX GPIOs first");
EdgeFpga fpga(Serial2);
#endif

void setup(){
    Serial.begin(115200);
#if EDGE_USE_FPGA
    Serial2.begin(115200, SERIAL_8N1, FPGA_RX, FPGA_TX);
    setEdgeBackend(EdgeBackend::FPGA, &fpga); // strict test; Auto enables fallback
#endif
    Serial.println("EdgeMind chatbot ready");
}
void loop(){
    if(!Serial.available())return;
    String q=Serial.readStringUntil('\n');
    q.trim();
    if(!q.length())return;
    String answer=askEdgeMind(q);
    Serial.printf("[%s] ",edgeLastBackend());
    Serial.println(answer);
}
