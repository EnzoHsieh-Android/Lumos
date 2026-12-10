# r2 收貨紀錄(code-CSharp測試屬性共用清單)

第二輪,審第一輪折入後的版本。編制同 r1:正確性與架構對齊兩席,全新、sonnet;外家未派,結論是「只有同一家模型審過」。

## 材料與修補鏡頭

- 完整改動:`r2-snapshot.patch`(sha256 86ddaf2d60ba9516630f28da27a5772a22f2267d39de73069c2f135a458cfa19,772 行),`7b82c331d..417d56aab`,排除卷證目錄與兩支帳檔。
- 修補差異:修前 `b7ad4689f`(r1 派工單 `base_commit`)→ 修後 `417d56aab`;完整兩版差異 `r2-repair.patch`,審閱版 `r2-repair-review.patch`(148 行,只含程式、測試、筆記與錨點),來源與只存檔不讀的清單見 `r2-repair-binding.json`。祖先關係 rc0,兩端之間只有一個提交。
- r1 fix-check:全部通過(168.7 秒;修正前 b7ad4689 → 修正後 417d56aa)。附帶提醒一條殺傷力配方(`Systems/canary-audit` 的 `259cf76bb8ae`)指著改過的檔,推送前重跑。
- 配對案例寫在派工詞(repair 一項、preserve 四項);兩席沒讀上輪席報告與收貨紀錄。
- 派工方式:派工訊息只放審查席標記與一句「先讀派工詞檔」,完整派工詞放在各席臨時目錄(`/tmp/lumos-seat-work/<迴圈>/<席>/派工詞.txt`),兩席交回時已自行刪除。
- 圖譜鏡頭:同 r1 手動附,修補只動同兩支檔與同一篇筆記。

## 收貨四道

- report-normalize:兩份都已是正規化格式。
- quote-check:兩份全數錨定。
- refcheck:正確性 ok 1、架構對齊 ok 7,missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免。

臨時目錄:兩席自刪各自那層,編排者確認迴圈目錄是空的、沒有程序開著,用字面路徑刪掉。

編號:C=正確性、A=架構對齊;本輪用 c2、a2,避開 r1 的 c1、a1。

## 判讀

- c2(minor):提示改寫只在自設正則被採用時發生,這個邊界、其他平台、多平台的 `{where}` 沒有測試守。席位兩個壞法(沒採用也改寫、`where` 寫死 `test`)測試照綠,編排者複本重現 HIT。歸因:不是行為退化,是修補新寫的分支少了測試。
- a2(minor):自設正則被採用後提示帶設定檔裡的平台鍵,推送閘 `_run_bound_tests` 印出前沒走 `_kill_esc`,doctor Check T 那邊有。編排者重現:平台鍵 `we\x1b[31mb`,推送閘訊息原樣帶 ESC,HIT。歸因:有證據的修復回歸(修前提示是內建常數、不含設定值)。
- 兩席都驗了 repair 與 preserve 1–4,修前修後兩版各跑;正確性席把五項全部跑完,架構對齊席跑了 repair 與 preserve 2–4,preserve 1 只讀碼。

## 先查世界

本輪沒有 major;repo 內查證(`_kill_esc` 是 repo 既有的跳脫函式,doctor 同一欄位已用它),沒有對外查。

## 處置

兩條 minor 全折,修前先寫測試看紅:
- c2:`t_bound_tests_cs_custom_regex_keeps_strings` 加⑥(沒採用維持內建)、⑦(kotlin 也改指自設正則)、⑧(多平台指到該平台位置)。這三條守的是已正確的行為,修前就綠;改用複本逐一改壞驗抓錯力。
- a2:推送閘印 `attr_hint` 前走 `_kill_esc`;加⑨,修前紅(訊息帶原樣 ESC)、修後綠。

改壞驗證(複本上跑 `-k t_bound_tests_cs_custom_regex_keeps_strings`,每次先清 `__pycache__`,跑完還原):

| 改壞 | 結果 |
|---|---|
| M1 沒採用分支也改寫提示 | ⑥紅 |
| M2 `{where}` 寫死 `test` | ⑧紅 |
| M3 拿掉提示改寫 | ⑤⑦⑧紅 |
| M4 推送閘不跳脫 | ⑨紅 |

4 殺 0 存活。暫存現場與複本已用字面路徑刪掉。改了 `scripts/test_lumos.py`,錨點已重簽(編排者依使用者「無人值守，你代簽」授權代簽(2026-12-07),待使用者複核)。相關子集:`-k bound_tests_cs` 71 過、`-k check_t` 30 過、`-k bound_tests` 227 過,全部 0 紅。

折入有程式改動,照規定派 r3 全新席審修正差異(standard 上限 3 輪,r3 是最後一輪)。
