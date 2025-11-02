#include <SoftwareSerial.h>
SoftwareSerial BTSerial(10, 11); // RX, TX
void setup() {
  Serial.begin(38400);
  BTSerial.begin(38400);
}
void loop() {
  if(Serial.available()){
    BTSerial.write(Serial.read());
  }
  if(BTSerial.available()){
    Serial.println(BTSerial.readString());
  }
}