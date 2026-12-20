# 匯入 ESP32 硬體控制功能
from machine import Pin, PWM, time_pulse_us

# 匯入時間控制功能
from time import sleep_ms, sleep_us, ticks_ms, ticks_diff

# 匯入網路連線模組
import network

# 匯入 JSON 資料轉換模組
import json

# 匯入 MQTT 通訊功能
from umqtt.simple import MQTTClient, MQTTException

# 匯入獨立存放的 Wi-Fi 和 MQTT 設定
import wifi_config as config


# ==============================
# 一、系統參數設定
# ==============================

# 剩餘高度小於等於 6 公分，視為可能滿載
FULL_CM = 6

# 剩餘高度大於等於 25 公分，視為可能清空
EMPTY_CM = 25

# 必須連續符合三次才改變狀態
REQUIRED_READINGS = 3

# 每次測量間隔 500 毫秒
MEASURE_INTERVAL = 500

# 網路連線失敗後，每 5 秒重新嘗試
RETRY_INTERVAL = 5000

# 預設開啟蜂鳴器提醒
buzzer_enabled = True


# ==============================
# 二、硬體接腳設定
# ==============================

# GPIO23 負責發送超音波觸發訊號
trig = Pin(23, Pin.OUT, value=0)

# GPIO22 負責接收超音波回音訊號
echo = Pin(22, Pin.IN)

# GPIO21 控制低電位觸發的蜂鳴器
# 初始設定為高電位，讓蜂鳴器保持安靜
buzzer = Pin(21, Pin.OUT, value=1)


# ==============================
# 三、蜂鳴器控制
# ==============================

def beep():
    """讓蜂鳴器發出一次短音。"""

    # 使用 PWM 產生 2000 Hz 的聲音
    tone = PWM(buzzer, freq=2000, duty=512)

    try:
        # 持續發出聲音 0.3 秒
        sleep_ms(300)

    finally:
        # 停止 PWM 訊號
        tone.deinit()

        # 恢復高電位，避免蜂鳴器持續發聲
        buzzer.init(Pin.OUT, value=1)


# ==============================
# 四、超音波距離測量
# ==============================

def read_distance():
    """測量垃圾桶剩餘高度，失敗時回傳 None。"""

    try:
        # 先將觸發訊號設為低電位
        trig.off()
        sleep_us(2)

        # 產生持續 10 微秒的觸發訊號
        trig.on()
        sleep_us(10)
        trig.off()

        # 測量超音波來回所需的時間
        # 最多等待 30000 微秒
        pulse = time_pulse_us(echo, 1, 30000)

        # 沒有收到有效回音時回傳 None
        if pulse <= 0:
            return None

        # 聲速約為每微秒 0.0343 公分
        # 因為超音波經過來回距離，所以除以 2
        distance = pulse * 0.0343 / 2

        # 回傳測量距離
        return distance

    except OSError as error:
        # 感測器異常時避免整個程式停止
        print("感測器讀取失敗：", error)
        return None


# ==============================
# 五、接收遠端蜂鳴器指令
# ==============================

def show_received(topic, message):
    """接收 Node-RED 傳送的蜂鳴器控制指令。"""

    # 允許此函式修改全域的蜂鳴器狀態
    global buzzer_enabled

    # 確認收到的是蜂鳴器控制主題
    if topic == config.BUZZER_TOPIC:

        # Dashboard 開關開啟
        if message == b"true":
            buzzer_enabled = True
            print("蜂鳴器提醒已開啟")

        # Dashboard 開關關閉
        elif message == b"false":
            buzzer_enabled = False
            print("蜂鳴器提醒已關閉")

        # 忽略無法辨識的控制指令
        else:
            print("收到無效的蜂鳴器指令")


# ==============================
# 六、Wi-Fi 連線
# ==============================

def connect_wifi(wifi):
    """嘗試連接 Wi-Fi，並回傳目前連線狀態。"""

    try:
        # 啟用 ESP32 無線網路功能
        wifi.active(True)

        # 已經連線時直接回傳成功
        if wifi.isconnected():
            return True

        print("正在連接 Wi-Fi...")

        # 從設定檔取得熱點名稱及密碼
        wifi.connect(config.WIFI_SSID, config.WIFI_PASS)

        # 最多等待 10 秒
        for i in range(20):

            if wifi.isconnected():
                print("Wi-Fi 連線成功")
                print("IP 位址：", wifi.ifconfig()[0])
                return True

            sleep_ms(500)

        print("Wi-Fi 連線逾時")

    except OSError as error:
        print("Wi-Fi 連線失敗：", error)

    # 連線失敗後交由主程式稍後重試
    return False


# ==============================
# 七、MQTT 連線
# ==============================

def close_mqtt(client):
    """關閉 MQTT 網路連線，釋放連線資源。"""

    if client is None:
        return

    try:
        client.disconnect()

    except (OSError, MQTTException, AttributeError):
        # 連線異常時直接關閉底層網路連線
        try:
            client.sock.close()
        except (OSError, AttributeError):
            pass


def connect_mqtt():
    """建立 MQTT 連線並訂閱遠端控制主題。"""

    client = None

    try:
        print("正在連接 MQTT...")

        # 使用設定檔中的資料建立 MQTT 用戶端
        client = MQTTClient(
            config.CLIENT_ID,
            config.MQTT_BROKER,
            port=config.MQTT_PORT,
            user=config.MQTT_USER,
            password=config.MQTT_PASS.encode(),
            keepalive=60
        )

        # 指定收到遠端訊息時執行的函式
        client.set_callback(show_received)

        # 連接 MQTT 伺服器
        client.connect()

        # 限制訂閱時等待伺服器回覆的時間
        client.sock.settimeout(5)

        # 每次重新連線後都重新訂閱控制主題
        client.subscribe(config.BUZZER_TOPIC, qos=1)

        print("MQTT 連線成功")
        print("已訂閱蜂鳴器控制主題")

        # 回傳建立完成的 MQTT 用戶端
        return client

    except (OSError, MQTTException) as error:
        print("MQTT 連線失敗：", error)

        # 清理失敗的連線
        close_mqtt(client)
        return None


# ==============================
# 八、發布垃圾桶資料
# ==============================

def publish_data(client, distance, waiting):
    """將測量距離及清運狀態發布至 MQTT。"""

    # 使用字典整理感測資料
    data = {
        "distance_cm": round(distance, 1),
        "waiting_for_collection": waiting
    }

    # 將 Python 字典轉換成 JSON 文字
    payload = json.dumps(data)

    # 設定網路等待逾時時間
    client.sock.settimeout(5)

    # 使用 QoS 1 發布資料
    client.publish(
        config.TOPIC,
        payload.encode(),
        qos=1
    )

    # 顯示已發布的資料
    print("已送出：", payload)


# ==============================
# 九、主程式
# ==============================

def main():
    """持續監測垃圾桶，處理滿載提醒及網路通訊。"""

    # 建立 Wi-Fi 網路物件
    wifi = network.WLAN(network.STA_IF)

    # 初始狀態尚未建立 MQTT 連線
    client = None

    # 記錄連續符合滿載條件的次數
    full_count = 0

    # 記錄連續符合清空條件的次數
    empty_count = 0

    # 初始狀態為尚未滿載
    waiting = False

    # 記錄上一次重新連線的時間
    last_retry = None

    # 記錄最後一次發布資料或傳送心跳的時間
    last_send = ticks_ms()

    try:
        while True:

            # ------------------------------
            # 檢查 Wi-Fi 是否中斷
            # ------------------------------

            if not wifi.isconnected() and client is not None:

                print("Wi-Fi 已中斷")

                close_mqtt(client)
                client = None

            # ------------------------------
            # Wi-Fi 或 MQTT 自動重新連線
            # ------------------------------

            if client is None:

                # 第一次執行或距離上次重試已達 5 秒
                if (last_retry is None or
                        ticks_diff(ticks_ms(), last_retry)
                        >= RETRY_INTERVAL):

                    # Wi-Fi 成功後才嘗試連接 MQTT
                    if connect_wifi(wifi):
                        client = connect_mqtt()

                    last_retry = ticks_ms()

            # ------------------------------
            # 檢查遠端蜂鳴器控制指令
            # ------------------------------

            if client is not None:

                try:
                    # 檢查是否有新的 MQTT 訊息
                    client.check_msg()

                    # 長時間沒有測量資料時傳送心跳
                    if ticks_diff(ticks_ms(), last_send) >= 30000:
                        client.ping()
                        last_send = ticks_ms()

                except (OSError, MQTTException) as error:
                    print("MQTT 接收異常：", error)

                    close_mqtt(client)
                    client = None

            # ------------------------------
            # 讀取超音波距離
            # ------------------------------

            distance = read_distance()

            # 如果測量失敗，重新累計連續次數
            if distance is None:

                print("沒有收到回音")

                full_count = 0
                empty_count = 0

                # 保留原本的滿載狀態
                sleep_ms(MEASURE_INTERVAL)
                continue

            # ------------------------------
            # 判斷是否已完成清運
            # ------------------------------

            if waiting:

                # 剩餘高度達到清空門檻
                if distance >= EMPTY_CM:
                    empty_count += 1

                else:
                    empty_count = 0

                # 連續三次符合條件才解除滿載
                if empty_count >= REQUIRED_READINGS:

                    waiting = False
                    empty_count = 0

                    print("垃圾桶已清空")

            # ------------------------------
            # 判斷是否滿載
            # ------------------------------

            else:

                # 剩餘高度達到滿載門檻
                if distance <= FULL_CM:
                    full_count += 1

                else:
                    full_count = 0

                # 連續三次符合條件才確認滿載
                if full_count >= REQUIRED_READINGS:

                    waiting = True
                    full_count = 0

                    print("垃圾桶滿載，請清運")

                    # 根據遠端開關決定是否發出提醒
                    if buzzer_enabled:
                        beep()

                    else:
                        print("目前為靜音模式")

            # ------------------------------
            # MQTT 資料傳送
            # ------------------------------

            if client is not None:

                try:
                    publish_data(client, distance, waiting)
                    last_send = ticks_ms()

                except (OSError, MQTTException) as error:

                    # 發布失敗時等待下一次重新連線
                    print("MQTT 發布失敗：", error)

                    close_mqtt(client)
                    client = None

            else:

                # 網路中斷時仍可執行本地測量和滿載判斷
                print("離線測量：%.1f cm" % distance)

            # 等待下一次測量
            sleep_ms(MEASURE_INTERVAL)

    finally:

        # 程式結束時關閉 MQTT 連線
        close_mqtt(client)

        # 確保蜂鳴器停止發聲
        buzzer.init(Pin.OUT, value=1)

        print("系統已停止")


# 直接執行時啟動主程式
if __name__ == "__main__":
    main()