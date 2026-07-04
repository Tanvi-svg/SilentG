#include <VarSpeedServo.h>

// ==========================
// SERVOS
// ==========================
VarSpeedServo baseServo1, baseServo2, baseServo3, baseServo4;
VarSpeedServo legServo1, legServo2, legServo3, legServo4;
VarSpeedServo headServo;

// ==========================
// PINS
// ==========================
#define MQ135 A0

#define IR1 A1
#define IR2 A2
#define IR3 A3
#define IR4 A4

#define TRIG 11
#define ECHO 12

// ==========================
// SETTINGS
// ==========================
#define BAD_AIR_LIMIT 350
#define FRONT_DISTANCE_LIMIT 20

bool manualStop = false;

void setup()
{
  Serial.begin(9600);

  baseServo1.attach(3);  legServo1.attach(2);
  baseServo2.attach(4);  legServo2.attach(5);
  baseServo3.attach(7);  legServo3.attach(6);
  baseServo4.attach(8);  legServo4.attach(9);

  headServo.attach(13);

  pinMode(IR1, INPUT_PULLUP);
  pinMode(IR2, INPUT_PULLUP);
  pinMode(IR3, INPUT_PULLUP);
  pinMode(IR4, INPUT_PULLUP);

  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);

  setStandingPosition();
  headServo.write(90);
  delay(1000);
}

void loop()
{
  readSerialCommand();

  int mq = analogRead(MQ135);
  int ir1 = digitalRead(IR1);
  int ir2 = digitalRead(IR2);
  int ir3 = digitalRead(IR3);
  int ir4 = digitalRead(IR4);
  float dist = getDistance();

  // DHT removed for now, placeholders kept for Pi/LoRa format
  float temp = 0;
  float hum = 0;

  sendSensorData(mq, temp, hum, ir1, ir2, ir3, ir4, dist);

  if (manualStop)
  {
    setStandingPosition();
    delay(200);
    return;
  }

  if (mq > BAD_AIR_LIMIT)
  {
    setStandingPosition();
    delay(200);
    return;
  }

  if (dist < FRONT_DISTANCE_LIMIT || ir1 == 0 || ir2 == 0)
  {
    setStandingPosition();
    delay(200);

    headServo.write(150);
    delay(300);
    float rightDist = getDistance();

    headServo.write(30);
    delay(300);
    float leftDist = getDistance();

    headServo.write(90);
    delay(100);

    if (leftDist > rightDist)
      turnLeft();
    else
      turnRight();

    return;
  }

  if (ir3 == 0)
  {
    turnRight();
    return;
  }

  if (ir4 == 0)
  {
    turnLeft();
    return;
  }

  walkForward();
}

void readSerialCommand()
{
  if (Serial.available())
  {
    char command = Serial.read();

    if (command == 'S')
    {
      manualStop = true;
      setStandingPosition();
    }
    else if (command == 'A')
    {
      manualStop = false;
    }
    else if (command == 'L')
    {
      turnLeft();
    }
    else if (command == 'R')
    {
      turnRight();
    }
  }
}

void sendSensorData(int mq, float temp, float hum, int ir1, int ir2, int ir3, int ir4, float dist)
{
  Serial.print("MQ135:");
  Serial.print(mq);

  Serial.print(";TEMP:");
  Serial.print(temp);

  Serial.print(";HUM:");
  Serial.print(hum);

  Serial.print(";IR1:");
  Serial.print(ir1);

  Serial.print(";IR2:");
  Serial.print(ir2);

  Serial.print(";IR3:");
  Serial.print(ir3);

  Serial.print(";IR4:");
  Serial.print(ir4);

  Serial.print(";DIST:");
  Serial.println(dist);
}

float getDistance()
{
  digitalWrite(TRIG, LOW);
  delayMicroseconds(2);

  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);

  long duration = pulseIn(ECHO, HIGH, 30000);

  if (duration == 0)
  {
    return 999;
  }

  return duration * 0.034 / 2;
}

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

void walkForward()
{
  legServo1.write(90, 100);
  legServo3.write(90, 100);
  delay(300);

  baseServo1.write(140, 100);
  baseServo3.write(40, 100);
  delay(300);

  legServo1.write(60, 100);
  legServo3.write(60, 100);
  delay(300);

  baseServo1.write(90, 100);
  baseServo3.write(90, 100);

  legServo2.write(90, 100);
  legServo4.write(90, 100);
  delay(300);

  baseServo2.write(140, 100);
  baseServo4.write(40, 100);
  delay(300);

  legServo2.write(60, 100);
  legServo4.write(60, 100);
  delay(300);

  baseServo2.write(90, 100);
  baseServo4.write(90, 100);
}

void turnLeft()
{
  baseServo1.write(60, 100);
  baseServo3.write(60, 100);
  delay(400);
  setStandingPosition();
}

void turnRight()
{
  baseServo2.write(120, 100);
  baseServo4.write(120, 100);
  delay(400);
  setStandingPosition();
}
