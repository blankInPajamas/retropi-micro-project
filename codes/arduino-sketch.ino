#include <Wire.h>
#include <MPU6050.h>

const int btnPins[8] = {2, 10, 4, 5, 6, 7, 8, 9};
byte btnState = 0;
const int ldrPin = A0;
int ldrValue = 0;
const int motorPin = 11;
MPU6050 mpu;

#define HARD_TURN_THRESHOLD 8000
#define DEAD_ZONE           4000

// 0 = neutral, 1 = hard right, -1 = hard left
int turnState = 0;
int prevTurnState = 0;

unsigned long motorStartTime = 0;
bool motorRunning = false;
const int motorDuration = 200;

unsigned long lastLoop = 0;
const int loopInterval = 20;

void setup() {
  Serial.begin(9600);
  for (int i = 0; i < 8; i++) {
    pinMode(btnPins[i], INPUT_PULLUP);
  }
  pinMode(motorPin, OUTPUT);
  digitalWrite(motorPin, LOW);
  Wire.begin();
  mpu.initialize();
}

void loop() {
  unsigned long now = millis();
  if (now - lastLoop < loopInterval) return;
  lastLoop = now;

  btnState = 0;
  for (int i = 0; i < 8; i++) {
    if (digitalRead(btnPins[i]) == LOW) {
      btnState |= (1 << i);
    }
  }

  ldrValue = analogRead(ldrPin);

  int16_t ax, ay, az, gx, gy, gz;
  mpu.getMotion6(&ax, &ay, &az, &gx, &gy, &gz);

  // ── Non-blocking motor stop ────────────────────────────────
  if (motorRunning && (millis() - motorStartTime >= motorDuration)) {
    digitalWrite(motorPin, LOW);
    motorRunning = false;
  }

  // ── Turn state: -1 left, 0 neutral, 1 right ───────────────
  if (ax > HARD_TURN_THRESHOLD) {
    turnState = 1;
  } else if (ax < -HARD_TURN_THRESHOLD) {
    turnState = -1;
  } else if (abs(ax) < DEAD_ZONE) {
    turnState = 0;
  }

  // ── Vibrate on state change only ──────────────────────────
  if (turnState != 0 && turnState != prevTurnState && !motorRunning) {
    digitalWrite(motorPin, HIGH);
    motorStartTime = millis();
    motorRunning = true;
  }

  prevTurnState = turnState;

  Serial.print(btnState);
  Serial.print(",");
  Serial.print(ax);
  Serial.print(",");
  Serial.println(ldrValue);
}