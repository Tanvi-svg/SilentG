//CHANGE THIS MOVEMENT CODE- EVERYTHING ELSE IS WORKING

#include <VarSpeedServo.h>
#include <DHT.h>

// ==========================
// DHT
// ==========================
#define DHTPIN 10
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

// ==========================
// SERVOS
// ==========================
VarSpeedServo baseServo1, baseServo2, baseServo3, baseServo4;
VarSpeedServo legServo1, legServo2, legServo3, legServo4;

// Ultrasonic servo
VarSpeedServo headServo;

// ==========================
// PINS
// ==========================
#define MQ135 A0

#define IR1 A1   // front left
#define IR2 A2   // front right
#define IR3 A3   // left
#define IR4 A4   // right

#define TRIG 11
#define ECHO 12

// ==========================
void setup()
{
  Serial.begin(9600);
  dht.begin();

  baseServo1.attach(3);  legServo1.attach(2);
  baseServo2.attach(4);  legServo2.attach(5);
  baseServo3.attach(7);  legServo3.attach(6);
  baseServo4.attach(8);  legServo4.attach(9);

  headServo.attach(13);  // ultrasonic mount

  pinMode(IR1, INPUT);
  pinMode(IR2, INPUT);
  pinMode(IR3, INPUT);
  pinMode(IR4, INPUT);

  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);

  setStandingPosition();
  headServo.write(90);
  delay(1000);
}

// ==========================
void loop()
{
  int mq = analogRead(MQ135);
  float temp = dht.readTemperature();
  float hum = dht.readHumidity();

  int ir1 = digitalRead(IR1);
  int ir2 = digitalRead(IR2);
  int ir3 = digitalRead(IR3);
  int ir4 = digitalRead(IR4);

  float dist = getDistance();

  // 🔥 Debug
  Serial.print("MQ135:");
  Serial.print(mq);
  Serial.print(";DIST:");
  Serial.println(dist);

  // ==========================
  // DECISION LOGIC
  // ==========================

  // 🚨 Air bad → STOP
  if (mq > 350)
  {
    setStandingPosition();
    return;
  }

  // 🚧 Front obstacle
  if (dist < 20 || ir1 == 0 || ir2 == 0)
  {
    setStandingPosition();
    delay(200);

    // Scan left & right
    headServo.write(150);
    delay(300);
    float rightDist = getDistance();

    headServo.write(30);
    delay(300);
    float leftDist = getDistance();

    headServo.write(90);

    if (leftDist > rightDist)
      turnLeft();
    else
      turnRight();

    return;
  }

  // ⬅️ Left obstacle
  if (ir3 == 0)
  {
    turnRight();
    return;
  }

  // ➡️ Right obstacle
  if (ir4 == 0)
  {
    turnLeft();
    return;
  }

  // ✅ Clear → WALK
  walkForward();
}

// ==========================
// DISTANCE FUNCTION
// ==========================
float getDistance()
{
  digitalWrite(TRIG, LOW);
  delayMicroseconds(2);

  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);

  long duration = pulseIn(ECHO, HIGH);
  return duration * 0.034 / 2;
}

// ==========================
// STAND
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
// WALK FORWARD (your gait)
// ==========================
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

// ==========================
// TURN LEFT
// ==========================
void turnLeft()
{
  baseServo1.write(60, 100);
  baseServo3.write(60, 100);
  delay(400);
  setStandingPosition();
}

// ==========================
// TURN RIGHT
// ==========================
void turnRight()
{
  baseServo2.write(120, 100);
  baseServo4.write(120, 100);
  delay(400);
  setStandingPosition();
}
