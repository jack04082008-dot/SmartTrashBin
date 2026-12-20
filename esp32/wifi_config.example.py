# 使用前請將此檔案複製並命名為 wifi_config.py
# 再填入自己的 Wi-Fi 和 MQTT 連線資料

# Wi-Fi 設定
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASSWORD"

# MQTT 伺服器設定
MQTT_BROKER = "mqtt.clearsky.idv.tw"
MQTT_PORT = 1883

# MQTT 帳號密碼
MQTT_USER = b"YOUR_MQTT_USERNAME"
MQTT_PASS = "YOUR_MQTT_PASSWORD"

# ESP32 用戶端識別碼
CLIENT_ID = b"D1587666"

# 感測資料發布主題
TOPIC = b"D1587666/aita/esp32/bin/status"

# 蜂鳴器控制訂閱主題
BUZZER_TOPIC = b"D1587666-nodered/aita/esp32/bin/buzzer"