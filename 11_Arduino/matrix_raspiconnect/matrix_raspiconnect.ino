// AI-タンク: UNO R4 WiFi 内蔵 LED マトリクスに「ラズパイ接続中」を表示する。
// Arduino はラズパイの USB 給電で動くため、点いていれば「接続中」。
// 日本語は美咲フォント（garretlab_LEDMatrix ライブラリ）で左スクロール表示。
#include <garretlab_LEDMatrix.h>

garretlab_LEDMatrix matrix;

void setup() {
  Serial.begin(115200);
  matrix.begin();
  matrix.stroke(0xFFFFFFFF);
  matrix.textScrollSpeed(150);
}

void loop() {
  const char text[] = "ラズパイ接続中";
  matrix.beginDraw();
  matrix.clear();
  matrix.textFont(Font_Misaki);
  matrix.beginText(0, 0, 0xFFFFFF);
  matrix.println(text);
  matrix.endText(SCROLL_LEFT);
  matrix.endDraw();
}