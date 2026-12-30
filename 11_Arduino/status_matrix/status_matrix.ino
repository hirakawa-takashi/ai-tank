// AI-タンク 状態モニター・マトリクス スケッチ（UNO R4 WiFi）
//
// 内蔵 12x8 単色赤マトリクスを車体状態モニターとして使う（設計案: 02_提案書/マトリクスLED状態モニター設計案.md）。
//
// ラズパイ → UNO（USB シリアル 115200）:
//   「M <左> <右>」          … 目標速度（-100〜100）。0.5 秒途絶でフェイルセーフ停止
//   「S mode=<…> estop=<0|1>」 … 1 秒ごとの状態行（ダッシュボードが送る）。モードと非常停止
// UNO → ラズパイ:
//   1 秒ごとにハートビート「UNO OK up=<秒>」（tank_drive からの継承、ダッシュボードが見ている）
//
// 表示の優先順位（上がっているあいだは下を隠す）。本体は上 5 行、下 3 行は
// 「モード（左）＋ハートビート（右）」の帯として常時表示する。
//   0 非常停止（S estop=1）        … 大きな ×（常点）
//   1 バッテリ致命（10.2V 未満）   … 空のバッテリ（1Hz 点滅）※BATTERY_ENABLED 参照
//   1 ラズパイ切断（S 行 3 秒途絶）… 切れたリンク（2Hz 点滅）
//   2 バッテリ低（10.8V 未満）     … 1 段のバッテリ（2Hz 点滅）※同上
//   2 傾き超過（15° 超）           … 傾いた四角（2Hz 点滅）※IMU が無いときは黙って無効
//   3 移動中                       … 履帯 2 本が進行方向へ流れるアニメ
//   4 待機                         … 中央の ○（ゆっくり点滅）
// 帯のモード: 自動=旗 / 手動操縦=十字キー / 待機=点。起動時は全ドット自己テスト。
//
// !! 注意:
//   - A0 の分圧比は未校正（Phase C）。誤検知防止のため BATTERY_ENABLED は false のままだ。
//     校正後に true へ変更する。IMU（BNO055）は無い環境では begin() 失敗で自動的に無効になる。
//   - モーター出力はtank_drive 同様 false（基板マニュアル確認まで）。
//   - loadPixels() のピクセル順（行優先・最上位ビット先）は公式実装に従う。表示が上下・左右
//     逆なら px[] の添字（showFrame() と setPx()）を反転すること。

#include <ArduinoGraphics.h>  // 先に読むと Arduino_LED_Matrix が描画拡張を有効にする
#include <Arduino_LED_Matrix.h>
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BNO055.h>

#define MOTOR_I2C_ADDR 0x34
#define MOTOR_OUT_ENABLED false  // マニュアル確認後に true へ変更
#define BATTERY_ENABLED false    // A0 分圧の校正（Phase C）後に true へ変更

enum { MODE_IDLE = 0, MODE_AUTO, MODE_TELEOP };

// --- マトリクス用ピクセルバッファ（12 列 x 8 行、行優先） ---
uint8_t px[12 * 8];
ArduinoLEDMatrix matrix;

// --- 状態 ---
unsigned long t0 = 0;
unsigned long tCmd = 0;        // 最後の M コマンド受信
unsigned long tBeat = 0;       // 次ハートビートの時刻
unsigned long tBeatSeen = 0;   // ハートビート表示の点滅用
unsigned long tS = 0;          // 最後の S 行受信（0 = 未受信）
int cmdL = 0, cmdR = 0;
int mode = MODE_IDLE;
bool estop = false;
bool imuOk = false;
float tiltRoll = 0, tiltPitch = 0;
String buf;
Adafruit_BNO055 bno(0x28);   // 変数名 imu はライブラリの imu 名前空間と衝突するため bno
sensors_event_t ev;

void motorWrite(int l, int r) {
  if (!MOTOR_OUT_ENABLED) return;
  // TODO: 基板マニュアルのレジスタマップで要確認（tank_drive と同じ仮実装）。
  Wire.beginTransmission(MOTOR_I2C_ADDR);
  Wire.write((int8_t)constrain(l, -100, 100));    // 左チャネル
  Wire.endTransmission();
  Wire.beginTransmission(MOTOR_I2C_ADDR);
  Wire.write((int8_t)constrain(r, -100, 100));    // 右チャネル
  Wire.endTransmission();
}

void clearPx() { memset(px, 0, sizeof(px)); }

void setPx(int x, int y) {
  if (x >= 0 && x < 12 && y >= 0 && y < 8) px[y * 12 + x] = 1;
}

// px[] を 3x32bit に詰めて表示する（1 ピクセル 1 ビット、最上位ビット先）
void showFrame() {
  uint32_t frame[3] = {0, 0, 0};
  for (int i = 0; i < 12 * 8; i++) {
    if (px[i]) frame[i / 32] |= (1UL << (31 - (i % 32)));
  }
  matrix.loadFrame(frame);
}

// --- シリアル行の解析 ---
void handleM(const String& s) {
  int sp = s.indexOf(' ', 2);
  if (sp > 0) {
    cmdL = constrain(s.substring(2, sp).toInt(), -100, 100);
    cmdR = constrain(s.substring(sp + 1).toInt(), -100, 100);
    tCmd = millis();
  }
}

void handleS(const String& s) {
  int m = s.indexOf("mode=");
  int e = s.indexOf("estop=");
  if (m < 0 || e < 0) return;
  String mv = s.substring(m + 5);
  int sp = mv.indexOf(' ');
  if (sp >= 0) mv = mv.substring(0, sp);
  String ev2 = s.substring(e + 6);
  sp = ev2.indexOf(' ');
  if (sp >= 0) ev2 = ev2.substring(0, sp);
  if (mv == "auto") mode = MODE_AUTO;
  else if (mv == "teleop") mode = MODE_TELEOP;
  else mode = MODE_IDLE;
  estop = (ev2.toInt() != 0);
  tS = millis();
}

void readSerial() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      if (buf.startsWith("M ")) handleM(buf);
      else if (buf.startsWith("S ")) handleS(buf);
      buf = "";
    } else if (buf.length() < 48) {
      buf += c;
    }
  }
}

// --- バッテリ（A0 分圧・Phase C で校正） ---
bool batteryCrit = false, batteryLow = false;
float vbat = 0;

void readBattery() {
  if (!BATTERY_ENABLED) return;
  // VBAT_SCALE = 実測電圧 / ADC 読みの比。校正後に書き換えること。
  const float VBAT_SCALE = 1.0f;
  vbat = analogRead(A0) * (5.0f / 1023.0f) * (31.0f) * VBAT_SCALE;
  if (vbat < 0.5f || vbat > 20.0f) return;  // 未校正・未接続の値は表示しない
  batteryCrit = (vbat < 10.2f);
  batteryLow = (vbat < 10.8f);
}

// --- 傾き（BNO055 の加速度から roll/pitch） ---
bool tiltAlarm = false;

void readIMU() {
  if (!imuOk) return;
  if (!bno.getEvent(&ev, Adafruit_BNO055::VECTOR_ACCELEROMETER)) return;
  float ax = ev.acceleration.x, ay = ev.acceleration.y, az = ev.acceleration.z;
  if (az == 0 && ax == 0 && ay == 0) return;
  tiltRoll = atan2(ay, az) * 180.0f / PI;
  tiltPitch = atan2(-ax, sqrt(ay * ay + az * az)) * 180.0f / PI;
  tiltAlarm = (fabs(tiltRoll) > 15.0f) || (fabs(tiltPitch) > 15.0f);
}

// --- 本体表示（上 5 行・列 0〜11・行 0〜4） ---
void drawX() {  // 非常停止
  for (int i = 0; i < 12; i++) {
    setPx(i, i * 4 / 11);
    setPx(i, 4 - i * 4 / 11);
  }
}

void drawBrokenLink() {  // ラズパイ切断
  for (int x = 0; x < 4; x++)
    for (int y = 1; y < 4; y++) { setPx(x, y); setPx(8 + x, y); }
  setPx(5, 1); setPx(6, 2); setPx(5, 3);  // 真ん中の裂け目
}

void drawTilted() {  // 傾き超過
  for (int y = 0; y < 4; y++)
    for (int x = 0; x < 4; x++) {
      int dx = (y < 2) ? 2 : -2;  // 上を右・下を左にずらして傾きに見せる
      setPx(4 + x + dx, y);
    }
}

void drawBattery(int bars) {  // bars: 点灯段数（0〜2）
  for (int x = 1; x <= 8; x++) { setPx(x, 0); setPx(x, 4); }  // 本体の上下
  setPx(1, 1); setPx(1, 2); setPx(1, 3);                      // 本体の左
  setPx(8, 1); setPx(8, 2); setPx(8, 3);                      // 本体の右
  setPx(9, 2);                                                // 端子
  for (int b = 0; b < bars; b++)
    for (int x = 2 + b * 3; x < 4 + b * 3; x++)
      for (int y = 1; y < 4; y++) setPx(x, y);
}

void drawMove(unsigned long now) {  // 移動中: 履帯が進行方向へ流れる
  unsigned long off = (now / 80) % 4;
  for (int x = 0; x < 12; x++) {
    int seg = (x + (int)off) % 4;
    if (cmdL >= 0) { if (seg != 0) setPx(x, 0); } else { if (seg != 3) setPx(x, 0); }
    if (cmdR >= 0) { if (seg != 0) setPx(x, 4); } else { if (seg != 3) setPx(x, 4); }
  }
}

void drawIdleDot() {  // 待機: 中央の ○
  setPx(5, 1); setPx(6, 1); setPx(5, 2); setPx(6, 2);
}

// --- 帯（下 3 行）: 左にモード、右にハートビート ---
void drawStrip(bool hbOn) {
  if (mode == MODE_AUTO) {          // 旗
    setPx(0, 5); setPx(0, 6); setPx(0, 7);
    setPx(1, 5); setPx(2, 5); setPx(1, 6);
  } else if (mode == MODE_TELEOP) {  // 十字キー
    setPx(1, 6); setPx(2, 5); setPx(2, 6); setPx(2, 7); setPx(3, 6);
  } else {                           // 待機: 点
    setPx(1, 6);
  }
  if (hbOn) setPx(11, 7);
}

unsigned long tSelfStart = 0;

void selfTest(unsigned long now) {  // 起動時: 全灯 → 縦帯スイープ（1 秒）
  unsigned long el = now - tSelfStart;
  clearPx();
  if (el < 400) {
    for (int i = 0; i < 12 * 8; i++) px[i] = 1;
  } else if (el < 1000) {
    int col = (int)((el - 400) / 600 * 12);
    for (int y = 0; y < 8; y++) setPx(constrain(col, 0, 11), y);
  }
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  matrix.begin();
  imuOk = bno.begin();
}

void loop() {
  unsigned long now = millis();

  // 起動チェック: 自己テスト中（t0 が 0 のうちは selfTest が進める）
  static bool testing = true;
  if (testing) {
    if (tSelfStart == 0) tSelfStart = now;
    selfTest(now);
    showFrame();
    if (now - tSelfStart >= 1000) {
      testing = false;
      t0 = now;             // 自己テスト終了をハートビートの基準に
      tBeat = now + 1000;
    }
    delay(20);
    return;
  }

  readSerial();

  // フェイルセーフ: 0.5 秒コマンドが来なければ停止
  if (now - tCmd > 500) { cmdL = 0; cmdR = 0; }

  static int lastL = 999, lastR = 999;
  if (cmdL != lastL || cmdR != lastR) {
    motorWrite(cmdL, cmdR);   // MOTOR_OUT_ENABLED=false の間は内部で何もしない
    lastL = cmdL; lastR = cmdR;
  }

  readBattery();
  readIMU();

  // ラズパイ切断判定: S 行を一度でも受けてから 3 秒途絶、または 10 秒待って未受信
  bool piLost = (tS != 0 && now - tS > 3000) || (tS == 0 && now > 10000);

  // 表示の組み立て
  clearPx();
  bool blink2 = (now / 250) % 2;    // 2Hz
  bool blink1 = (now / 500) % 2;    // 1Hz
  bool blinkSlow = (now / 1000) % 2;

  if (estop) {
    drawX();                                    // 常点
  } else if (BATTERY_ENABLED && batteryCrit) {
    if (blink1) drawBattery(0);
  } else if (piLost) {
    if (blink2) drawBrokenLink();
  } else if (BATTERY_ENABLED && batteryLow) {
    if (blink2) drawBattery(1);
  } else if (imuOk && tiltAlarm) {
    if (blink2) drawTilted();
  } else if (cmdL != 0 || cmdR != 0) {
    drawMove(now);
  } else {
    if (blinkSlow) drawIdleDot();
  }

  drawStrip(now - tBeatSeen < 150);
  showFrame();

  // ハートビート（ダッシュボードが見ている形式を維持）
  if (now >= tBeat) {
    tBeat = now + 1000;
    tBeatSeen = now;
    Serial.print("UNO OK up=");
    Serial.println((now - t0) / 1000UL);
  }

  delay(20);
}