#include <SPI.h>
#include <LoRa.h>

#define SS    5
#define RST   14
#define DIO0  2

int count = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);

  SPI.begin(18, 19, 23, SS);
  LoRa.setPins(SS, RST, DIO0);

  if (!LoRa.begin(433E6)) {
    Serial.println("LoRa failed");
    while (1);
  }

  LoRa.setSyncWord(0x12);

  Serial.println("ESP32 LoRa sender ready");
}

void loop() {
  LoRa.beginPacket();
  LoRa.print("hello ");
  LoRa.print(count);
  LoRa.endPacket();

  Serial.print("sent ");
  Serial.println(count);

  count++;
  delay(1000);
}
