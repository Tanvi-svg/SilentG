int sensorValue;

void setup() {
  Serial.begin(9600);
}

void loop() {
  sensorValue = analogRead(A0);

  // Clean format for Raspberry Pi
  Serial.print("MQ135:");
  Serial.println(sensorValue);

  delay(500);
}
