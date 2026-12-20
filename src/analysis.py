# 從自己建立的 storage 模組匯入歷史資料讀取函式
from storage import load_data


# 空桶及滿載時的實際測量距離
EMPTY_DISTANCE = 27
FULL_DISTANCE = 6


def calculate_percentage(distance):
    """根據剩餘高度計算垃圾桶滿載百分比。"""

    # 計算目前垃圾占用的高度
    used_height = EMPTY_DISTANCE - distance

    # 計算垃圾桶可使用的總高度
    total_height = EMPTY_DISTANCE - FULL_DISTANCE

    # 將占用高度轉換成百分比
    percentage = used_height / total_height * 100

    # 限制百分比在 0 到 100 之間
    percentage = max(0, min(100, percentage))

    # 回傳四捨五入後的整數百分比
    return round(percentage)


def average_percentage(records):
    """計算所有歷史紀錄的平均滿載程度。"""

    # 如果沒有歷史資料，避免除以零
    if len(records) == 0:
        return None

    # 建立累加變數
    total = 0

    # 逐筆取得歷史資料
    for record in records:

        # 取得該筆資料的剩餘高度
        distance = record["剩餘高度(cm)"]

        # 呼叫自訂函式計算滿載百分比
        percentage = calculate_percentage(distance)

        # 累加每一筆滿載百分比
        total += percentage

    # 總百分比除以資料筆數
    average = total / len(records)

    # 回傳平均值，保留小數點後兩位
    return round(average, 2)


def count_collections(records):
    """統計歷史紀錄中的清運次數。"""

    # 初始化清運次數
    count = 0

    # 記錄上一筆是否正在等待清運
    previous = False

    # 依照時間順序逐筆檢查
    for record in records:

        # 取得目前的清運狀態
        current = record["等待清運"]

        # 如果上一筆為滿載，目前已解除滿載
        # 代表完成一次清運
        if previous and not current:
            count += 1

        # 更新上一筆狀態
        previous = current

    # 回傳清運總次數
    return count


def find_first_date(records, target, left, right):
    """使用遞迴二分搜尋，尋找指定日期的第一筆資料位置。"""

    # 終止條件：搜尋範圍已經縮小到同一個位置
    if left >= right:
        return left

    # 計算搜尋範圍的中間位置
    middle = (left + right) // 2

    # 取得時間字串前十個字元，也就是年月日
    current_date = records[middle]["時間"][:10]

    # 如果目前日期比目標日期早
    # 繼續搜尋右半部
    if current_date < target:
        return find_first_date(
            records, target, middle + 1, right
        )

    # 如果目前日期等於或晚於目標日期
    # 繼續搜尋左半部，尋找最早符合的位置
    return find_first_date(
        records, target, left, middle
    )


def search_date(records, target):
    """查詢指定日期的所有垃圾桶歷史紀錄。"""

    # 建立空串列，儲存查詢結果
    result = []

    # 確保歷史資料按照時間排序
    records = sorted(records, key=lambda row: row["時間"])

    # 使用遞迴函式找出指定日期的起始位置
    start = find_first_date(
        records, target, 0, len(records)
    )

    # 從找到的位置開始逐筆讀取
    for i in range(start, len(records)):

        # 取得目前紀錄的日期
        date = records[i]["時間"][:10]

        # 如果日期已經不同，停止搜尋
        if date != target:
            break

        # 將符合日期的資料加入結果
        result.append(records[i])

    # 回傳符合日期的所有紀錄
    return result


# 直接執行此檔案時進行功能測試
if __name__ == "__main__":

    # 讀取 CSV 歷史資料
    records = load_data()

    # 顯示歷史資料總筆數
    print(f"歷史資料筆數：{len(records)} 筆")

    # 測試平均滿載程度
    average = average_percentage(records)

    if average is not None:
        print(f"平均滿載程度：{average:.2f}%")
    else:
        print("目前沒有歷史資料")

    # 測試清運次數統計
    count = count_collections(records)
    print(f"歷史清運次數：{count} 次")

    # 測試指定日期查詢
    result = search_date(records, "2026-12-20")
    print(f"指定日期資料：{len(result)} 筆")