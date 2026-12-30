// AI-タンク: UNO R4 WiFi 内蔵 LED マトリクスに「ラズパイ接続中」を左スクロール表示する。
// 公式 Arduino_LED_Matrix と 美咲フォント（misakiUTF16）のみで描画する。
// Arduino はバッテリーの VIN 給電で動く（USB-C は通信専用）。ラズパイ側がハートビート
// を受け取っていれば「接続中」。内蔵マトリクスは単色赤の 12x8 なので表示は赤のみ。
#include <ArduinoGraphics.h>  // 先に読むと Arduino_LED_Matrix が描画拡張を有効にする
#include <Arduino_LED_Matrix.h>
#include <misakiUTF16.h>

// bitmap() は ArduinoGraphics では protected なので public に公開する
class Matrix : public ArduinoLEDMatrix {
 public:
  using ArduinoLEDMatrix::bitmap;
};

Matrix matrix;

const char TEXT[] = "ラズパイ接続中";
const int CHAR_W = 8;   // 美咲フォントは 8x8 ドット
int textWidth = 0;

// テキストを x 位置に描画して 1 フレーム表示する
void drawAt(int x) {
  matrix.clear();
  uint8_t buf[8];
  const char *ptr = TEXT;
  int i = 0;
  while (*ptr) {
    ptr = getFontData(buf, ptr, true);
    matrix.bitmap(buf, x + i * CHAR_W, 0, CHAR_W, 8);
    i++;
  }
  matrix.endDraw();
}

void setup() {
  Serial.begin(115200);
  matrix.begin();
  matrix.stroke(0xFFFFFFFF);  // bitmap() は pen が立っていないと描かない
  // 文字幅を測る
  uint8_t buf[8];
  const char *ptr = TEXT;
  while (*ptr) {
    ptr = getFontData(buf, ptr, true);
    textWidth += CHAR_W;
  }
}

void loop() {
  // 右端から左へ流す（150 ms おきに 1 ドット左）
  // スクロール中も 1 秒ごとに USB シリアルへハートビートを流す（ダッシュボードの状態表示用）
  unsigned long lastHb = 0;
  for (int x = 12; x > -textWidth; x--) {
    drawAt(x);
    delay(150);
    if (millis() - lastHb >= 1000) {
      lastHb = millis();
      Serial.print("UNO OK up=");
      Serial.println(millis() / 1000);
    }
  }
}