#include <Arduino.h>
#include "BluetoothSerial.h"

#if defined(__has_include)
#if __has_include("heltec.h")
#include "heltec.h"
#define SKYLINE_HAVE_HELTEC_DISPLAY 1
#endif
#endif

#ifndef SKYLINE_HAVE_HELTEC_DISPLAY
#define SKYLINE_HAVE_HELTEC_DISPLAY 0
#endif

#if !defined(CONFIG_BT_ENABLED) || !defined(CONFIG_BLUEDROID_ENABLED)
#error Bluetooth is not enabled for this ESP32 build.
#endif

/*
  M1 Heltec bridge bring-up defaults.

  Bench focus:
  - query the OBD adapter on a fixed PID schedule
  - emit Pi-consumable JSON over UART at 115200 baud
  - keep enough local OLED state to debug pairing, timing, and stale values
*/

constexpr unsigned long kSerialBaudRate = 115200;
constexpr char kBluetoothLocalName[] = "SkylineBridge";
constexpr char kBluetoothPeerName[] = "OBDII";
constexpr unsigned long kHeartbeatIntervalMs = 2000;
constexpr unsigned long kReconnectIntervalMs = 5000;
constexpr unsigned long kPidIntervalMs = 1200;
constexpr unsigned long kResponseTimeoutMs = 2500;
constexpr unsigned long kDisplayRefreshMs = 250;
constexpr unsigned long kDisplayPageIntervalMs = 3000;
constexpr unsigned long kVehicleDataStaleMs = 7500;

const char* kPidSchedule[] = {"010C", "010D", "0105", "012F"};
constexpr size_t kPidScheduleCount = sizeof(kPidSchedule) / sizeof(kPidSchedule[0]);

struct MetricValue {
  bool available;
  float value;
  const char* unit;
  uint8_t decimals;
};

struct DecodedPid {
  const char* field;
  const char* unit;
  float value;
  uint8_t decimals;
};

BluetoothSerial SerialBT;
bool gAdapterConnected = false;
bool gAdapterInitialized = false;
String gAdapterStatus = "booting";
String gPendingCommand;
String gRxBuffer;
String gLastPidSent = "--";
String gLastResponsePid = "--";
String gLastUnhandledLine = "";
size_t gPidIndex = 0;
size_t gDisplayPage = 0;
unsigned long gLastHeartbeatMs = 0;
unsigned long gLastHeartbeatSentMs = 0;
unsigned long gLastConnectAttemptMs = 0;
unsigned long gLastPidRequestMs = 0;
unsigned long gPendingCommandMs = 0;
unsigned long gLastResponseMs = 0;
unsigned long gLastFrameMs = 0;
unsigned long gLastDisplayRefreshMs = 0;
unsigned long gLastDisplayPageMs = 0;
unsigned long gFrameCount = 0;
unsigned long gDecodeErrorCount = 0;
unsigned long gTimeoutCount = 0;
unsigned long gUnhandledLineCount = 0;

MetricValue gEngineRpm = {false, 0.0f, "rpm", 0};
MetricValue gSpeedKph = {false, 0.0f, "kph", 0};
MetricValue gCoolantTempC = {false, 0.0f, "c", 0};
MetricValue gFuelLevelPct = {false, 0.0f, "%", 1};

void setMetric(MetricValue* metric, float value, const char* unit, uint8_t decimals) {
  metric->available = true;
  metric->value = value;
  metric->unit = unit;
  metric->decimals = decimals;
}

String ageText(unsigned long sinceMs) {
  if (!sinceMs) {
    return "--";
  }
  unsigned long age = millis() - sinceMs;
  if (age < 10000) {
    return String(age) + "ms";
  }
  return String(age / 1000) + "s";
}

String metricLine(const char* label, const MetricValue& metric) {
  if (!metric.available) {
    return String(label) + ": --";
  }
  return String(label) + ":" + String(metric.value, static_cast<unsigned int>(metric.decimals)) + metric.unit;
}

bool vehicleDataIsStale() {
  return gLastResponseMs && (millis() - gLastResponseMs > kVehicleDataStaleMs);
}

void emitJsonLine(const String& line) {
  Serial.println(line);
  gFrameCount += 1;
  gLastFrameMs = millis();
}

void emitStatus(const char* status) {
  gAdapterStatus = status;
  emitJsonLine(
    String("{\"source\":\"vehicle\",\"type\":\"adapter_status\",\"adapter_status\":\"") +
    status +
    "\",\"peer_name\":\"" +
    kBluetoothPeerName +
    "\",\"transport\":\"bluetooth\"}"
  );
}

void emitObdRequest(const char* pid) {
  gLastPidSent = pid;
  emitJsonLine(
    String("{\"source\":\"vehicle\",\"type\":\"obd_request\",\"pid\":\"") +
    pid +
    "\",\"peer_name\":\"" +
    kBluetoothPeerName +
    "\"}"
  );
}

bool decodeObdResponse(const String& pid, const String& raw, DecodedPid* decoded) {
  unsigned int a = 0;
  unsigned int b = 0;

  if (pid == "0C" && sscanf(raw.c_str(), "41 0C %x %x", &a, &b) == 2) {
    decoded->field = "engine_rpm";
    decoded->unit = "rpm";
    decoded->value = ((a * 256) + b) / 4.0f;
    decoded->decimals = 0;
    return true;
  }
  if (pid == "0D" && sscanf(raw.c_str(), "41 0D %x", &a) == 1) {
    decoded->field = "speed_kph";
    decoded->unit = "kph";
    decoded->value = static_cast<float>(a);
    decoded->decimals = 0;
    return true;
  }
  if (pid == "05" && sscanf(raw.c_str(), "41 05 %x", &a) == 1) {
    decoded->field = "coolant_temp_c";
    decoded->unit = "c";
    decoded->value = static_cast<float>(static_cast<int>(a) - 40);
    decoded->decimals = 0;
    return true;
  }
  if (pid == "2F" && sscanf(raw.c_str(), "41 2F %x", &a) == 1) {
    decoded->field = "fuel_level_pct";
    decoded->unit = "%";
    decoded->value = (100.0f / 255.0f) * static_cast<float>(a);
    decoded->decimals = 1;
    return true;
  }
  return false;
}

void storeDecodedValue(const String& pid, const DecodedPid& decoded) {
  if (pid == "0C") {
    setMetric(&gEngineRpm, decoded.value, decoded.unit, decoded.decimals);
    return;
  }
  if (pid == "0D") {
    setMetric(&gSpeedKph, decoded.value, decoded.unit, decoded.decimals);
    return;
  }
  if (pid == "05") {
    setMetric(&gCoolantTempC, decoded.value, decoded.unit, decoded.decimals);
    return;
  }
  if (pid == "2F") {
    setMetric(&gFuelLevelPct, decoded.value, decoded.unit, decoded.decimals);
  }
}

void emitObdResponse(const String& pid, const String& raw) {
  gLastResponsePid = pid;
  gLastResponseMs = millis();

  DecodedPid decoded = {"", "", 0.0f, 0};
  String message =
    String("{\"source\":\"vehicle\",\"type\":\"obd_response\",\"pid\":\"") +
    pid +
    "\",\"peer_name\":\"" +
    kBluetoothPeerName +
    "\"";

  if (decodeObdResponse(pid, raw, &decoded)) {
    storeDecodedValue(pid, decoded);
    message +=
      String(",\"field\":\"") +
      decoded.field +
      "\",\"value\":" +
      String(decoded.value, static_cast<unsigned int>(decoded.decimals)) +
      ",\"unit\":\"" +
      decoded.unit +
      "\"";
  } else {
    gDecodeErrorCount += 1;
  }

  message += String(",\"raw\":\"") + raw + "\"}";
  emitJsonLine(message);
}

void emitHeartbeat(const char* status) {
  gLastHeartbeatSentMs = millis();
  emitJsonLine(
    String("{\"source\":\"vehicle\",\"type\":\"bridge_heartbeat\",\"adapter_status\":\"") +
    (String(status) == "ok" ? "online" : status) +
    "\",\"status\":\"" +
    status +
    "\",\"peer_name\":\"" +
    kBluetoothPeerName +
    "\"}"
  );
}

void clearBridgeState() {
  gAdapterInitialized = false;
  gPendingCommand = "";
  gRxBuffer = "";
  gPidIndex = 0;
}

void sendAdapterCommand(const String& command, bool trackPid) {
  SerialBT.print(command);
  SerialBT.print("\r");
  if (!trackPid) {
    return;
  }

  gPendingCommand = command;
  gPendingCommandMs = millis();
  emitObdRequest(command.substring(command.length() - 2).c_str());
}

void initializeAdapter() {
  const char* setupCommands[] = {"ATZ", "ATE0", "ATL0", "ATS0", "ATH0", "ATSP0"};
  emitStatus("configuring");
  for (size_t i = 0; i < (sizeof(setupCommands) / sizeof(setupCommands[0])); ++i) {
    sendAdapterCommand(String(setupCommands[i]), false);
    delay(i == 0 ? 800 : 250);
  }
  gAdapterInitialized = true;
  gPendingCommand = "";
  emitStatus("online");
}

bool connectToAdapter() {
  gLastConnectAttemptMs = millis();
  emitStatus("searching");
  if (!SerialBT.connect(kBluetoothPeerName)) {
    emitStatus("offline");
    return false;
  }

  gAdapterConnected = true;
  clearBridgeState();
  emitStatus("connected");
  delay(250);
  initializeAdapter();
  return true;
}

void noteLineError(const String& line) {
  gUnhandledLineCount += 1;
  gLastUnhandledLine = line;
}

void handleAdapterLine(String line) {
  line.trim();
  if (!line.length()) {
    return;
  }

  String upper = line;
  upper.toUpperCase();

  if (upper == "OK") {
    return;
  }
  if (upper == "SEARCHING..." || upper == "SEARCHING") {
    emitStatus("searching");
    return;
  }
  if (upper == "NO DATA" || upper == "UNABLE TO CONNECT") {
    gTimeoutCount += 1;
    gPendingCommand = "";
    gLastUnhandledLine = upper;
    return;
  }
  if (gPendingCommand.length() && upper == gPendingCommand) {
    return;
  }
  if (upper.startsWith("AT")) {
    return;
  }
  if (upper.startsWith("41 ")) {
    emitObdResponse(upper.substring(3, 5), upper);
    gPendingCommand = "";
    return;
  }

  noteLineError(upper);
}

void handleAdapterInput() {
  while (SerialBT.available()) {
    char c = static_cast<char>(SerialBT.read());
    if (c == '\r' || c == '\n' || c == '>') {
      if (gRxBuffer.length()) {
        handleAdapterLine(gRxBuffer);
        gRxBuffer = "";
      }
      continue;
    }
    gRxBuffer += c;
  }
}

void pollVehicle() {
  if (!gAdapterInitialized) {
    return;
  }
  if (gPendingCommand.length()) {
    if (millis() - gPendingCommandMs > kResponseTimeoutMs) {
      gTimeoutCount += 1;
      gLastUnhandledLine = "TIMEOUT";
      gPendingCommand = "";
    }
    return;
  }
  if (millis() - gLastPidRequestMs < kPidIntervalMs) {
    return;
  }

  gLastPidRequestMs = millis();
  String pid = String(kPidSchedule[gPidIndex]);
  gPidIndex = (gPidIndex + 1) % kPidScheduleCount;
  sendAdapterCommand(pid, true);
}

#if SKYLINE_HAVE_HELTEC_DISPLAY
void initDisplay() {
  Heltec.begin(true, false, false);
  Heltec.display->clear();
  Heltec.display->setTextAlignment(TEXT_ALIGN_LEFT);
  Heltec.display->setFont(ArialMT_Plain_10);
  Heltec.display->drawString(0, 0, "Skyline bridge");
  Heltec.display->drawString(0, 12, "OLED debug ready");
  Heltec.display->display();
}

void drawDisplayLine(int row, const String& text) {
  Heltec.display->drawString(0, row * 10, text);
}

void renderDisplayPage() {
  Heltec.display->clear();
  Heltec.display->setTextAlignment(TEXT_ALIGN_LEFT);
  Heltec.display->setFont(ArialMT_Plain_10);

  switch (gDisplayPage) {
    case 0:
      drawDisplayLine(0, "Skyline bridge");
      drawDisplayLine(1, String("State: ") + gAdapterStatus);
      drawDisplayLine(2, String("Peer: ") + kBluetoothPeerName);
      drawDisplayLine(3, String("BT:") + (gAdapterConnected ? "on" : "off") + " Init:" + (gAdapterInitialized ? "on" : "off"));
      drawDisplayLine(4, String("PID: ") + gLastPidSent + " Resp:" + gLastResponsePid);
      drawDisplayLine(5, String("Pend: ") + (gPendingCommand.length() ? ageText(gPendingCommandMs) : "idle"));
      break;
    case 1:
      drawDisplayLine(0, "Bridge timing");
      drawDisplayLine(1, String("Req age: ") + ageText(gLastPidRequestMs));
      drawDisplayLine(2, String("Resp age: ") + ageText(gLastResponseMs));
      drawDisplayLine(3, String("HB age: ") + ageText(gLastHeartbeatSentMs));
      drawDisplayLine(4, String("UART age: ") + ageText(gLastFrameMs));
      drawDisplayLine(5, String("Last: ") + (gLastUnhandledLine.length() ? gLastUnhandledLine : "ok"));
      break;
    case 2:
      drawDisplayLine(0, "UART health");
      drawDisplayLine(1, String("Baud: ") + kSerialBaudRate);
      drawDisplayLine(2, String("Frames: ") + gFrameCount);
      drawDisplayLine(3, String("Decode: ") + gDecodeErrorCount);
      drawDisplayLine(4, String("TO: ") + gTimeoutCount + " Unh:" + gUnhandledLineCount);
      drawDisplayLine(5, String("Status: ") + gAdapterStatus);
      break;
    default:
      drawDisplayLine(0, vehicleDataIsStale() ? "Vehicle stale" : "Vehicle live");
      drawDisplayLine(1, metricLine("RPM", gEngineRpm));
      drawDisplayLine(2, metricLine("SPD", gSpeedKph));
      drawDisplayLine(3, metricLine("CLT", gCoolantTempC));
      drawDisplayLine(4, metricLine("Fuel", gFuelLevelPct));
      drawDisplayLine(5, String("Age: ") + ageText(gLastResponseMs));
      break;
  }

  Heltec.display->display();
}

void refreshDisplayIfDue() {
  unsigned long now = millis();
  if (now - gLastDisplayPageMs >= kDisplayPageIntervalMs) {
    gDisplayPage = (gDisplayPage + 1) % 4;
    gLastDisplayPageMs = now;
  }
  if (now - gLastDisplayRefreshMs < kDisplayRefreshMs) {
    return;
  }
  gLastDisplayRefreshMs = now;
  renderDisplayPage();
}
#else
void initDisplay() {}
void refreshDisplayIfDue() {}
#endif

void setup() {
  Serial.begin(kSerialBaudRate);
  SerialBT.begin(kBluetoothLocalName, true);
  initDisplay();
  gLastConnectAttemptMs = millis() - kReconnectIntervalMs;
  gLastDisplayPageMs = millis();
  delay(300);
  emitStatus("booting");
}

void loop() {
  if (millis() - gLastHeartbeatMs > kHeartbeatIntervalMs) {
    gLastHeartbeatMs = millis();
    emitHeartbeat(gAdapterConnected ? "ok" : "searching");
  }

  if (gAdapterConnected && !SerialBT.connected(0)) {
    gAdapterConnected = false;
    clearBridgeState();
    emitStatus("offline");
  }

  if (!gAdapterConnected && millis() - gLastConnectAttemptMs > kReconnectIntervalMs) {
    connectToAdapter();
  }

  if (gAdapterConnected) {
    handleAdapterInput();
    pollVehicle();
  }

  refreshDisplayIfDue();
}
