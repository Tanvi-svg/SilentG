#include <DHT.h>

#define DHTPIN 7
#define DHTTYPE DHT11

DHT dht(DHTPIN, DHTTYPE);

void setup()
{
  Serial.begin(9600);
  dht.begin();
  Serial.println("DHT11 on arm Arduino starting");
}

void loop()
{
  delay(2000);

  float temp = dht.readTemperature();
  float hum = dht.readHumidity();

  if (isnan(temp) || isnan(hum))
  {
    Serial.println("DHT read failed");
    return;
  }

  Serial.print("TEMP:");
  Serial.print(temp);
  Serial.print(";HUM:");
  Serial.println(hum);
}
