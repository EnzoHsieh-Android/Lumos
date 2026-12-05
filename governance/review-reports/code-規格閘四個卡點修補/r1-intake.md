# code-規格閘四個卡點修補 代碼審 r1 收貨紀錄

preflight-4: ran

## 派審前

- `lumos lint-new --diff` 第一次 rc1:`_cmd_append_locked` 複雜度 11 > 10(實作時在 append 加了一個分支)。把 about_code 的寫入前檢查抽成 `_append_about_code_value`,提交 2431062dd 後 rc0、clean。
- 表態:`pitfalls --dispositions-template --carry` 是空的(本分支沒有適用的棧別檢核題),`code-loop dispositions` 記了 0 題。
- 首輪自己變異(複本在 /tmp/lumos-seat-work 底下):新判斷分支 18 個變異,先殺 13 個。存活的是 abs、outside、empty 三種理由沒有反向案例、兩支都找不到時沒驗「一次講完」(兩種寫法)、沒給 --responsibility 時重下指令有沒有多帶。補了 ③b、⑥b 與 ③ 的一個條件後,除 empty 外全殺;empty 碰不到(`cmd_new` 開頭 `code = [c for c in (code or []) if str(c).strip()]` 已濾掉空白值),只記不補。unreadable 要造讀不到的目錄,沒做變異。

## 收貨(2026-12-05)

八席全部交回後才存檔:正確性 2、邊界 1、資源 1、測試合約 3、通才 2、架構對齊 1、規格符合 2、資安 0,共 12 條,全是 minor,blocking 0 條。

- 審材:`r1-snapshot.patch`(merge-base 7e73b4fda → 2431062dd,排除審查卷證與治理帳,1086 行);分包 `r1-pack-code.patch`(330)、`r1-pack-test.patch`(219)、`r1-pack-notes.patch`(537)。規格符合與資安讀整份。`--reviewed` 一律填 `r1-snapshot.patch` 的指紋。
- 圖譜鏡頭:掛鉤附加段超時,各席回報沒附到固定席。編排者手跑同一範圍的鏡頭,固定席八篇(lumos-cli-read、pitfalls-code-loop、guard-kill、測試假綠形態、bound-tests-gate、loop-convergence-recording、lumos-cli-lifecycle、design-loop)續談正確性席補答,全部判不影響,補答併在它的報告末段。其他七席沒補答,這是本輪的已知缺口。
- 掛鉤附加段開頭的「表態記錄」是會談所在分支的(不是本分支),派工詞已寫明忽略。
- 格式退回:六席總結行寫成 `max severity: …`、資源席一句「沒有 blocker 或 major」、測試合約席引句用反引號,`report-normalize` 判轉不了,退回各席只改那幾處重交。測試合約那份另用 `report-normalize --write` 搬了一處總結行。存檔取自各席逐字稿最後一則回覆,不從完成通知抄。
- quote-check 全數錨定(資安席零發現、沒有引句)。refcheck 的 missing 都是席位提到 `governance/residual-index.json`(本 repo 沒有這支檔,是派工詞裡提到它),不是佐證錯誤。seat-check 只觀測到筆記包沒被每席提到(程式席本來就沒派筆記包)。
- 收貨時 `git status` 與 `reflog -5`:repo 沒被席位動過。

## 機械重現

| 條目 | 重現 | 結果 |
|---|---|---|
| C1、G1 | `lumos new system Q --code nope.py --plan Projects/x` → 「擋下:--plan/--systems 只有建驗證紀錄(verification)時才能用,其他類型請拿掉」;system 帶 --plan/--systems 根本走不到 --code 檢查,重下指令沒有可丟的旗標 | MISS,不成立 |
| E1 | 測試 ⑤c:`--responsibility=-負責…` 加一支找不到,照貼重下指令重跑 → 修前「argument --responsibility: expected one argument」 | HIT |
| C2、R1、T3④ | 測試 ⑤d:`--code app/src/Fee.kt --code src` → 修前只印目錄那條、沒印 Fee.kt 也沒印說明 | HIT |
| T1 | 席位改壞:提示改印 stdout,舊測試合併兩串流照綠;修後把三處提示改到 stdout 的變異各自紅 | HIT |
| A1、G2 | `import shlex as _shlex` 自組引號,專案已有 `_sh_quote` | HIT |
| T2 | 筆記包沒有 Systems/每輪修補差異派工 的改動,Issue 卻寫說明在那篇 | HIT |
| X1、T3①–③ | Systems/lumos-cli-write 新 WHY 沒提 empty、unreadable 與 `_about_code_path_kind` | HIT |
| X2 | 新註解含 EN DASH;同檔既有 122 筆,lint-new 判 clean | HIT(樣式) |

## 修補因果(regression)

第一輪,沒有前一輪修補,不判。

## 根因分組與處置(10 條全折;C1、G1 機械重現不成立記 refuted)

| 組 | 條目 | 折法 |
|---|---|---|
| 重下指令照貼跑不起來 | E1 | 值一律寫成 `--旗標=值`(--code、--responsibility) |
| 引號第二種寫法 | A1、G2 | 改用既有 `_sh_quote` |
| 一次講完遇混合理由失效 | C2、R1、T3 | 每支 --code 的理由先收齊一次印完,有找不到的再接說明與重下指令(重下指令只拿掉找不到的,其他理由的照留);抽成 `_cmd_new_code_blocked` |
| 測試合併兩串流 | T1 | new 與 append 的說明、重下指令改斷言在 stderr |
| 筆記沒照實記偏差 | X1、T2、T3 | lumos-cli-write WHY 補本體函式、多出的理由代碼、收齊再印、`--旗標=值`;Systems/每輪修補差異派工(templates.md 的家)補一行 WHY |
| 樣式 | X2 | 註解的「S1–S3」改成「S1 到 S3」 |

先列出處:重下指令只有 `cmd_new` 一處組;`_about_code_path` 帶 `with_kind=True` 的呼叫端兩處(new、append),append 一次只收一個值,沒有混合理由;說明印到哪個串流三處(new 說明、new 重下指令、append 說明)都改斷言;筆記說法出處:Systems/lumos-cli-write WHY、Issues/先寫規格時建不了管將新增檔的系統節點(修法段)、Issues/規格閘先紅證據的補跑說明太繞(修法段)、Systems/design-loop WHY、Systems/每輪修補差異派工。

## 先查世界

PRIOR-ART:argparse 選項值開頭是 `-` 會被當成另一個選項,是已知行為(Python bug tracker issue9334,2010 起);討論串裡的繞法是把值用 `=` 接在選項後面(`--opt=-x`),另一個是 `--` 分隔(只適用位置參數)。採 `=` 寫法:重下指令的每個帶值旗標都這樣寫。來源 https://bugs.python.org/issue9334 、 https://www.python.org/pipermail/python-bugs-list/2018-January/356961.html
PRIOR-ART:印給人照貼的指令,官方做法是逐項 `shlex.quote` 或整串 `shlex.join`(文件寫明只保證 POSIX shell)。專案已有 `_sh_quote` 包 `shlex.quote`,改叫它、不另寫一套。來源 https://docs.python.org/3/library/shlex.html
PRIOR-ART:收齊全部錯誤一次報,是編譯器與 argparse 以外的驗證器常見做法;這裡沒有外部格式要照,不另查。

## 修補結果

- 先紅:⑤c(`-` 開頭的 responsibility 照貼重跑)與 ⑤d(找不到混目錄)修前紅,修後綠;原始輸出見 `r1-repro.txt`。
- 修補行的變異 10 個:`--responsibility` 分開寫、`--code` 分開寫、非找不到提早回、拿掉「沒有找不到就不接」、拿掉只限系統節點、new 說明印 stdout、重下指令印 stdout、append 說明印 stdout、只印第一條理由、重下指令不拿掉找不到的。第一次 9 殺 1 存活(`--code` 分開寫:只有檔名開頭是 `-` 才會出事),補 ⑤e(存在的 `-dash.py`)後 10 個全殺。
- 子集結果見下一節。
- 修補改到 `scripts/test_lumos.py`(t_sgfix_new_code_missing_teaches_order 改 ②③⑤、加 ⑤b–⑤e;t_sgfix_append_code_missing_teaches_order 改 ②;一行註解的破折號),要使用者簽名。

## 修後子集(TMPDIR 在 /tmp/lumos-seat-work 底下)

sgfix 38、about_code 109、new_system 13、nodehome 729、restore_sop 12、spec_gate_record_keeps_platform 14、spec_gate_low 14、lint_about_code 5,全部 0 failed。
