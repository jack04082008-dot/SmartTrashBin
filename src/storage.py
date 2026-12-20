# 匯入 CSV 模組，用來讀寫表格資料
import csv

# 匯入 datetime，取得目前日期與時間
from datetime import datetime

# 匯入 Path，用來管理檔案及資料夾路徑
from pathlib import Path


# 取得專題最外層 SmartTrashBin 的路徑
BASE_DIR = Path(__file__).resolve().parent.parent

# 指定資料儲存的資料夾
DATA_DIR = BASE_DIR / "data"

# 指定 CSV 檔案名稱及位置
CSV_FILE = DATA_DIR / "trash_data.csv"


def save_data(distance, waiting, status):
    """將垃圾桶的測量資料及狀態儲存至 CSV 檔案。"""

    try:
        # 如果 data 資料夾不存在，就自動建立
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        # 判斷是否需要寫入欄位名稱
        need_header = not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0

        # 取得電腦目前的日期和時間
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 使用字典整理每一筆測量資料
        record = {
            "時間": current_time,
            "剩餘高度(cm)": round(distance, 1),
            "等待清運": waiting,
            "垃圾桶狀態": status
        }

        # 使用追加模式開啟 CSV，保留之前的歷史資料
        # newline="" 避免 Windows 寫入多餘的空白行
        # utf-8-sig 讓 Excel 可以正確顯示中文
        with open(CSV_FILE, "a", newline="", encoding="utf-8-sig") as file:

            # 使用字典的鍵作為 CSV 欄位名稱
            writer = csv.DictWriter(file, fieldnames=record.keys())

            # 第一次建立檔案時寫入標題
            if need_header:
                writer.writeheader()

            # 將本次測量資料寫入新的一列
            writer.writerow(record)

        # 回傳儲存成功的結果
        return True

    except (OSError, csv.Error) as error:
        # 如果檔案無法寫入，顯示錯誤並讓程式繼續執行
        print(f"資料儲存失敗：{error}")
        return False
    
def load_data():
    """讀取 CSV 檔案中的所有歷史測量資料。"""

    # 建立空串列，儲存所有歷史紀錄
    records = []

    try:
        # 如果尚未產生 CSV，直接回傳空串列
        if not CSV_FILE.exists():
            return records

        # 以讀取模式開啟 CSV 檔案
        with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as file:

            # 將每一列資料依照欄位名稱轉換成字典
            reader = csv.DictReader(file)

            # 逐筆讀取歷史資料
            for row in reader:
                try:
                    # CSV 讀取後預設為字串，因此轉換成浮點數
                    row["剩餘高度(cm)"] = float(row["剩餘高度(cm)"])

                    # 將文字 True、False 轉換成布林值
                    row["等待清運"] = row["等待清運"] == "True"

                    # 將整理完成的字典加入串列
                    records.append(row)

                except (ValueError, KeyError, TypeError):
                    # 跳過格式錯誤的資料
                    continue

    except (OSError, csv.Error, UnicodeError) as error:
        print(f"資料讀取失敗：{error}")

    # 回傳所有成功讀取的歷史紀錄
    return records