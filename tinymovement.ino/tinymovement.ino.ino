#include <VarSpeedServo.h>

// ==========================
// Servo Declarations
// ==========================
VarSpeedServo baseServo1, baseServo2, baseServo3, baseServo4;
VarSpeedServo legServo1, legServo2, legServo3, legServo4;

// MQ135
int sensorValue;

// ==========================
// Setup
// ==========================
void setup()
{
  Serial.begin(9600);

  baseServo1.attach(3);  legServo1.attach(2);
  baseServo2.attach(4);  legServo2.attach(5);
  baseServo3.attach(7);  legServo3.attach(6);
  baseServo4.attach(8);  legServo4.attach(9);

  setStandingPosition();
  delay(1000);
}

// ==========================
// Main Loop
// ==========================
void loop()
{
  // 🔹 Send MQ135 data to Pi
  sensorValue = analogRead(A0);
  Serial.print("MQ135:");
  Serial.println(sensorValue);

  // 🔥 Listen for command from Pi
  if (Serial.available())
  {
    char cmd = Serial.read();

    if (cmd == 'F')   // Move forward
    {
      walkForward();
    }
    else if (cmd == 'S')  // Stop
    {
      setStandingPosition();
    }
  }

  delay(100);
}

// ==========================
// Standing Position
// ==========================
void setStandingPosition()
{
  baseServo1.write(90, 100);
  baseServo2.write(90, 100);
  baseServo3.write(90, 100);
  baseServo4.write(90, 100);

  legServo1.write(60, 100);
  legServo2.write(60, 100);
  legServo3.write(60, 100);
  legServo4.write(60, 100);
}

// ==========================
// Walk Forward (UNCHANGED)
// ==========================
void walkForward()
{
  legServo1.write(90, 100);
  legServo3.write(90, 100);
  delay(500);

  baseServo1.write(140, 100);
  baseServo3.write(40, 100);
  delay(500);

  legServo1.write(60, 100);
  legServo3.write(60, 100);
  delay(500);

  baseServo1.write(90, 100);
  baseServo3.write(90, 100);
  legServo2.write(90, 100);
  legServo4.write(90, 100);
  delay(500);

  baseServo2.write(140, 100);
  baseServo4.write(40, 100);
  delay(500);

  legServo2.write(60, 100);
  legServo4.write(60, 100);
  delay(500);

  baseServo2.write(90, 100);
  baseServo4.write(90, 100);
}
