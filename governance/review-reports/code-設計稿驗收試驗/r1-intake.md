# 第 1 輪收貨紀錄

七席全部交回才存檔;七席都是 claude-sonnet-5-6(從逐字稿的 model 欄核對)。引句:六席全數錨定;資安席沒有發現,所以沒有引句。資源席檔尾有一行「max severity: minor」格式不合,退回該席自己拿掉那一行後重交。沒有席動過 repo。

## 重現表

| 發現 | 哪幾席報的 | 嚴重度 | 重現 | 處置 |
|---|---|---|---|---|
| A1 | 正確性 F1、邊界 F1、通才 F2、資源 F1 | major | HIT 正確版看得到、受測版沒有標準圖,判定回「沒紅」 | 折 |
| A2 | 正確性 F2、邊界 F4、資源 F3、通才 F7 | minor | HIT 讀碼成立;修後在模擬器換對照表重跑同一夾,確認會擋 | 折 |
| A3 | 資源 F2 | minor | HIT 修後在模擬器讓它按不存在的按鈕:回失敗碼、沒留證據 | 折 |
| A4 | 資源 F4 | minor | HIT 指定沒有證據的版本,輸出空的而且成功 | 折 |
| A5 | 邊界 F5 | minor | HIT 元件名打錯,默默少裁一張 | 折 |
| A6 | 邊界 F3 | minor | HIT 全形冒號的註記整條消失 | 折 |
| A7 | 正確性 F5 | minor | HIT 丟 KeyError | 折 |
| B1 | 邊界 F2、正確性 F3 | major | HIT 圖示色、外框粗細、透明度、停用、對齊、容器寬度都不列 | 折 |
| C1 | 整合 F2、通才 F1 | major | HIT README 沒有 known、crops、build_ios 三步 | 折 |
| C2 | 整合 F1、正確性 F4、邊界 F7、通才 F3 | major | HIT 指紋檔只有 48 張,計分用 69 張 | 折 |
| C3 | 邊界 F6、通才 F5 | minor | HIT 核對入庫的指紋檔永遠說不同 | 折 |
| C4 | 邊界 F8、通才 F4 | minor | HIT 第一版的設計檔不在任何指紋檔裡 | 折 |
| C5 | 整合 F3 | minor | HIT 封存後也改過判定與計分的周邊 | 折 |
| C6 | 架構對齊 F1 | minor | HIT 沒寫要 Pillow | 折 |
| C7 | 整合 F11 | minor | HIT 逐題明細、澆水逐題、重錄清單、查對話紀錄的程式都沒交代 | 折 |
| D1 | 整合 F4、通才 F6 | minor | HIT 沒過的是三項,筆記寫兩處 | 折 |
| D2 | 整合 F5 | minor | HIT 核對席看的是舊清單的告警 | 折 |
| D3 | 整合 F6 | minor | HIT 95.1% 是前一次澆水畫面量的,那張卡片陰影較深(每色最多差 41 階);這次第 32 題只差 14 階 | 折 |
| D4 | 整合 F7 | minor | HIT 撤除條件寫刪程式,處置是留著 | 折 |
| D5 | 整合 F8 | minor | HIT 行數是攤開排版前的 | 折 |
| D6 | 整合 F9 | minor | HIT 至少 10 種告警沒有考題 | 折 |
| D7 | 整合 F10 | minor | HIT 引的實測是另一個方塊,不是這顆按鈕 | 折 |

合計 36 條原始發現併成 22 條,全部折,沒有放行、沒有駁回。資安席 0 條。

**這次的分數有沒有踩到 A1**:沒有。計分用的 369 格 Android 證據裡,非正確版寫「新存」的只有第 17 題大字那一格的兩個元件,正確版在那個情境都看不到它們。
**分數有沒有因為修補而變**:沒有。40 題兩個平台、澆水畫面兩個平台、第二版畫面兩個平台用修後的程式重判,逐條告警相同;分數檔與改版清單逐位元組相同。

## 分組與出處清單

- **A 證據缺了卻當成好的**(A1–A7):同一族的位置=兩支蒐集程式、三支執行腳本、`evaluate.py` 的缺證據檢查、`crops.py` 的名字、`table.py` 的註記、`judge.py` 三種做法。保留案例:正確版第一次存圖、正確版本來就看不到的元件、沒有標準意義的註記。
- **B 改版比對漏看**(B1):判定會用到的每一種標準逐一列出,比對要列得出來。保留案例:範例資料改變、被文字撐大的容器、整版沒改,都不列。
- **C 文件與封存**(C1–C7):README、CHANGES、seals、results。
- **D 筆記說法**(D1–D7):計劃筆記與系統筆記。

## 先查世界

- A PRIOR-ART: 缺標準圖時,Playwright 會存一張新的並讓那次測試失敗,不當通過(https://argos-ci.com/blog/playwright-visual-regression-testing-ci )。採用「不當通過」;不採用「順手存一張」,因為這裡只有正確版准存。沿用舊結果的問題,Cargo 用輸入的指紋決定要不要重做(https://doc.rust-lang.org/nightly/nightly-rustc/cargo/core/compiler/fingerprint/mod.rs.html ),採用;不自動重做,只擋下,因為重跑要一個多小時,由人決定。
- B PRIOR-ART: Figma 開發模式的比較會列出被改圖層的屬性與前後值(https://help.figma.com/hc/en-us/articles/15023193382935 ),官方沒寫清楚列哪些屬性。採用「列屬性與前後值」;範圍用自己的:判定會用到什麼就比什麼。查過「design token diff」沒有找到可直接用的規則。
- C、D PRIOR-ART: 查過「ACM artifact evaluation、README exact commands」,搜尋沒有回傳可引用的頁面。做法是把每一步實際指令寫進 README。

## 機檢標記

機檢:exit-code 資源-sonnet#F2
機檢:test-gap 整合-sonnet#F9
機檢:atomic-write 資源-sonnet#F1
