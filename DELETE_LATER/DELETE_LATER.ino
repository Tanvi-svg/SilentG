#include <VarSpeedServo.h>

// ==========================
// SERVO OBJECTS
// ==========================
VarSpeedServo baseServo1, baseServo2, baseServo3, baseServo4;
VarSpeedServo legServo1, legServo2, legServo3, legServo4;
VarSpeedServo headServo;

// ==========================
// SERVO PINS
// ==========================
#define LEG1_PIN 2
#define BASE1_PIN 3
#define BASE2_PIN 4
#define LEG2_PIN 5
#define LEG3_PIN 6
#define BASE3_PIN 7
#define BASE4_PIN 8
#define LEG4_PIN 9
#define HEAD_SERVO_PIN 10

// ==========================
// SENSOR PINS
// ==========================
#define MQ135_PIN A0

#define LEFT_IR_PIN A1
#define FRONT_LEFT_IR_PIN A2
#define RIGHT_IR_PIN A3
#define FRONT_RIGHT_IR_PIN A4

#define TRIG_PIN 11
#define ECHO_PIN 12

// ==========================
// SERVO POSITIONS
// ==========================
const int HEAD_LEFT_ANGLE = 60;
const int HEAD_CENTER_ANGLE = 90;
const int HEAD_RIGHT_ANGLE = 120;

const int BASE_CENTER = 90;
const int BASE_FORWARD = 140;
const int BASE_BACKWARD = 40;

const int LEG_DOWN = 60;
const int LEG_UP = 90;

const int SERVO_SPEED = 100;
const int HEAD_SPEED = 35;
const int MOVE_DELAY = 180;
const int SCAN_DELAY = 220;

// ==========================
// SERIAL / STATE
// ==========================
String currentCommand = "STOP";

unsigned long lastSensorSend = 0;
const unsigned long SENSOR_SEND_INTERVAL = 500;

// ==========================
// SETUP
// ==========================
void setup()
{
  Serial.begin(9600);
  Serial.setTimeout(50);

  baseServo1.attach(BASE1_PIN);
  legServo1.attach(LEG1_PIN);

  baseServo2.attach(BASE2_PIN);
  legServo2.attach(LEG2_PIN);

  baseServo3.attach(BASE3_PIN);
  legServo3.attach(LEG3_PIN);

  baseServo4.attach(BASE4_PIN);
  legServo4.attach(LEG4_PIN);

  headServo.attach(HEAD_SERVO_PIN);
  headServo.write(HEAD_CENTER_ANGLE, HEAD_SPEED);

  pinMode(MQ135_PIN, INPUT);

  pinMode(FRONT_LEFT_IR_PIN, INPUT_PULLUP);
  pinMode(FRONT_RIGHT_IR_PIN, INPUT_PULLUP);
  pinMode(LEFT_IR_PIN, INPUT_PULLUP);
  pinMode(RIGHT_IR_PIN, INPUT_PULLUP);

  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  stopRobot();
  delay(1000);

  Serial.println("ARDUINO_READY");
}

// ==========================
// MAIN LOOP
// ==========================
void loop()
{
  readPiCommand();

  if (millis() - lastSensorSend >= SENSOR_SEND_INTERVAL)
  {
    sendSensorData();
    lastSensorSend = millis();
  }

  if (currentCommand == "FORWARD")
  {
    walkForward();
  }
  else if (currentCommand == "BACKWARD")
  {
    walkBackward();
  }
  else if (currentCommand == "LEFT")
  {
    turnLeft();
    currentCommand = "STOP";
  }
  else if (currentCommand == "RIGHT")
  {
    turnRight();
    currentCommand = "STOP";
  }
  else
  {
    stopRobot();
  }
}

// ==========================
// SERIAL COMMANDS FROM PI
// ==========================
void readPiCommand()
{
  if (Serial.available())
  {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "FORWARD" ||
        command == "BACKWARD" ||
        command == "LEFT" ||
        command == "RIGHT" ||
        command == "STOP")
    {
      currentCommand = command;

      Serial.print("CMD_RECEIVED:");
      Serial.println(command);
    }
  }
}

// ==========================
// SEND SENSOR DATA TO PI
// ==========================
void sendSensorData()
{
  int mqRaw = analogRead(MQ135_PIN);

  // Demo approximation only. MQ135 needs calibration for real ppm.
  int co2ppm = map(mqRaw, 0, 1023, 400, 5000);

  int frontLeftIR = digitalRead(FRONT_LEFT_IR_PIN);
  int frontRightIR = digitalRead(FRONT_RIGHT_IR_PIN);
  int leftIR = digitalRead(LEFT_IR_PIN);
  int rightIR = digitalRead(RIGHT_IR_PIN);

  long frontDistance = scanFront();

  Serial.print("CO2:");
  Serial.print(co2ppm);

  Serial.print(";MQRAW:");
  Serial.print(mqRaw);

  Serial.print(";IR1:");
  Serial.print(frontLeftIR);

  Serial.print(";IR2:");
  Serial.print(frontRightIR);

  Serial.print(";IR3:");
  Serial.print(leftIR);

  Serial.print(";IR4:");
  Serial.print(rightIR);

  Serial.print(";DIST:");
  Serial.println(frontDistance);
}

// ==========================
// ULTRASONIC
// ==========================
long ultrasonicRead()
{
  long duration;
  long cm;

  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);

  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);

  digitalWrite(TRIG_PIN, LOW);

  duration = pulseIn(ECHO_PIN, HIGH, 25000);

  if (duration == 0)
  {
    cm = 400;
  }
  else
  {
    cm = duration / 29 / 2;
  }

  return cm;
}

long scanFront()
{
  headServo.write(HEAD_CENTER_ANGLE, HEAD_SPEED);
  delay(SCAN_DELAY);
  return ultrasonicRead();
}

// ==========================
// STANDING / STOP
// ==========================
void stopRobot()
{
  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);

  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
}

// ==========================
// YOUR FORWARD GAIT
// ==========================
void walkForward()
{
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_FORWARD, SERVO_SPEED);
  baseServo3.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);

  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_FORWARD, SERVO_SPEED);
  baseServo4.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);
}

// ==========================
// YOUR BACKWARD GAIT
// ==========================
void walkBackward()
{
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo3.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);

  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo4.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);
}

// ==========================
// YOUR LEFT TURN GAIT
// ==========================
void turnLeft()
{
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo3.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);

  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo4.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);

  stopRobot();
}

// ==========================
// YOUR RIGHT TURN GAIT
// ==========================
void turnRight()
{
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_FORWARD, SERVO_SPEED);
  baseServo3.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);

  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_FORWARD, SERVO_SPEED);
  baseServo4.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);

  stopRobot();
}
