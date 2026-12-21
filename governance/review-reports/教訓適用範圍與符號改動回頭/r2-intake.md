# r2 收貨紀錄

四席報告都從子代理逐字稿抽出存檔(沒抄完成通知:通知會把角括號轉成跳脫字)。收貨三道:report-normalize(邊界席用 --write 把縮排的等級行搬到行首,13 處,只動格式)、quote-check 四席全錨到、seat-check 四席都只提醒「差異檔沒提到」(觀測,不擋)。收貨時 `git status` 看過,席位沒動 repo。

編號:正確性席 C1–C11、邊界席 B1–B13、整合席 I1–I10(都照報告自己的編號)、架構席依出現順序 A1–A3(A1 命名回傳形狀、A2 大括號宣告判法是第二套、A3 Python 語法樹快取)。架構席另標兩項 ⚠(條件鍵分表與一行一條件、符號切法的落點),報告自己說不算發現;前者維持 r1 的處置(計劃〈審計修正紀錄〉第④點寫了不分表會漏),後者因 A2 改借既有層級判法,本案只借不搬,選擇點那邊的程式不動,落點不變。

共 37 條,major 15 條(C1–C6、B1–B6、I1、I2、A2)。

## 先查世界

- A 組(大括號宣告判法,第二次被打穿、本輪有 major):PRIOR-ART:Git 判函式名的 Kotlin、C# 規則是行首宣告樣式(https://lore.kernel.org/git/7214a40b-c067-0465-28da-fb303591d876@kdbg.org/t/ 、https://www.kernel.org/pub/scm/git/git.git/log/userdiff.c );ctags 用所在範圍加結尾行標成員(https://docs.ctags.io/en/latest/output-tags.html );專案既有 `_kt_sit_levels`、`_KT_SIT_DECL_RE`、`_CS_DECL_RE` 已實作「頂層與類別層的行首宣告」→ borrow,自創的敘述邊界規則列為排除。
  方向:要換 — 從「名稱往前看到敘述邊界」換成「只認頂層與類別層的行首宣告、本體收到下一個同層宣告」;依據上面兩個外部來源與專案既有做法。這是本案自己的切法換形狀,沒有推翻主人或編排者的裁定,照授權自己走。
- B 組(讀檔口徑與大檔):PRIOR-ART:既有 `_drift_gone_text` 用 utf-8-sig 嚴格解、`_drift_py_names` 接四類解析錯誤、m1 路徑有大檔上限 → borrow 口徑,上限另開常數。
- C 組(推送、掃描、表態接線):PRIOR-ART:既有 `_DRIFT_KINDS` 單一來源、`_drift_probe_scan` 的 kind 參數、`gone_why` 回原因的慣例 → borrow。
- D 組(記憶清掃字表與欄位):PRIOR-ART:既有 `_scannable` 剝文字區塊、`t_r5path_hooks_verbatim` 用語法樹比函式原始碼 → borrow。
- E 組(文件散落清單):PRIOR-ART:既有設定表與指令說明的寫法 → 照列。
- F 組(Python 縮排與命名):PRIOR-ART:既有 `gone_why`/`unread_for` 命名 → 照改。

## 逐條處置(全部折入,沒有駁回)

| 組 | 根因 | 發現 | 折到計劃哪裡 |
|---|---|---|---|
| A | 大括號宣告判法自創、兩輪被打穿 | C1、C5、C6、C9、B1、B2、B3、B4、B5、B10、B13、A2 | 〈做法〉4 Kotlin/Java/C# 整段改寫(層級判法、行首宣告、名稱取法、本體上界、逐行正規化、C# 預處理行、`[]` 平衡);PRIOR-ART;S8–S10 加列 |
| B | 讀檔上限、BOM、解析錯誤、行切法、記憶體 | C4、C8、C11、B6、B7、B8 | 〈做法〉4 讀檔與 Python;〈誠實界線〉 |
| C | 推送、掃描、表態沒接進既有列舉點 | C2、C3、C7、I1、I2 | 〈範圍〉7、〈不做〉、〈做法〉5(鍵表預設、bad、種類總表、scan 分流、準備失敗);S6、S11、S12 加列 |
| D | 記憶清掃字表誤中、type 判法、守衛只比常數、節點負責範圍 | C10、B11、B12、I5、I6 | 〈範圍〉2、4,〈做法〉1、3;S3、S4 加列 |
| E | 文件與流程散落 | I3、I4、I7、I8、I9、I10 | 〈範圍〉4、9,〈做法〉2 接線點,〈實務隱患〉簽章,RETIRE-IF 改用 scan 數、REVISIT 改 2027-03-15 |
| F | Python 縮排、語法樹快取、命名 | B9、A1、A3 | 〈做法〉4 Python、〈做法〉5 判定、〈做法〉6、〈誠實界線〉 |

refuted:none。accepted:none。
