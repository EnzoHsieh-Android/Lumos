severity: minor

審查說明:我把選擇點那批(`cdd0f361d`)的 `_choice_trx_read`、`_TrxStream`、`_choice_cs_no_result`、`_choice_cs_bound_hit`、`_test_ref_method` 原樣抄到臨時目錄,照八列判定表寫了一支判定函式。再用 w17 的 .trx 版型合成輸入,在 python3.14 上實跑(沒 import repo、沒跑 dotnet)。實跑目錄用完已刪。

## 八列逐列實跑

| 列 | 輸入 | 結果 |
|---|---|---|
| 1 | 配套不在,或語言表沒有 C# 那列 | `no-reader` |
| 2 | 綁的 `M5` 有 Passed 加 Failed;另造 outcome 屬性缺、或寫成小寫 `passed` | 都判紅 `failed` |
| 3 | `M5` 一筆 Passed;另一份 Passed 加 NotExecuted | 都判綠 |
| 4 | 單檔 9MB;合計超過 64MB;巢狀超過 64 層(另有可讀檔但沒有綁的那支) | `over-limit` |
| 5 | 空夾;半份檔(截掉結尾);0 位元組;DTD;非 UTF-8 位元組;含 `\x1b`;副檔名是 `.TRX` 或 `.xml` | 全部 `no-trx` |
| 6 | 別支 Passed;整份零筆;一份零筆加一份半份檔(`files=1`) | `no-match` |
| 7 | 全 NotExecuted;類別 A 的 `M5` Passed 加類別 B 的 `M5` NotExecuted | `not-executed` |
| 8 | 對 20 萬組隨機的(rows、outcome、limits、files、綁定名)用判定函式跑 | `unclassified` 一次都沒出現 |

- 第 8 列不是只在樣本裡走不到,是在 `_choice_cs_no_result` 的語意下結構上走不到。
- 因此 S1 條款寫的「前七列都不中時 應 判沒證據、原因碼 `unclassified`」,測試只能靠替換函式(monkeypatch)硬造,造不出真實輸入。
- 這點計劃自己已承認走不到,所以我不另列 finding。
- BOM 的檔、帶 `encoding="utf-16"` 宣告的檔、放在子資料夾的 `.trx`,都正常解析。
- 把 w17 的 07-stackoverflow(兩份零筆、其中一份總結失敗)和 04(兩份零筆)的版型代入,與計劃寫的落點一致。
- 08-hang 和 06 這類結束碼非 0 的樣本在進表之前就判紅,不進表。

## 語言表沒有 C# 那列是否 fail-closed

- 讀碼結論:fail-closed,不丟例外。
- 計劃走的路徑是:進迴圈前判一次,走 `no-reader`,不呼叫借來的任何函式。
- 就算呼叫,`_test_ref_method` 用 `_CHOICE_LANGS.get("csharp") or {}`,`_choice_run_row` 走 `.values()`,列不在都不會 KeyError。
- 列被拿掉後 `_classify_test_refs` 退回舊切法,`+` 或中文的綁定會在真跑之前判懸空紅,同樣擋下、不放行。

## Findings

1. `_choice_trx_read` 遇到宣告未知編碼的 .trx 會丟 `LookupError`,與計劃的「壞檔當作沒有、不丟例外」不符
severity: minor
blocking: 否 — 觸發面窄(結果夾裡要混進宣告怪編碼的 .trx),只會讓閘崩潰、不會判綠。
引句:「壞檔、超限的當作沒有),解析結果在刪夾之前帶回」
- 重現:`<?xml version="1.0" encoding="foo-9"?><TestRun/>` 放進結果夾,python3.14 的 `ET.XMLParser().feed()` 丟 `LookupError`。
- `_choice_trx_read` 只接 `(OSError, ValueError, ParseError, RecursionError)`,接不住它。
- 對照:`encoding="shift_jis"` 和 `utf-32` 丟的是 ValueError,會被接住;`ebcdic-cp-us` 丟的是 ParseError,也接得住。
- 計劃不改借來的函式,`_one` 也沒寫包住它。
- 往外傳的路徑:`_run_bound_tests` 沒有 try;`_bound_tests_check`、`code-loop check` 的 2.5 道也沒有。
- 後果:`code-loop check` 整支以例外結束,不走「證不出 → blocked=True」那條。治理帳也不會有 `gate=bound-tests` 的帳。
- 這與 S7「不得 丟例外」衝突。
- 這是計劃自己列為已知缺口的「結果夾混進別的 .trx」的一種變形,但計劃只想到了「判綠」那個方向。

2. 根元素不是 `TestRun` 的合法 XML 也算「可解析的結果檔」,`no-match` 會給錯修法
severity: minor
blocking: 否 — 只是說明文字講錯方向,不會判綠。
引句:「`files` 是 0(結果夾裡一份可解析的結果檔都沒有)→ 沒證據,原因碼 `no-trx`」
- 重現:結果夾只有一個 `<html/>` 或別種 XML 命名成 `.trx`,`files=1`、`rows=[]`,落第 6 列 `no-match`。
- 說明會教人「核對綁定名」,真因其實是沒有 VSTest 結果檔。
- 計劃的 REVISIT(只認根元素為 VSTest 命名空間的 `TestRun`)只涵蓋「夾具剛好含綁的那支 Passed 而判綠」的方向,沒涵蓋這個誤導方向。

3. 〈落地順序〉引「〈到期重看〉第一行」已經對不上
severity: minor
blocking: 否 — 實作者查得到意思,只是引用位置過期。
引句:「落地照走,但〈到期重看〉第一行把 `no-trx` 當新測試平台訊號的計數要改成逐個人工確認」
- 這一版在〈到期重看〉最前面新插了「決定要不要讓修正關卡把綁定測試的事件寫回主工作目錄的帳」那條 REVISIT。
- 現在 `no-trx` 訊號計數那條是第二條,「第一行」指到的是另一件事。

4. S10 寫「`no-reader` 教 `lumos update`」,與計劃正文的兩句 `no-reader` 對不上
severity: minor
blocking: 否 — 條款字面與正文不一致,依條款寫測試會在語言表那句上紅。
引句:「`no-reader` 教 `lumos update`、`no-match` 教核對綁定名」
- 範圍 1 判定表第 1 列有兩句 `no-reader`:配套沒部署那句教 `lumos update`。
- 語言表沒有 C# 那句講的是「選擇點那批退掉時本篇要一起退」,不教 `lumos update`。
- S10 同時要求 `cs_reason_codes` 含 `no-reader` 時修法依原因碼分,沒分兩句。
- 照 S10 字面,語言表那句也得含 `lumos update`,正文不是這樣。

5. C# 綁定因懸空、偽證據、名字不合法而判紅時,`cs_items` 與 `reasons` 沒有原因碼
severity: minor
blocking: 否 — 只影響到期重看的樣本品質;實作者要自己補一個碼,補成什麼沒有定。
引句:「判紅的是 `failed`(判定表第 2 列,結果檔記綁的那支沒通過)、`timeout`(逾時)、`exit-code`(結束碼非 0)」
- 主線 `_run_bound_tests` 的 `plan` 對 `status != "real"` 直接組 `("red", …)` 兩元素,不跑指令也不進判定表。
- 這在 C# 綁定上很常見(懸空是最常見的紅),但計劃只列了三個紅碼。
- S5 條款也寫死「紅的原因碼是 `failed`、`timeout`、`exit-code`」。
- 這些紅該不該算「C# 判紅」進 `lang` 與 `cs_items`、用什麼碼,計劃沒寫。
- 若不進,同批 `cs_items` 會漏掉一種紅;若進了,RETIRE-IF 抽樣時人拿它重跑結果檔會一無所獲。

## 子一範圍
子一範圍:無。我在 `TEST_METHOD_RE`、`_cs_test_attr_pattern()` 上沒發現問題。

## 圖譜鏡頭
- `Systems/bound-tests-gate` 的 ★INVARIANT★(證不出跑過、懸空、紅都擋,沒 run_cmd 才不擋):設計不破壞它。
  - 新的紅(結束碼 0 但結果檔記 Failed)和新的沒證據(`no-reader`、`no-trx`、`no-match` 等)都走既有的 `red` 與 `unfilterable` 擋路徑。
  - 唯一例外是 finding 1:借來的函式丟例外時,閘是崩潰而不是 blocked,沒有帳。
- 實務隱患的排除理由判斷:
  - 金流:成立。
  - 對外送出:成立。
  - 不可逆:成立,刪的只有 `mkdtemp` 自建的夾與同前綴超過一天的夾,前提是前綴值不得是別的前綴開頭,計劃已寫。
- 其餘風險類:
  - 資安(外來 .trx):DTD 已被借來的函式拒收,未知編碼那點見 finding 1。
  - 資源:單檔 8MB、合計 64MB 的上限實跑有效。
  - 併發:沿用計劃已寫的取捨,我沒新增。

最嚴重 severity:minor;blocking 共 0 條。
