severity: major

我用 dotnet 9.0.117 在臨時 repo 實跑,修前取 de7bdb399,修後取工作樹的 `scripts/lumos`。主要發現是 F1:`=` 加進擋字元後,暫存區路徑含 `=` 時整個閘會自動放行。F2 到 F4 是 minor。

## F1 暫存區路徑含 `=` 時,整個閘從「照擋編譯告警」變成自動放行

severity: major
blocking: 是

引句:「_DOTNET_SARIF_BAD_CHARS = (",", ";", "%", "=")」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:70567`(轉接指令)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47577`(沒有報告就記 `env-unavailable`、`autopass=True`)

失敗場景:
- 閘的報告資料夾建在系統暫存區底下。`TMPDIR` 含 `=` 時,轉接指令在 `dotnet build` 之前就回 2,什麼都不建。
- 閘把這個狀況記成 `env-unavailable`,結束碼 3,自動放行。
- 這次改動新帶進的編譯告警因此完全沒被檢查。
- `.NET` 的 `-flp9` 在路徑含 `=` 時只會讓建置紀錄檔寫錯地方,編譯器報告照常產生。所以修前閘本來還能擋編譯告警。
- 計劃與手冊寫的是「整條會回『擋下』」。實際上 lint-new 退出碼 3、自動放行,沒有擋。

最小重現:建一個 `Lib/Foo.cs` 只加 `int f;`(CS0169)的分支,用 `TMPDIR="<某目錄>/tm=p"` 跑 `python3.14 <lumos> lint-new --diff <base>..HEAD`。

| 版本 | 結果 |
|---|---|
| 修前 | rc 1,blocked,列出 `Lib/Foo.cs:2 [CS0169]` |
| 修後 | rc 3,`env-unavailable`,輸出「擋下:--out-dir 的路徑含逗號、分號、百分號或等號…」,新增告警 0 條被列出 |
| 修後,預設 TMPDIR | rc 1,blocked(對照組) |

`TMPDIR` 含 `,`、`;` 時修前就是 `env-unavailable` 自動放行,沒有變化。這個放行類型原本就有,這次把 `=` 也併進來。

歸因:這次修補造成的回歸。`=` 原本只影響建置紀錄檔,現在連編譯器報告都一起丟掉。
建議:閘自己挑一個不含這些字元的暫存根,或只讓建置紀錄檔改寫到安全路徑,不要整條放行。

## F2 `--json` 輸出把 U+202E 原樣印出,文字模式卻有跳脫

severity: minor
blocking: 否

引句:「新增清單印出的檔名、規則代號、訊息 應 先把控制字元換成看得見的寫法」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:44961` 附近的輸出路徑

失敗場景:
- 建置前步驟印出 `…bad<ESC>[31mRED<ESC>]0;pwn<BEL> <U+202E>evil`。
- 文字模式畫面被轉成 `\u001b[31m…\u202e`,畫面沒有控制字元。
- `--json` 的 `new[].message` 與 `uncovered[].file` 裡 ESC 與 BEL 是合法 JSON 跳脫,U+202E 卻是原字元。
- 把 JSON 直接印到終端時,雙向覆寫字元會改變顯示順序。

重現與結果:同一個 repo 用兩版跑 `lint-new --json`,原樣 U+202E 修前有 1 個、修後有 2 個,多出來的是這次新擋下的那條 GEN001 訊息。

歸因:原有的漏查。`uncovered` 欄在修前就有,這次修補只讓同一條路徑多一條。只在人直接看 JSON 時才有影響,所以 minor。

## F3 建置紀錄行解析在長空白行上是二次方時間

severity: minor
blocking: 否

引句:「_DOTNET_BUILD_LINE_RE = re.compile(r"^(?P<origin>.*?)\s*:\s*(?:[A-Za-z][\w ]*\s)?error\s*(?P<code>[A-Za-z_][\w.]*)?\s*:\s*(?P<msg>.*)$")」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:70575`

失敗場景:
- 一行內夾 4 萬個連續空白的建置輸出,`_dotnet_build_log_line` 要花 2.78 秒。
- 同一行 2 萬個空白花 0.7 秒,5 千個花 0.04 秒。
- 這個正則在這次修補前後都一樣。作者的「十一萬行 0.57 秒」只測行數,沒測單行長度。

歸因:原有的漏查,不是這次回歸。輸入來自專案自己的建置輸出,所以 minor。

## F4 行首「數字>」被去掉,可能把只差在編號的兩條合成同一條

severity: minor
blocking: 否

引句:「ln = _DOTNET_BUILD_NODE_RE.sub("", ln.strip())」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:70620` 附近

失敗場景:
- 直接餵解析函式 `3> error: boom`、`5> error: boom`、`12:3> error: boom`,三行合成同一條(訊息 ` error: boom`),因為「同一份紀錄只收一條」。
- 去掉後的訊息保留前導空白(` error: boom`),跟沒有編號的 `error: boom` 在訊息上不完全相同。
- 我用真的 `Exec echo "3> error: boom" && echo "5> error: boom" && exit 1` 跑,MSBuild 紀錄行是 `EXEC : 3> error : boom` 與 `EXEC : 5> error : boom`,「數字>」不在行首,兩條保持分開。真實的 MSBuild 輸出沒有走到這條路徑,所以降為 minor。

歸因:這次修補造成,但現實觸發面很窄。

## 驗過沒問題的項目(修後、修前都跑過)

(a) 建置前步驟把 `<Error File=…>` 報在這次改到的檔上,error 沒有行號(`Error` 任務沒有行號參數):
- 檔在根目錄、在子資料夾 `Lib/sub/Foo.cs`、路徑含空白與中文 `Lib/子 資料夾/Deep 檔.cs`,三種都一樣。
  - 修後:rc 1 blocked,列出 `GEN001`,同時仍列「沒檢查:該檔」。
  - 修前:rc 3 `not-checked`,只說沒檢查到。這是宣稱修掉的繞過,確認修好。
- 檔同時改名並搬進含空白中文的子資料夾:修後 blocked,修前 not-checked。
- 放行:`lint-waive` 後再跑,放行指紋 `cd74197f56978960` 跨不同 TMPDIR(含空白、不含空白)都一樣,放行留得住。
  - 放行後狀態變 `not-checked`(rc 3),新增告警 0 條。沒有人能因為誤擋而推不出去。
- 改動前也有同一條 error(含改名後路徑對應):修後不算新增,不擋,仍列「沒檢查」,不說乾淨。

(b) `<Warning File=…>` 加 TreatWarningsAsErrors:
- 這個屬性只對編譯器生效,MSBuild 層的 warning 不進 error 紀錄,所以這個寫法下閘不擋。這跟計劃「warning 不收」一致。
- 宣告加 `-- -warnaserror` 時 warning 升為 error:兩版都擋下 GEN001。
- 只改檔案、加 TWAE 之下新出現的 CS0169:兩版都擋。

(c) 6 個專案平行建置,每個專案建置前步驟印不標準錯誤行並失敗,兩邊相同,連跑 3 次:
- 三種變體:`echo lib/x.txt error: bad && exit 1`、`echo error 5: bad && exit 1`、`echo Error CS9999: BIG && exit 1`。
- 修後三次都是 `not-checked`、新增 0 條、`uncovered` 同樣一支,完全穩定。
- 修前每次擋下不同專案、放行指紋每次不同:`P3`、`P2`、`P4` 輪流出現。確認原缺陷與修好。

(d) `echo "3> error: boom"` 兩條不同的「數字>」錯誤行:修後三次都穩定;修前每次擋下不同專案。見 F4。

(e) `--out-dir` 與暫存區路徑:
- 含空白的暫存區路徑:修前修後都能擋下(用 `tm p`、`tmq` 驗過)。
- 含 `;`、`,`:修前修後都是 `env-unavailable`,不變。
- 含 `=`:見 F1。

(f) 沒被涵蓋的檔上 error 訊息夾 ESC、`]0;` 與 BEL、U+202E、換行:
- 文字模式畫面 ESC 位元組 0 個、U+202E 0 個,全部變成 `\u001b`、`\u202e` 的可見寫法。
- 換行造出一條假 `forged.cs(1): error CS0000`,會落在「專案層級」且訊息帶專案檔前綴,不能偽裝成別支檔。
- `--json` 的 ESC 與 BEL 是 JSON 跳脫,U+202E 見 F2。
- 檔名含 ESC 與 U+202E 時,`uncovered` 兩種輸出都已跳脫。

## 沒驗到的範圍

- 沒跑 `python3.14 scripts/test_lumos.py -k t_cs_gate`。
- 沒對 `GEN001` 以外的規則代號做變異。
- 沒測 Windows 路徑。
- 沒測「改動前那一版本身有語法錯誤」這個已知限制。
- 沒對 `_dotnet_sarif_known` 的 `except Exception` 加壞形狀報告做實驗,只讀了程式。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/差異資安-sonnet` 已照派工詞的字面指令刪除,刪之前 `lsof` 確認沒有程序開著。
