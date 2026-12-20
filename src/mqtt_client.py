# 從自己建立的 storage 模組匯入資料儲存函式
from storage import save_data

# 匯入 os 模組，用來取得環境變數
import os

# 匯入 json 模組，用來轉換 JSON 格式的資料
import json

# 匯入 MQTT 通訊套件，並將名稱簡寫為 mqtt
import paho.mqtt.client as mqtt

# 匯入讀取 .env 設定檔的函式
from dotenv import load_dotenv


# 讀取 .env 檔案，將裡面的設定載入環境變數
load_dotenv()

# 取得 MQTT 伺服器網址
BROKER = os.getenv("MQTT_BROKER")

# 取得連接埠，因為環境變數是字串，所以轉換成整數
# 如果沒有設定連接埠，預設使用 8883
PORT = int(os.getenv("MQTT_PORT", "8883"))

# 取得 MQTT 登入帳號
USER = os.getenv("MQTT_USER")

# 取得 MQTT 登入密碼
PASSWORD = os.getenv("MQTT_PASS")

# 取得電腦端的 MQTT 用戶端識別碼
CLIENT_ID = os.getenv("MQTT_CLIENT_ID")

# 取得要訂閱的 MQTT 主題
TOPIC = os.getenv("MQTT_TOPIC")


def on_connect(client, userdata, flags, reason_code, properties):
    """當電腦收到 MQTT 伺服器的連線結果時，自動執行此函式。"""

    # client：目前建立的 MQTT 用戶端物件
    # userdata：使用者自行設定的額外資料
    # flags：伺服器回傳的連線狀態資訊
    # reason_code：連線結果代碼
    # properties：MQTT 通訊的額外屬性

    # 連線結果為 0，代表連線成功
    if reason_code == 0:
        print("MQTT 連線成功")

        # 向伺服器訂閱垃圾桶資料的主題
        # qos=1 表示要求至少傳送一次的服務品質
        client.subscribe(TOPIC, qos=1)

        # 顯示目前申請訂閱的主題名稱
        print(f"正在訂閱：{TOPIC}")

    # 如果連線失敗，顯示失敗原因
    else:
        print(f"連線失敗：{reason_code}")


def on_message(client, userdata, msg):
    """每當收到 MQTT 訊息時，自動執行此函式。"""

    # client：目前的 MQTT 用戶端物件
    # userdata：使用者自行設定的額外資料
    # msg：收到的 MQTT 訊息，包含主題及資料內容

    # 嘗試解析收到的資料，避免格式錯誤造成程式中斷
    try:
        # msg.payload 取得 MQTT 訊息的實際內容
        # decode() 將位元組資料轉換成文字
        # json.loads() 將 JSON 文字轉換成 Python 字典
        data = json.loads(msg.payload.decode())

        # 從字典中取出超音波感測器測量的距離
        # 使用 float() 轉換成浮點數，保留小數
        distance = float(data["distance_cm"])

        # 取得垃圾桶是否正在等待清運
        # True 代表等待清運
        # False 代表目前沒有等待清運
        waiting = data["waiting_for_collection"]

        # 優先判斷 ESP32 是否已經確認滿載
        if waiting:
            status = "已滿載，等待清運"

        # 尚未確認滿載，但剩餘高度小於等於 15 公分
        elif distance <= 15:
            status = "即將滿載"

        # 其餘情況代表垃圾桶還有足夠的空間
        else:
            status = "空間充足"

        # 使用 f-string 將距離和狀態整合成一行輸出
        # .1f 表示距離顯示到小數點後一位
        print(f"剩餘高度：{distance:.1f} cm|狀態:{status}")
        
        #將每次收到的測量資料自動儲存至 CSV
        save_data(distance, waiting, status)

    # 捕捉資料處理過程中可能發生的錯誤
    # ValueError：JSON 格式錯誤或數值轉換失敗
    # KeyError：字典中缺少指定的欄位
    # TypeError：收到的資料型態不符合預期
    # as error：將錯誤資訊存入 error 變數
    except (ValueError, KeyError, TypeError) as error:
        print(f"資料解析失敗：{error}")


def start_mqtt():
    """建立 MQTT 用戶端，連接伺服器並持續接收資料。"""

    # 建立 MQTT 用戶端物件
    client = mqtt.Client(
        # 使用第二版的回呼函式介面
        mqtt.CallbackAPIVersion.VERSION2,

        # 設定電腦端的用戶端識別碼
        client_id=CLIENT_ID
    )

    # 設定登入 MQTT 伺服器所需的帳號與密碼
    client.username_pw_set(USER, PASSWORD)

    # 啟用 TLS 加密連線，保護傳輸中的資料
    client.tls_set()

    # 指定收到連線結果時要執行的函式
    client.on_connect = on_connect

    # 指定收到 MQTT 訊息時要執行的函式
    client.on_message = on_message

    # 嘗試連接 MQTT 伺服器
    try:
        print("正在連接 MQTT 伺服器...")

        # BROKER：MQTT 伺服器網址
        # PORT：伺服器連接埠
        # 60：Keep Alive 心跳間隔設定，單位為秒
        client.connect(BROKER, PORT, 60)

        # 持續處理 MQTT 網路通訊
        # 收到連線結果時執行 on_connect()
        # 收到訂閱主題的訊息時執行 on_message()
        client.loop_forever()

    # 捕捉網路連線相關錯誤
    except OSError as error:
        print(f"連線錯誤：{error}")

    # 當使用者按下 Ctrl+C 時停止程式
    except KeyboardInterrupt:
        print("程式已停止")

    # 無論正常結束或發生錯誤，都會執行此區段
    finally:
        # 主動中斷與 MQTT 伺服器的連線
        client.disconnect()


# 判斷目前檔案是否被直接執行
# 如果被其他 Python 檔案匯入，就不會自動啟動 MQTT
if __name__ == "__main__":
    # 呼叫函式，開始執行 MQTT 接收程式
    start_mqtt()