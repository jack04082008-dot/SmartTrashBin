# 匯入日期處理工具，用來驗證使用者輸入的日期
from datetime import datetime

# 匯入 MQTT 即時監測功能
from mqtt_client import start_mqtt

# 匯入歷史資料讀取功能
from storage import load_data

# 匯入自己建立的資料分析函式
from analysis import (
    calculate_percentage,
    average_percentage,
    count_collections,
    search_date
)


def show_menu():
    """顯示系統功能選單並取得使用者選擇。"""

    print("\n===== 智慧垃圾桶管理系統 =====")
    print("1. 啟動即時監測")
    print("2. 查看歷史資料統計")
    print("3. 查詢指定日期紀錄")
    print("4. 查看最近十筆資料")
    print("5. 結束程式")

    # 接收使用者輸入並移除前後空白
    choice = input("請選擇功能：").strip()

    # 回傳使用者選擇的功能
    return choice


def show_statistics(records):
    """顯示歷史資料的統計結果。"""

    # 檢查是否有歷史資料
    if not records:
        print("目前沒有歷史資料")
        return

    # 呼叫分析模組計算平均滿載程度
    average = average_percentage(records)

    # 計算歷史清運次數
    count = count_collections(records)

    # 顯示統計結果
    print("\n===== 歷史資料統計 =====")
    print(f"資料總筆數：{len(records)} 筆")
    print(f"平均滿載程度：{average:.2f}%")
    print(f"總清運次數：{count} 次")


def show_records(records):
    """逐筆顯示指定的垃圾桶歷史紀錄。"""

    # 如果沒有符合的資料，就結束此函式
    if not records:
        print("查無相關資料")
        return

    # 使用迴圈逐筆取得歷史紀錄
    for record in records:

        # 取得每筆資料的時間、距離及狀態
        time = record["時間"]
        distance = record["剩餘高度(cm)"]
        status = record["垃圾桶狀態"]

        # 根據剩餘高度計算滿載百分比
        percent = calculate_percentage(distance)

        # 將每筆資料格式化後輸出
        print(
            f"{time}｜"
            f"剩餘高度：{distance:.1f} cm｜"
            f"滿載程度：{percent}%｜"
            f"狀態：{status}"
        )


def query_date(records):
    """驗證使用者輸入的日期並查詢歷史資料。"""

    # 取得使用者想查詢的日期
    target = input("請輸入日期（YYYY-MM-DD）：").strip()

    try:
        # 驗證日期是否存在並統一日期格式
        date = datetime.strptime(target, "%Y-%m-%d")
        target = date.strftime("%Y-%m-%d")

    except ValueError:
        # 日期格式錯誤或日期不存在時顯示提示
        print("日期錯誤，請輸入有效日期，例如 2026-12-20")
        return

    # 呼叫包含遞迴二分搜尋的日期查詢函式
    result = search_date(records, target)

    # 顯示符合條件的資料筆數
    print(f"\n查詢日期：{target}")
    print(f"符合資料：{len(result)} 筆")

    # 顯示查詢結果
    show_records(result)


def main():
    """控制整個管理系統的執行流程。"""

    # 使用迴圈讓使用者可以重複選擇功能
    while True:

        # 顯示選單並取得使用者選擇
        choice = show_menu()

        if choice == "1":

            # 啟動 MQTT 接收及 CSV 自動儲存
            print("進入即時監測，按 Ctrl+C 返回選單")
            start_mqtt()

        elif choice == "2":

            # 重新讀取最新的歷史資料並進行統計
            records = load_data()
            show_statistics(records)

        elif choice == "3":

            # 查詢使用者指定日期的歷史資料
            records = load_data()
            query_date(records)

        elif choice == "4":

            # 讀取歷史資料並取得最後十筆紀錄
            records = load_data()
            show_records(records[-10:])

        elif choice == "5":

            # 結束迴圈並關閉程式
            print("感謝使用智慧垃圾桶管理系統")
            break

        else:

            # 如果輸入無效選項，提示使用者重新輸入
            print("輸入錯誤，請輸入 1～5")


# 直接執行此檔案時啟動管理系統
if __name__ == "__main__":
    main()