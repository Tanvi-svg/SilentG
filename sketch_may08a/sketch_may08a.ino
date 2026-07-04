#include <DHT.h>

#define DHTPIN 10
#define DHTTYPE DHT11

DHT dht(DHTPIN, DHTTYPE);

void setup()
{
  Serial.begin(9600);
  dht.begin();
  Serial.println("DHT11 test starting...");
}

void loop()
{
  delay(2000);

  float hum = dht.readHumidity();
  float temp = dht.readTemperature();

  if (isnan(hum) || isnan(temp))
  {
    Serial.println("DHT read failed");
    return;
  }

  Serial.print("Humidity: ");
  Serial.print(hum);
  Serial.print(" %  Temperature: ");
  Serial.print(temp);
  Serial.println(" C");
}
