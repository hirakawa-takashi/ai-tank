// AI-タンク 車体制御スケッチ（UNO R4 WiFi）
//
// ラズパイ → UNO: USB シリアル 115200 で「M <左> <右>\n」（-100〜100）が届く。
// UNO → ラズパイ: 1 秒ごとにハートビート「UNO OK up=<秒>」を流す（ダッシュボードが見ている）。
//
// フェイルセーフ: 最後の M コマンドから 0.5 秒たつと左右とも 0 にしてモーターを止める。
// モーター基板: Hiwonder 4ch エンコードモータードライバ（I2C 番地 0x34・SA8870C）。
//
// !! 注意: motorWrite() の I2C コマンド形式は仮の置き換え版。
//    モーター基板の公式マニュアル（レジスタマップ）を確認してから実走こと。
//    確認できるまで MOTOR_OUT_ENABLED を false にして置けば、
//    シリアル通信とフェイルセーフのテストだけで済む。

#include <Wire.h>

#define MOTOR_I2C_ADDR   0x34
#define MOTOR_OUT_ENABLED false   // マニュアル確認後に true へ変更

unsigned long t0 = 0;
unsigned long tCmd = 0;
unsigned long tBeat = 0;
int cmdL = 0;
int cmdR = 0;
String buf;

void motorWrite(int l, int r) {
  if (!MOTOR_OUT_ENABLED) return;
  // TODO: 基板マニュアルのレジスタマップで要確認。
  //       ここは「先頭バイト＝速度値を 2 チャネルへ書く」仮の実装。
  Wire.beginTransmission(MOTOR_I2C_ADDR);
  Wire.write((int8_t)constrain(l, -100, 100));    // 左チャネル
  Wire.endTransmission();
  Wire.beginTransmission(MOTOR_I2C_ADDR);
  Wire.write((int8_t)constrain(r, -100, 100));    // 右チャネル
  Wire.endTransmission();
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  t0 = millis();
}

void loop() {
  // USB シリアルから 1 行読む
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      if (buf.startsWith("M ")) {
        int sp = buf.indexOf(' ', 2);
        if (sp > 0) {
          cmdL = constrain(buf.substring(2, sp).toInt(), -100, 100);
          cmdR = constrain(buf.substring(sp + 1).toInt(), -100, 100);
          tCmd = millis();
        }
      }
      buf = "";
    } else if (buf.length() < 32) {
      buf += c;
    }
  }

  // フェイルセーフ: 0.5 秒コマンドが来なければ停止
  if (millis() - tCmd > 500) {
    cmdL = 0;
    cmdR = 0;
  }

  static int lastL = 999;
  static int lastR = 999;
  if (cmdL != lastL || cmdR != lastR) {
    motorWrite(cmdL, cmdR);
    lastL = cmdL;
    lastR = cmdR;
  }

  // ハートビート（ダッシュボードの UNO カードが見ている形式を維持）
  if (millis() - tBeat >= 1000) {
    tBeat = millis();
    Serial.print("UNO OK up=");
    Serial.println((millis() - t0) / 1000UL);
  }

  delay(20);
}