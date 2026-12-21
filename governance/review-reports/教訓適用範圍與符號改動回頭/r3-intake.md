# r3 收貨紀錄

四席報告從子代理逐字稿抽出存檔。收貨三道:report-normalize 四份都已是正規化格式、quote-check 四席全錨到、`git status` 看過席位沒動 repo(正確性席回報自己的臨時目錄已照字面指令刪掉)。

編號:正確性席 C1–C7、邊界席 B1–B10、整合席 I1–I13(照報告編號)、架構席依出現順序 A1–A6(A1 漂移守衛直呼選擇點內部函式、A2 changed_why 形狀、A3 解碼另寫一套、A4 Java 標頭表放哪、A5 讀檔分快取、A6 借用方沒在被借函式的家留一句)。架構席的 ⚠(C#/Java 方法宣告行認法算不算第二套)交給同輪正確性與邊界席實跑的結果判:兩席實跑後點出的是邊角(同行標註、多行標註),不是形狀錯,照 B3、C2 折。

共 36 條,major 11 條(C1–C4、B1–B4、I1、I2、A1)。

## 先查世界

- 宣告判法這一族本輪第三次出現 major(C2、C3、C4、B2、B3、B4):PRIOR-ART:Git 的 Java 判函式名規則歷年補過限定名、陣列、泛型回傳型別、sealed 與 record(https://www.kernel.org/pub/scm/git/git.git/log/userdiff.c ;C# 規則補過方法與屬性比對,https://googlers.googlesource.com/jrn/git/+log/afbdbfae0b44efe470c6c7998822900c61f71e39/t/t4018 );ctags 的行首樣式加所在範圍(https://docs.ctags.io/en/latest/output-tags.html )。
  方向:對 — 本輪的洞都是同一個形狀裡的邊角(同行與多行標註、修飾詞、物件運算式、record 當識別字),Git 的規則也是這樣一條條補上去的;形狀不換,邊角逐條補並寫進條款,補不了的寫進〈誠實界線〉。
- 跨功能借用(A1、I2):PRIOR-ART:既有 `_strip_c_comments` 是全庫唯一剝註解入口;`_DRIFT_M1_DEFS_SCHEMA` 由 `t_drift_m1_defs_cache` 釘輸出 → borrow:剝註解走共用入口、標頭表自備、指紋釘值測試(S14)。
- 指令與接線(C1、B1、I1、B7、I3、C7、I5、I6、I7、C6):PRIOR-ART:`lumos drift ack --help`、`_DRIFT_EXPIRING_KINDS`、`_drift_fix_clean_err` → 照現有 CLI 改。
- 記憶 type 判法(B5、C5、I9):PRIOR-ART:既有 `_scannable` 只剝 `|`、`|-` → 改成記住所屬頂層鍵,不靠它。
- 文件(I4、I10、I11、I12、I13、A6):照列。

## 逐條處置

| 組 | 發現 | 折到計劃哪裡 |
|---|---|---|
| 指令旗標 | C1、B1、I1 | S12 條款與預期值表改 `--reason`、註明帳要提交 |
| 宣告名稱與宣告行 | C2、C3、C4、B2、B3、B4、B9、B10 | 〈做法〉4 步驟 1–4(行首可有空白的 `#`、自備標頭表、修飾詞建構子、一段標註可跨行、先拿掉標註再取名、泛型與元組回傳);S8–S10 加列;enum 常數寫進〈誠實界線〉 |
| 跨功能借用 | A1、A3、A4、A6、I2、I8 | 〈做法〉4 讀檔重用 `_drift_gone_text` 加上限參數、剝註解走共用入口、標頭表自備並排放、在被借函式的家留一行;新條款 S14 指紋釘值 |
| 掃描、表態、fix 接線 | C6、C7、B7、B8、I3、I5、I6、I7 | 〈做法〉5(`@` 切法、30 天失效、scan 兩次呼叫怎麼切、說明措辭、不進 born、第四個出口)、〈做法〉6(unchecked 帳);S13 加列 |
| 記憶 type 判法 | B5、C5、I9 | 〈做法〉3;S4 加列 |
| 文件與回頭條件 | B6、I4、I10、I11、I12、I13 | 〈範圍〉4、9、PRIOR-ART、〈誠實界線〉跨行字串、REVISIT 主程式大小、hinted 帳多記路徑行號 |
| 放行 | A2 改成 dict 屬性(折);A5 | A5 放行:改成單一快取要動 when-gone 既有的「過大」標記語意,超出本案;分快取只多一個 dict,寫進〈做法〉4 |

accepted:A5(理由如上)。refuted:none。其餘全折。
