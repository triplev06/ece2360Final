// EdgeMind, Person 2: text editor & controls.
// Inputs: SunFounder joystick module (live) + Serial Monitor keys (115200) for testing.
// The IR remote plugs into pollDrivers() the same way once its driver is ready.
//
// Serial keys (type, then press Enter):
//   1-9  phone keys (multi-tap)      0 or space  space
//   a/d  joystick left/right         w/s         joystick up (cycle) / down (accept)
//   x    delete                      k           submit (OK)
//   p    joystick press              _           wait 800 ms (lets a multi-tap commit)
//   j    toggle raw joystick readings (to check direction / orientation)
//
// Example: "44_33_555_555_666" then "k" types and sends "hello".
// Keys on one line arrive within 700 ms, so "22" = b. Use _ or a new line to pause.
#include "input_events.h"
#include "ui.h"
#include "joystick.h"
#include "assistant.h"
#include "ir.h"
#include "sensors.h"
#include "buzzer.h"
#include "rgb.h"


// CPU first; enable only after checking both boards and unused GPIOs.
#define EDGE_USE_FPGA 1
#if EDGE_USE_FPGA
constexpr int FPGA_RX = 18;
constexpr int FPGA_TX = 19;
static_assert(FPGA_RX >= 0 && FPGA_TX >= 0 && FPGA_RX != FPGA_TX,
              "Set verified UART GPIOs first");
EdgeFpga fpga(Serial2);
#endif

// Ui copies the response into its pager synchronously. Keep storage alive.
const char* respondToEditor(const char* question) {
  static String answer;

  Serial.printf("[DEBUG] Question: %s\n", question);
  Serial.println("[DEBUG] Starting inference...");

  unsigned long start = micros();

  answer = askEdgeMind(String(question));
  if (edgeLastResponseSuccessful()) {
    rgbSetStatus(RgbStatus::ResponseSuccess);
  } else {
    rgbSetStatus(RgbStatus::ResponseError);
  }

  unsigned long elapsed = micros() - start;

  Serial.println("[DEBUG] Inference complete");
  Serial.printf("[DEBUG] Time: %lu us\n", elapsed);
  Serial.printf("[%s] ", edgeLastBackend());
  Serial.println(answer);

  return answer.c_str();
}

#define USE_LCD 1

#if USE_LCD
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
LiquidCrystal_I2C lcd(0x27, LCD_COLS, LCD_ROWS);
#endif

Ui ui;
bool showJoyRaw = false;

// Every hardware input feeds in here: fill ev and return true, one event per press.
bool pollDrivers(InputEvent& ev) {
  if (irPoll(ev)) return true;
  if (joystickPoll(ev, millis())) return true;
  return false;
}

bool serialKeyToEvent(char c, InputEvent& ev) {
  if (c >= '1' && c <= '9') { ev = {EV_DIGIT, c - '0'}; return true; }
  switch (c) {
    case '0': case ' ': ev = {EV_SPACE, 0};  return true;
    case 'a': ev = {EV_LEFT, 0};   return true;
    case 'd': ev = {EV_RIGHT, 0};  return true;
    case 'w': ev = {EV_UP, 0};     return true;
    case 's': ev = {EV_DOWN, 0};   return true;
    case 'x': ev = {EV_DELETE, 0}; return true;
    case 'k': ev = {EV_SUBMIT, 0}; return true;
    case 'p': ev = {EV_PRESS, 0};  return true;
  }
  return false;
}

void drawScreen() {
  int col = ui.cursorCol();
  char border[LCD_COLS + 3];
  memset(border, '-', sizeof border - 1);
  border[0] = border[LCD_COLS + 1] = '+';
  border[LCD_COLS + 2] = '\0';
  Serial.println(border);
  Serial.printf("|%s|\n|%s|\n", ui.row(0), ui.row(1));
  Serial.println(border);
  if (col >= 0) Serial.printf(" %*s^ cursor\n", col, "");
#if USE_LCD
  lcd.setCursor(0, 0); lcd.print(ui.row(0));
  lcd.setCursor(0, 1); lcd.print(ui.row(1));
  if (col >= 0) { lcd.setCursor(col, 0); lcd.cursor(); } else lcd.noCursor();
#endif
}

void handle(const InputEvent& ev) {
    Serial.printf("event %s %d\n",
                  eventName(ev.type), ev.value);

    bool wasEditing = ui.mode() == Ui::EDITING;

    ui.handle(ev, millis());

    if (!wasEditing && ui.mode() == Ui::EDITING) {
        rgbSetStatus(RgbStatus::Editing);
    }

    if (wasEditing && ui.mode() == Ui::REPLY) {
        Serial.printf("SUBMITTED: \"%s\"\n",
                      ui.lastQuestion());
    }
}

void setup() {
  Serial.begin(115200);
  rgbBegin();
  delay(500);

  Serial.println("[BOOT] Starting EdgeMind");

  ui.setResponder(respondToEditor);
  Serial.println("[BOOT] Responder configured");

#if EDGE_USE_FPGA
  Serial2.begin(115200, SERIAL_8N1, FPGA_RX, FPGA_TX);
  setEdgeBackend(EdgeBackend::FPGA, &fpga);
#else
  setEdgeBackend(EdgeBackend::CPU);
#endif

  Serial.println("[BOOT] Backend configured");
  
#if EDGE_USE_FPGA
  delay(1000);

  Serial.println("[BOOT] Testing FPGA inference...");

  String testAnswer = askEdgeMind("hello");

  Serial.printf("[BOOT] Backend: %s\n", edgeLastBackend());
  Serial.printf("[BOOT] Response: %s\n", testAnswer.c_str());
#endif

#if USE_LCD
  Serial.println("[BOOT] Starting I2C");

  Wire.begin(26, 27);
  Wire.setClock(100000);

  Serial.println("[BOOT] Initializing LCD");

  lcd.init();
  lcd.backlight();
  lcd.clear();

  lcd.setCursor(0, 0);
  lcd.print("EdgeMind AI");
  lcd.setCursor(0, 1);
  lcd.print("Initializing...");

  Serial.println("[BOOT] LCD initialized");

  delay(1500);
  lcd.clear();
#endif

  Serial.println("[BOOT] Initializing joystick");

  joystickBegin();

  Serial.println("[BOOT] Joystick initialized");
  irBegin();
  sensorsBegin();
  buzzerBegin();

  setEdgeHardware(readEdgeSensor, writeEdgeHardware);

  delay(500);

  Serial.println("[BOOT] Drawing screen");

  drawScreen();
  rgbSetStatus(RgbStatus::Editing);

  Serial.println("[BOOT] Setup complete");
}

void loop() {
  sensorsUpdate();
  buzzerUpdate();
  InputEvent ev;
  if (pollDrivers(ev)) handle(ev);

  while (Serial.available()) {
    char c = Serial.read();
    if (c == '_') { delay(800); ui.tick(millis()); continue; }
    if (c == 'j') { showJoyRaw = !showJoyRaw; continue; }
    if (serialKeyToEvent(c, ev)) handle(ev);
  }

  if (showJoyRaw) {
    static unsigned long lastPrint = 0;
    if (millis() - lastPrint >= 250) { lastPrint = millis(); joystickPrintRaw(); }
  }

  ui.tick(millis());
  if (ui.takeChanged()) drawScreen();

  static int lastSW = -1;
  int sw = digitalRead(JOY_PIN_SW);

  if (sw!= lastSW) {
    Serial.printf("Joystick SW: %d\n", sw);
    lastSW = sw;
  }
}