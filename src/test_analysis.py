# 匯入需要測試的自訂函式
from analysis import (
    calculate_percentage,
    average_percentage,
    count_collections,
    search_date
)


def test_percentage():
    """測試垃圾桶滿載百分比計算。"""

    # 空桶時應為 0%
    assert calculate_percentage(27) == 0

    # 滿載時應為 100%
    assert calculate_percentage(6) == 100

    # 剩餘高度為 16.5 公分時應為 50%
    assert calculate_percentage(16.5) == 50

    # 超過空桶高度時，百分比最低為 0%
    assert calculate_percentage(40) == 0

    # 低於滿載距離時，百分比最高為 100%
    assert calculate_percentage(3) == 100

    print("滿載百分比測試通過")


def test_average():
    """測試平均滿載程度計算。"""

    # 建立三筆模擬資料，分別為 0%、50%、100%
    records = [
        {"剩餘高度(cm)": 27},
        {"剩餘高度(cm)": 16.5},
        {"剩餘高度(cm)": 6}
    ]

    # 檢查平均值是否為 50%
    assert average_percentage(records) == 50

    # 檢查沒有資料時是否回傳 None
    assert average_percentage([]) is None

    print("平均滿載程度測試通過")


def test_collection():
    """測試清運次數統計功能。"""

    # 模擬兩次垃圾滿載及清空的過程
    records = [
        {"等待清運": False},
        {"等待清運": True},
        {"等待清運": True},
        {"等待清運": False},
        {"等待清運": True},
        {"等待清運": False}
    ]

    # 應該只計算兩次清運
    assert count_collections(records) == 2

    # 沒有資料時清運次數應為零
    assert count_collections([]) == 0

    print("清運次數測試通過")


def test_search():
    """測試遞迴二分搜尋及日期查詢功能。"""

    # 建立不同日期的模擬歷史資料
    records = [
        {"時間": "2026-12-18 10:00:00"},
        {"時間": "2026-12-19 11:00:00"},
        {"時間": "2026-12-19 12:00:00"},
        {"時間": "2026-12-20 13:00:00"}
    ]

    # 查詢具有兩筆資料的日期
    result = search_date(records, "2026-12-19")
    assert result == records[1:3]

    # 查詢不存在的日期
    assert search_date(records, "2026-12-25") == []

    # 測試空串列是否能正常處理
    assert search_date([], "2026-12-19") == []

    print("遞迴日期搜尋測試通過")


# 直接執行此檔案時，依序進行所有測試
if __name__ == "__main__":

    print("===== 開始自動化測試 =====")

    test_percentage()
    test_average()
    test_collection()
    test_search()

    print("===== 全部測試通過 =====")   