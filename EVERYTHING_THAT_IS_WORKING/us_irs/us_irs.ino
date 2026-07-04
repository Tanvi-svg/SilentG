#include <VarSpeedServo.h>

// ======================================================
// QUADRUPED ROBOT WITH IMPROVED OBSTACLE AVOIDANCE
// ======================================================

// ==========================
// Servo Object Declarations
// ==========================

// Base servos (control forward/backward movement)
VarSpeedServo baseServo1;
VarSpeedServo baseServo2;
VarSpeedServo baseServo3;
VarSpeedServo baseServo4;

// Leg servos (control lifting and lowering of legs)
VarSpeedServo legServo1;
VarSpeedServo legServo2;
VarSpeedServo legServo3;
VarSpeedServo legServo4;

// Head servo (for ultrasonic scanning)
VarSpeedServo head_servo;


// =======================================
// DISTANCE VARIABLES
// =======================================

int dLeft;
int dFront;
int dRight;


// =======================================
// ULTRASONIC SENSOR SETUP
// =======================================

int trigPin = 11;
int echoPin = 12;

// ======================================================
// CONSTANTS
// ======================================================

// Head scan angles
const int HEAD_LEFT_ANGLE = 60;
const int HEAD_CENTER_ANGLE = 90;
const int HEAD_RIGHT_ANGLE = 120;

// Distance threshold
const int OBSTACLE_DISTANCE_CM = 22;

// Servo positions
const int BASE_CENTER = 90;
const int BASE_FORWARD = 140;
const int BASE_BACKWARD = 40;

const int LEG_DOWN = 60;
const int LEG_UP = 90;

// Motion tuning
const int SERVO_SPEED = 100;
const int HEAD_SPEED = 35;

// Reduced delays for faster response
const int MOVE_DELAY = 180;
const int SCAN_DELAY = 220;

// ======================================================
// ULTRASONIC READ FUNCTION
// ======================================================

long ultrasonic_read()
{
  long duration;
  long cm;

  // Send trigger pulse
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);

  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);

  digitalWrite(trigPin, LOW);

  // Measure echo return time
  duration = pulseIn(echoPin, HIGH, 25000);

  // If no echo comes back, treat it as "far away" instead of zero.
  if (duration == 0)
  {
    cm = 400;
  }
  else
  {
    // Convert time → distance (cm)
    cm = duration / 29 / 2;
  }

  return cm;
}

// =======================================
// IR SENSOR SETUP
// =======================================

// Front side IR sensors
int frontLeftIR  = A2;
int frontRightIR = A4;

// Rear side IR sensors
int rearLeftIR   = A1;
int rearRightIR  = A3;

// IR sensor states
bool frontLeftDetected;
bool frontRightDetected;
bool rearLeftDetected;
bool rearRightDetected;

// ==========================
// Function: Standing Position
// ==========================
void setStandingPosition()
{
  // Set all base servos to neutral (center)
  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);

  // Set all leg servos to stable standing angle
  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
}

void forward()
{

  // ======================================================
  // PROGRAM: Forward Walking Gait (Diagonal Movement)
  // PURPOSE:
  // This program makes the robot walk forward using a
  // diagonal gait pattern.
  
  // The robot moves:
  // → Left-front (L1) + Right-back (L3)
  // → Then Right-front (L2) + Left-back (L4)
  
  // Base servos push the robot forward while leg servos
  // lift and place legs in coordination.
  // ======================================================

  // ======================================================
  // STEP 1: Lift first diagonal pair (L1 & L3)
  // ======================================================
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Move base servos forward (push motion)
  baseServo1.write(BASE_FORWARD, SERVO_SPEED);
  baseServo3.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Lower legs back to ground
  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // ======================================================
  // STEP 2: Lift second diagonal pair (L2 & L4)
  // ======================================================
  // Reset base to neutral before next movement
  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);

  // Lift second diagonal legs
  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Move base servos forward
  baseServo2.write(BASE_FORWARD, SERVO_SPEED);
  baseServo4.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Lower legs
  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // ======================================================
  // FINAL STEP: Reset base servos to neutral
  // ======================================================
  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);

}

void backward()
{

  // ======================================================
  // PROGRAM: Backward Walking Gait (Diagonal Movement)
  // PURPOSE:
  // This program makes the robot walk backward using a
  // diagonal gait pattern.
  
  // The robot moves:
  // → Left-front (L1) + Right-back (L3)
  // → Then Right-front (L2) + Left-back (L4)
  
  // Base servos move in opposite directions compared to
  // forward walking, resulting in backward motion.
  // ======================================================

  // ======================================================
  // STEP 1: Lift first diagonal pair (L1 & L3)
  // ======================================================
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Move base servos for backward motion
  // (Opposite direction compared to forward walking)
  baseServo1.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo3.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Lower legs back to ground
  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // ======================================================
  // STEP 2: Lift second diagonal pair (L2 & L4)
  // ======================================================
  // Reset base to center before next movement
  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);

  // Lift second diagonal legs
  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Move base servos for backward motion
  baseServo2.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo4.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Lower legs
  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // ======================================================
  // FINAL STEP: Reset base servos to neutral
  // ======================================================
  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);
}

void left()
{

  // ======================================================
  // PROGRAM: Continuous Left Turn Gait Test
  // PURPOSE:
  // This program makes the robot perform a continuous
  // turning motion (left rotation) using coordinated
  // leg lifting and base servo movement.

  // The motion is repeated inside the loop to observe
  // and calibrate turning behavior.
  // ======================================================

  // Step 1: Lift left-side legs (L1 & L3)
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 2: Rotate left-side base servos inward
  // This initiates turning motion
  baseServo1.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo3.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 3: Lower left-side legs back to ground
  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 4: Reset base and lift right-side legs
  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);
  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);
  
  // Step 5: Rotate right-side base servos inward
  baseServo2.write(BASE_BACKWARD, SERVO_SPEED);
  baseServo4.write(BASE_BACKWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 6: Lower right-side legs
  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 7: Reset base servos to neutral
  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);

  // Loop repeats → continuous turning motion

}

void right()
{
  
  // ======================================================
  // PROGRAM: Continuous Right Turn Gait Test
  // PURPOSE:
  // This program makes the robot perform a continuous
  // right-turning motion using coordinated servo actions.
  //
  // The movement is repeated in a loop to test and
  // calibrate right-side turning behavior.
  // ======================================================

  // Step 1: Lift left-side legs (L1 & L3)
  legServo1.write(LEG_UP, SERVO_SPEED);
  legServo3.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 2: Rotate left-side base servos outward strongly
  // This contributes to right-turn motion
  baseServo1.write(BASE_FORWARD, SERVO_SPEED);
  baseServo3.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 3: Lower left-side legs
  legServo1.write(LEG_DOWN, SERVO_SPEED);
  legServo3.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 4: Reset base and lift right-side legs
  baseServo1.write(BASE_CENTER, SERVO_SPEED);
  baseServo3.write(BASE_CENTER, SERVO_SPEED);
  legServo2.write(LEG_UP, SERVO_SPEED);
  legServo4.write(LEG_UP, SERVO_SPEED);
  delay(MOVE_DELAY);
  
  // Step 5: Rotate right-side base servos outward
  baseServo2.write(BASE_FORWARD, SERVO_SPEED);
  baseServo4.write(BASE_FORWARD, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 6: Lower right-side legs
  legServo2.write(LEG_DOWN, SERVO_SPEED);
  legServo4.write(LEG_DOWN, SERVO_SPEED);
  delay(MOVE_DELAY);

  // Step 7: Reset all base servos to neutral
  baseServo2.write(BASE_CENTER, SERVO_SPEED);
  baseServo4.write(BASE_CENTER, SERVO_SPEED);

  // Loop repeats → continuous right turning

}


// ======================================================
// SCAN FUNCTIONS
// ======================================================

int scanLeft()
{
  head_servo.write(HEAD_LEFT_ANGLE, HEAD_SPEED);
  delay(SCAN_DELAY);

  return ultrasonic_read();
}

int scanFront()
{
  head_servo.write(HEAD_CENTER_ANGLE, HEAD_SPEED);
  delay(SCAN_DELAY);

  return ultrasonic_read();
}

int scanRight()
{
  head_servo.write(HEAD_RIGHT_ANGLE, HEAD_SPEED);
  delay(SCAN_DELAY);

  return ultrasonic_read();
}

void setup()
{

  // Attach servos to their respective pins
  baseServo1.attach(3);
  legServo1.attach(2);

  baseServo2.attach(4);
  legServo2.attach(5);

  baseServo3.attach(7);
  legServo3.attach(6);

  baseServo4.attach(8);
  legServo4.attach(9);

  // Head servo (controls sensor direction)
  head_servo.attach(10);
  head_servo.write(HEAD_CENTER_ANGLE, HEAD_SPEED);

  // Initialize robot in stable standing position
  setStandingPosition();
  delay(1000); // Allow time for stabilization

  // Ultrasonic pins
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);

  // IR sensor pins
  pinMode(frontLeftIR, INPUT_PULLUP);
  pinMode(frontRightIR, INPUT_PULLUP);
  pinMode(rearLeftIR, INPUT_PULLUP);
  pinMode(rearRightIR, INPUT_PULLUP);

  // Serial Monitor
  Serial.begin(9600);

  Serial.println("Quadruped Ready");

}

void loop()
{

  // ==================================================
  // IR SENSOR OBSTACLE DETECTION
  // PURPOSE:
  // This section continuously monitors all four
  // IR obstacle sensors placed around the robot.
  //
  // Sensor Placement:
  // → Front Left
  // → Front Right
  // → Rear Left
  // → Rear Right
  //
  // These sensors provide fast short-range obstacle
  // detection for collision prevention.
  // ==================================================

  // Read IR sensor states
  // LOW  = obstacle detected
  // HIGH = path clear

  delay(5);

  frontLeftDetected  = (digitalRead(frontLeftIR)  == LOW);
  frontRightDetected = (digitalRead(frontRightIR) == LOW);

  rearLeftDetected   = (digitalRead(rearLeftIR)   == LOW);
  rearRightDetected  = (digitalRead(rearRightIR)  == LOW);

  // ==================================================
  // FRONT IR OBSTACLE AVOIDANCE
  // ==================================================

  // Obstacle on FRONT LEFT
  if (frontLeftDetected && !frontRightDetected)
  {
    Serial.println("Front Left Obstacle Detected");

    // Turn right to avoid obstacle
    right();
    return;
  }

  // Obstacle on FRONT RIGHT
  else if (!frontLeftDetected && frontRightDetected)
  {
    Serial.println("Front Right Obstacle Detected");

    // Turn left to avoid obstacle
    left();
    return;
  }

  // Obstacles on BOTH FRONT SIDES
  else if (frontLeftDetected && frontRightDetected)
  {
    Serial.println("Front Fully Blocked");

    // Move backward first
    backward();

    // Turn right after reversing
    right();
    right();

    return;
  }

  // ==================================================
  // REAR IR SAFETY CHECK
  // PURPOSE:
  // Prevent the robot from reversing into obstacles.
  // ==================================================

  // Rear fully blocked
  if (rearLeftDetected && rearRightDetected)
  {
    Serial.println("Rear Blocked");

    // Avoid backward movement
    left();
    return;
  }

  // ==================================================
  // FRONT SCAN
  // ==================================================

  head_servo.write(HEAD_CENTER_ANGLE, HEAD_SPEED);
  delay(SCAN_DELAY);

  dFront = ultrasonic_read();

  Serial.print("Front: ");
  Serial.print(dFront);
  Serial.println(" cm");

  // ==================================================
  // IF PATH IS CLEAR -> MOVE FORWARD
  // ==================================================

  if (dFront > OBSTACLE_DISTANCE_CM)
  {
    forward();
    return;
  }

  // ==================================================
  // OBSTACLE DETECTED
  // SCAN LEFT & RIGHT
  // ==================================================

  Serial.println("Obstacle detected!");

  // Move the sensor toward the left
  head_servo.write(HEAD_LEFT_ANGLE, HEAD_SPEED);
  delay(SCAN_DELAY);

  dLeft = ultrasonic_read();

  Serial.print("Left scan: ");
  Serial.print(dLeft);
  Serial.println(" cm");

  // Move the sensor toward the right
  head_servo.write(HEAD_RIGHT_ANGLE, HEAD_SPEED);
  delay(SCAN_DELAY);

  dRight = ultrasonic_read();

  Serial.print("Right scan: ");
  Serial.print(dRight);
  Serial.println(" cm");

  // Return head to center
  head_servo.write(HEAD_CENTER_ANGLE, HEAD_SPEED);

  // ==================================================
  // DECISION MAKING
  // ==================================================

  // BOTH SIDES BLOCKED
  if (dLeft <= OBSTACLE_DISTANCE_CM &&
      dRight <= OBSTACLE_DISTANCE_CM)
  {
    Serial.println("Both blocked -> Backward");

    // Check rear IR sensors before reversing
    if (!rearLeftDetected && !rearRightDetected)
    {
      backward();
      backward();
    }

    // Turn toward larger space
    if (dLeft > dRight)
    {
      left();
      left();
    }
    else
    {
      right();
      right();
    }
  }

  // LEFT SIDE CLEARER
  else if (dLeft > dRight)
  {
    Serial.println("Turning LEFT");

    left();
    left();
  }

  // RIGHT SIDE CLEARER
  else
  {
    Serial.println("Turning RIGHT");

    right();
    right();
  }
}
