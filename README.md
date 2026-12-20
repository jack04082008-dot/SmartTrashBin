# SmartTrashBin｜租屋垃圾桶滿載提醒與清運紀錄

我用 ESP32 量測桶內的剩餘高度，讓管理者在 Node-RED 看板查看哪些時候需要收垃圾並用 Python 保存歷史資料。

## 使用情境

租屋處的共用垃圾桶每天累積的速度不同所以我希望垃圾快滿時能先看到提醒，清空後可以自動留下紀錄，晚上還能把現場提示音關掉。這次用一個桶測試從投放、滿載到清空的完整流程。

| 條件 | 系統動作 |
| --- | --- |
| 手短暫經過桶口 | 連續讀數未達 3 次，維持原狀 |
| 連續 3 次測到 6 cm 以下（含） | 進入待清運狀態，開啟提醒時嗶一次 |
| 滿載後垃圾稍微下沉 | 維持待清運狀態，避免反覆響鈴 |
| 連續 3 次測到 25 cm 以上（含） | 解除待清運，記錄一次清運 |
| 沒有回音 | 重設連續讀數計數，保留原本的清運狀態 |

空桶實測約 27 cm。看板用 `(27 − 距離) ÷ (27 − 6) × 100` 估計滿載程度，四捨五入並限制在 0～100%，百分比會隨單次讀數變動，文字狀態則會等 ESP32 確認連續讀數。舉例來說，滿載後量到 24 cm，畫面仍會顯示待清運。

## 系統與網路架構

```mermaid
flowchart TD
    S["HC-SR04 超音波測距"] --> E["ESP32 · MicroPython"]
    E -->|"GPIO21"| B["MH-FMD 蜂鳴器"]
    E <-->|"Wi-Fi"| H["手機熱點"]
    H <-->|"MQTT · TCP 1883"| M["mqtt.clearsky.idv.tw"]
    M <-->|"MQTT · TLS 8883"| N["Node-RED"]
    N <-->|"HTTP 1880 · /ui"| D["瀏覽器看板與提醒開關"]
    M -->|"MQTT · TLS 8883"| P["電腦端 Python"]
    P --> C["data/trash_data.csv"]
```

**圖 1　資料與控制路徑。** ESP32 負責判斷滿載和控制蜂鳴器。Node-RED 與電腦端 Python 各自訂閱狀態，開啟任一端都能獨立接收資料。

## 裝置分解與接線

```mermaid
flowchart TD
    A["USB 供電線 ×1 · 5 V"] --> B["ESP32 開發板 ×1 · ESP32-WROOM-32E"]
    B --> C["麵包板 ×1 · 杜邦線一組 · 共地"]
    C --> D["HC-SR04 ×1 · 5 V · Trig 接 GPIO23"]
    C --> E["220 Ω 電阻 ×3 · Echo 分壓至 GPIO22"]
    C --> F["MH-FMD ×1 · 3.3 V · I/O 接 GPIO21"]
    D --> G["桶口固定位置 · 兩個圓筒朝下"]
    G --> H["測試桶 ×1 · 空桶距離 27 cm"]
```

**圖 2　桌上原型的零件與安裝位置示意。** 將感測器固定在桶口，讓探頭朝向桶底並避開桶緣。接線前拔掉 USB。

| 元件 | 元件腳位 | ESP32 或接線位置 | 電壓與用途 |
| --- | --- | --- | --- |
| HC-SR04 | VCC、GND | 5V、GND | 5 V 供電 |
| HC-SR04 | Trig | GPIO23 | 3.3 V 觸發訊號 |
| HC-SR04 | Echo | 經分壓後接 GPIO22 | 約 5 V 降至約 3.3 V |
| MH-FMD | VCC、GND | 3V3、GND | 3.3 V 供電 |
| MH-FMD | I/O | GPIO21 | 低電位觸發，PWM 2000 Hz、300 ms |

原型的 Echo 線先經一顆 220 Ω 電阻到訊號取樣點，取樣點接 GPIO22，再經另外兩顆串聯的 220 Ω 電阻接 GND。兩個模組和 ESP32 共用地線。

## MQTT 主題規劃

| Topic | 方向 | 訊息範例 | 發布 QoS | Retain |
| --- | --- | --- | --- | --- |
| `D1587666/aita/esp32/bin/status` | ESP32 → Node-RED、Python | `{"distance_cm":5.2,"waiting_for_collection":true}` | 1 | 否 |
| `D1587666-nodered/aita/esp32/bin/buzzer` | Node-RED → ESP32 | `true` 開啟、`false` 靜音 | 1 | 否 |

QoS 1 讓發送端取得伺服器確認，重送時可能收到重複訊息。因此清運次數只在等待清運從 true 轉為 false 時加一，即時量測會持續更新，而控制指令只在切換時送出。兩個主題都關閉保留功能，板子重新開機後預設開啟聲音需要靜音請再操作開關。

測試使用的 Client ID 分別是 `D1587666`、`D1587666-nodered` 和 `D1587666-python`。實測把控制主題開頭改成 Node-RED 的 Client ID 後，ESP32 才收到開關指令。換帳號重現時，請依伺服器授權同步調整三端的主題與識別碼。

## 安裝與執行

### 1. 電腦端環境

安裝 Python 3.12 以上與 uv，在專題根目錄執行下列指令。

```powershell
uv sync
uv run src/test_analysis.py
```

在根目錄建立 `.env`，把帳號和密碼換成授課教師提供的資料。

```dotenv
MQTT_BROKER=mqtt.clearsky.idv.tw
MQTT_PORT=8883
MQTT_USER=YOUR_MQTT_USERNAME
MQTT_PASS=YOUR_MQTT_PASSWORD
MQTT_CLIENT_ID=D1587666-python
MQTT_TOPIC=D1587666/aita/esp32/bin/status
```

### 2. ESP32

1. 在 Thonny 選擇 MicroPython (ESP32) 和板子的 USB 連接埠，確認板上可匯入 `umqtt.simple`。
2. 複製 `esp32/wifi_config.example.py` 為 `esp32/wifi_config.py`，填入 Wi-Fi、MQTT 帳密，保留範本中的資料型別。
3. 備份板子原有的啟動檔，將 `esp32/main.py` 和剛填好的 `wifi_config.py` 上傳到板子根目錄。開啟熱點並重新上電，板子會自動執行。
4. 真實的 `.env` 和 `wifi_config.py` 只放在本機或板子上，交作業壓縮檔也要排除。

### 3. Python 即時監測與歷史紀錄

```powershell
uv run src/main.py
```

選 1 開始監測與寫入 CSV，按 Ctrl+C 返回選單。選 2 看歷史統計，選 3 輸入 YYYY-MM-DD 查詢，選 4 看最近十筆，選 5 結束。第一次收到有效資料時，程式會建立 `data/trash_data.csv`。

### 4. Node-RED 看板

1. 在已安裝 Node-RED 的電腦執行 `node-red`，開啟 [編輯器](http://localhost:1880)。
2. 在管理套件中確認已安裝 `node-red-dashboard`，本次匯出版本為 3.6.6。
3. 匯入 [node-red/flow.json](node-red/flow.json)，編輯 `MQTT_Test` 的安全設定，填入授權帳密。確認使用 TLS、連接埠 8883 及上述 Node-RED Client ID。
4. 按部署後開啟 [智慧垃圾桶監控系統](http://localhost:1880/ui)，查看剩餘高度、滿載百分比、近五分鐘折線圖、清運次數和上次清運時間。切換「蜂鳴器提醒」可控制下一次滿載時是否響鈴。

## 程式分工與驗證

| 檔案 | 功能 |
| --- | --- |
| [esp32/main.py](esp32/main.py) | 測距、連續讀數判斷、蜂鳴器、網路重連 |
| [src/main.py](src/main.py) | 互動選單、日期和選項驗證 |
| [src/mqtt_client.py](src/mqtt_client.py) | 接收 JSON、判斷顯示狀態、呼叫儲存函式 |
| [src/storage.py](src/storage.py) | 追加 CSV、讀取歷史資料與型別轉換 |
| [src/analysis.py](src/analysis.py) | 滿載百分比、平均值、清運統計、遞迴日期搜尋 |
| [src/test_analysis.py](src/test_analysis.py) | 四組自動化測試，共 12 個 assert |

日期查詢先依時間排序，再用遞迴二分搜尋找出第一筆日期大於或等於目標的位置。每次只搜尋一半的區間，左右邊界相遇就停止。從該位置往後讀到日期改變，便能保留同一天的所有紀錄。

| 測試情境 | 預期結果 | 實測結果 |
| --- | --- | --- |
| 距離連續為 6.0、3.6、2.7 cm | 第三筆進入待清運 | 第三筆顯示已滿載 |
| 滿載後移開遮擋物 | 連續三次達清空門檻後計一次 | 歷史清運次數從 0 變成 1 |
| 在看板切換提醒，再分別觸發滿載 | 關閉時靜音，開啟時響一次 | 兩種模式均符合預期 |
| 關閉再開啟手機熱點 | 恢復傳輸 | ESP32 自動重連，電腦重新收到距離 |
| 輸入 2026-13-50 或選項 8 | 顯示錯誤並返回選單 | 兩項均通過 |
| 執行自動化測試 | 四組測試通過 | 12 個驗證條件全部通過 |

## 已知限制與後續改進

- 感測器只量到探頭下方的高度。垃圾堆在側邊時，估計值可能偏低。測試時探頭移出桶口曾讀到 118.8 cm，換算後仍顯示 0%。後續可加入超出桶深的異常提示。
- Wi-Fi 或 MQTT 中斷後，板子會重新嘗試連線。重連期間測距可能暫停，離線資料尚未補傳。若超音波沒有回音，板子會跳過該筆，看板可能停在最後一次數值。
- Python 只在即時監測期間寫入 CSV。看板顯示當日清運次數，Python 統計涵蓋整份 CSV。若 Node-RED 使用記憶體保存狀態，重新啟動後看板計數可能重設。

## 參考資料與 AI 使用聲明

- 逢甲大學《基礎程式設計（一）》期末專題規格、W01–W06 與 W09–W11 課堂講義。
- 課程教材《ESP32 Demo》及《ESP32、MQTT、Raspberry、Node-RED》。
- 我使用 ChatGPT 協助發想情境、撰寫及註解程式草稿、排查 MQTT 收發問題、設計自動化測試和整理說明文件。我完成實體接線、量測空桶與滿載距離、設定 Node-RED 流程，並實測清運統計、遠端靜音、斷線重連及 CSV 查詢。
