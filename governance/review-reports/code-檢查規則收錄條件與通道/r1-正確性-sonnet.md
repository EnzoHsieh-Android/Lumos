severity: major

## F1 漏寫「/」的審查出處(`code-abc#F1`)被默默當成自由文字,rc 0

severity: major

blocking: 是

引句:「if not sep or head in ("", ".", ".."):」

依據: rule:Projects/檢查規則收錄條件與通道_計劃#S5

規格範圍 2 寫明:出處以 `/` 切開的第一段以 `code-` 開頭就當審查出處,寫法不對要 rc 2,「不默默當成自由文字」。`code-abc#F1` 沒有 `/`,第一段就是整串、也是 `code-` 開頭,程式卻因為 `not sep` 判成自由文字。全形斜線 `code-abc／r1／…` 也一樣。位置是 `scripts/lumos` 的 `_fr_ref_is_review`。

後果有兩個:

- **`--skip` 打錯字**:印「✓ 記下不收」、rc 0,但 `pending` 照樣列那一條。
- **`note`**:先回「要帶 --from」,照著補上就記成功。同一條發現因此算成 2 個來源,直接變成候選。

依據: repro: 在夾具 repo 裡跑(第一筆是正確寫法,其後是漏寫的)
```
note coroutine --lang java --ref 'code-abc/r1/s-sonnet#F1' … --confirmed
✓ 登記了:java coroutine  出處 code-abc/r1/s-sonnet#F1
note coroutine --lang java --ref 'code-abc#F1' …
擋下:不是審查發現的出處要帶 --from 糾正|上線|CI(從哪裡知道的)   rc=2
note coroutine --lang java --from 糾正 --ref 'code-abc#F1' …
✓ 登記了:java coroutine  出處 code-abc#F1
candidates --lang java
  java coroutine(協程紀律):登記 2 筆、來源 2 個,符合:2 個不同來源
```
`--skip 喜好 --ref 'code-abc#F1'` 同樣回「✓ 記下不收」、rc=0。

建議:用 `s.partition("/")[0]` 判 `code-` 開頭,不要求一定有 `sep`;全形 `／` 也先換成半形。

## F2 `candidates --also` 印的接受指令沒帶 `--also`,照做必被擋

severity: major

blocking: 是

引句:「_fr_out("    lumos finding-rules decide <類別> --lang <語言> --accept --layer <層> --rule <規則> --test <測試> --trial-on <專案> "」

依據: repro: 兩個專案各記一筆 kotlin coroutine,跑 `candidates --lang kotlin --also <r2>`,再照印出的 `decide … --accept` 填滿參數執行

```
  kotlin coroutine(協程紀律):登記 2 筆、來源 2 個,符合:2 個不同來源
接下來(…):
    lumos finding-rules decide <類別> --lang <語言> --accept --layer <層> …(沒有 --also)
== 照著填
擋下:kotlin 的 coroutine 還不符合候選條件(2 個以上來源、…);看目前狀態:lumos finding-rules candidates --all
rc=2
```
靠跨專案合計才成立的候選,照提示永遠接不了。錯誤訊息叫人看的 `candidates --all` 也沒帶 `--also`,看到的是「還沒到條件」。

建議:`pool["also"]` 非空時,兩處指令都把 `--also <路徑>`(經 `_sh_quote`)帶上。`decide` 的「不符合」訊息也要提到 `--also`。

## F3 舊報告標題裡的長空白讓等級正則平方級變慢

severity: minor

blocking: 否

引句:「_FR_LV_AFTER_RE = re.compile(r"[\s*★]*(?:[\[(（【]\s*" + _FR_LV_IN」

依據: repro: 對單一標題行計時呼叫 `_fr_split_heading_level`

```
spaces-in-title 5008 0.452
after-dash-spaces 5008 2.525
spaces-in-title 20008 7.187
after-dash-spaces 20008 40.034
```
長度變 4 倍,時間變 16 倍。成因是 `\s*[*★]*\s*` 這類相鄰可空重複,加上 `_FR_LV_END_RE.search` 以 `\s*` 開頭。一行 2 萬個空白的標題,就能讓 `stats`、`pending` 和 `code-loop pass` 後的提醒卡幾十秒;提醒外層的 `try` 擋不了卡住。真實報告很少出現這種行。

建議:比對前把連續空白併成一個,或把 `\s*[*★]*\s*` 改成 `[\s*★]*`。

## F4 只差縮排的壞例與好例,候選清單印出兩行一模一樣

severity: minor

blocking: 否

引句:「return "".join(a[i:i + 1]).strip(), "".join(b[i:i + 1]).strip()」

依據: repro: `note zz-indent --lang python --bad $'def f():\n    a()\n    b()' --good $'def f():\n    a()\nb()' --named`,再 `candidates --lang python`

```
      壞例:b()
      好例:b()
```
S3 明講只差縮排要收,但顯示時把縮排去掉了,看的人分不出差在哪。建議改用 `rstrip()`,保留行首縮排。

## F5 帶 `--lang` 時,`unread_reports` 固定是 0,其實沒讀報告

severity: minor

blocking: 否

引句:「cov, cands, accepted, rejected = {}, [], [], []」

依據: repro: 迴圈裡放一份讀不出的報告,比較兩種 `candidates --json`

```
不帶 --lang:  "unread_reports": 1
--lang kotlin: "unread_reports": 0
```
文字輸出也不印那一行提示。建議帶 `--lang` 時給 `null` 或省略這個欄位,或照樣算出實際份數。

## F6 報告全部讀不出時,`pending` 仍印「都標過了」

severity: minor

blocking: 否

引句:「_fr_out("讀得到的折入發現都標過了。")」

依據: repro: 迴圈裡只有一份讀不出的報告,跑 `pending --loop code-raw`

```
有 1 份報告沒讀(共 1 份),裡面的發現沒列在下面;原因看 lumos finding-rules stats
讀得到的折入發現都標過了。
```
實際上一條都沒讀到。建議 `unread == reports` 時改印「一份都讀不出,沒法判斷」。

## F7 同一份報告編號重複時,照錯誤訊息做,`pending` 那兩條永遠清不掉

severity: minor

blocking: 否

引句:「return None, f"{s} 對到 {len(hit)} 條:同一份報告裡編號重複,分不出是哪一條;請改用一句話描述出處並帶 --from"」

依據: repro: 報告裡有 `## s2 f1 甲` 與 `## s2 f2 乙`(兩條的編號都抽成 `s2`)

```
  code-dup/r1/s2#s2  major  f1 甲
  code-dup/r1/s2#s2  major  f2 乙
擋下:code-dup/r1/s2#s2 對到 2 條:…請改用一句話描述出處並帶 --from
```
`note --skip` 走同一個查法,也被擋。改用自由文字出處記下後,`pending` 只認審查出處,所以照樣列出。現有卷證有 11 組重複的出處。

建議:讓 `--skip` 對重複編號放行(撤掉該出處即可),或讓 `pending` 註明這幾條無法標記。

## F8 舊報告自帶檔級宣告時,被多算成 1 行「沒抽到」

severity: minor

blocking: 否

引句:「return out, max(0, len(sev) - 1 - covered), any(lv != "clean" for _n, lv in sev)」

依據: repro: 報告內容是 `# 報告`、`severity: major`、`## F1 甲`、`severity: major`,呼叫 `_fr_findings`

```
{'reports': 1, 'legacy': 1, 'missed': 1, 'truncated': 0, 'unread': {}}
```
轉換時又在檔首插了一行檔級宣告。`len(sev) - 1` 只扣掉插入的那行,作者原本的檔級宣告就被算成漏抽。`stats` 的「沒抽到 N 行」因此虛高。

## 圖譜筆記判定與 S1–S15 對照

**固定席筆記**:這次沒有附(鏡頭計算超時),沒有節點可逐條判。角色卡也沒有附,略過。

**S1–S15**(只看程式碼這一包):

| 條款 | 結論 |
|---|---|
| S1、S2 | 讀碼對得上;附帶 F3、F8 |
| S3、S4 | 對得上;顯示問題見 F4 |
| S5 | 漏寫 `#` 以外的另一種漏寫(漏了 `/`)沒擋,見 F1;`r1/席#F1` 這種漏迴圈的寫法照規格算自由文字 |
| S6、S7、S8 | 對得上;邊界見 F1、F6、F7 |
| S9 | 對得上;`--lang` 的 JSON 欄位見 F5 |
| S10 | 合計本身可用 |
| S11 | 判定可用,但跨專案時印出的指令走不通,見 F2 |
| S12 | 讀碼對得上 |
| S13 | 沒有另跑兩語言的完整三關夾具 |
| S14 | 屬文件與測試那一包,沒審 |
| S15 | 在本 repo 跑 `candidates`,類別表候選仍是 18 類;沒有逐類比對改版前後的集合 |

**新舊版抽取比對**(本 repo 卷證):
- 發現從 12029 條增到 14269 條。
- 舊版讀得到的報告,沒有一份變成沒讀。
- 有 24 筆的(編號、標題)對不上舊版,抽看是 `T1-1` 編號與新分隔符造成的改名。
- 「對不到的標記」新舊版都是 0。

**舊程式讀新帳**:登記、不收、語言決策三種列都沒有 `decision` 欄,照讀碼舊版會跳過。

**沒做的事**:沒有跑測試總檔。實驗都在臨時目錄,收工已刪掉自己那一層;repo 只讀不寫。
===報告結束===
