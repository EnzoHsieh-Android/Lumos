severity: major

# 設計審 r3 整合席(三個月後接手者視角):CSharp檢查閘真的擋

我查證的對象是 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos` 與 `scripts/hooks/pre-push`。我整份讀完 spec,只問一件事:照字面實作會在哪裡撞牆。

**計劃牽連的節點:**
- `Systems/pitfalls-code-loop`:不影響。擋下與放行的判定骨架(`_codeloop_lint_new_step` 只認 `blocked`)沒被改,只多寫兩種不擋的帳事件。
- `Systems/pitfalls-lint-adapter`:不影響。新路徑另開一支宣告檔,舊宣告走原路。
- `Systems/lint-declaration-health`:不影響行為,但有措辭落差,見 finding 3。
- `Systems/linter精選目錄`:不影響。這次只改它的敘述。

## finding 1:只刪檔的推送不會跑整專案建置,卻會放行
severity: major
blocking: 是。照字面實作會做出一道對「刪除造成別檔編不過」放行的閘,而這正是整專案建置要抓的類型。

- spec 段落:範圍 2
- 引句:「一條整專案命令只在要掃的檔裡有它那個副檔名時才跑。」
- 具體輸入:一次提交只刪除 `Lib/Helper.cs`,而沒改到的 `App/Bar.cs` 還在用它。
- 具體結果:閘回 `no-files`(推送放行),不跑任何建置,`App/Bar.cs` 的編譯錯誤進不了閘。
- 佐證:file: `scripts/lumos:46703`。`_lint_new_changed_files` 對 `D` 狀態明寫「刪除的檔不收」。
- 佐證:file: `scripts/lumos:47245`。`pairs` 全空就直接 `no-files` 早退。
- 與〈不做〉的關係:〈不做〉只列了「只改專案檔或規則設定檔」這一類,沒提純刪除。但 spec 自己加了「連帶的編譯錯誤」,等於承認改動會讓沒改的檔編不過,純刪除是同一族。
- ⚠ 若作者決定接受這個缺口,至少要寫進〈不做〉,並補一條 REVISIT。

## finding 2:不加整專案命令時,「沒檢查到」的放行小結看不出原因
severity: minor
blocking: 否

- spec 段落:範圍 3 與範圍 9
- 引句:「`_unseen_lint_seen` 把整專案宣告檔有命令的副檔名也算成新增告警閘看得懂的」
- 問題:spec 說放行時「沿用第 0 層的提醒那一行,不另加行」。但有宣告的 `.cs` 不會被第 0 層的「沒看的檔」算進去(範圍 9 就是要這樣)。
- 實際會印的是 `_cl_say_lint_ok` 的 `not-checked` 那行。
- 佐證:file: `scripts/lumos:87979-88001`。這行只印 bits,沒有 `reason`,也沒有 `uncovered` 的數量。
- 具體結果:`uncovered` 造成的 `not-checked` 會印成「提醒:新增告警閘:★這次改動沒有被檢查★(跑了 1 條檢查命令)」。又說沒檢查、又說跑了命令,看不到哪幾支檔、為什麼。
- 修法:要嘛在這個函式的 bits 加 `uncovered` 條數,要嘛把 spec 那句改成指向這個函式。

## finding 3:兩支宣告檔的問題併成一份後,標頭仍寫死 `.lumos/lint.json`
severity: minor
blocking: 否

- spec 段落:範圍 1、範圍 7
- 引句:「`lint-check` 與健檢宣告那一段:兩支宣告檔都讀、問題併成一份」
- 佐證:file: `scripts/lumos:45629`、`scripts/lumos:45653`、`scripts/lumos:45661`。lint-check 的三處標頭都寫死 `.lumos/lint.json`。
- 佐證:file: `scripts/lumos:4216` 與 `scripts/lumos:4228`。健檢的 parse-error 與問題標頭同樣寫死。
- 具體結果:`lint-project.json` 壞掉時,輸出寫「.lumos/lint.json 不是合法 JSON」或「…有 1 個問題 [project:cs]」,接手的人會去改錯檔。
- 具體結果:只有整專案宣告的專案,綠勾也寫「.lumos/lint.json 宣告健康」。
- 範圍 7 列的「既有四處文字」沒包含這些標頭。

## finding 4:文件同步清單的落點對不上
severity: minor
blocking: 否

- spec 段落:範圍 10
- 引句:「`docs/指令參考.md` 的新增告警段。」
- 佐證:`docs/指令參考.md` 與 `docs/command-reference.md` 的 `lint-new` 出現次數都是 0。
- 佐證:`docs/指令參考.md` 只有 140 行的 `lint-waive` 與 175 行 `lint_new.gate` 那一列,沒有「新增告警段」。
- 佐證:`docs/command-reference.md`(英文版)有對應的 140 行與 175 行。`scripts/test_lumos.py:82379` 與 `scripts/test_lumos.py:107518` 顯示兩份是成對維護的,spec 只列中文那份。
- 引句:「指令速查的 `lint-check` 那列、代碼審與推送手冊提到新增告警閘的那段補整專案宣告檔」
- 佐證:「rc3 是沒檢查到——先裝好工具」那句實際在 `skills/lumos-code-loop/SKILL.md:30`,不在 `commands/06-代碼審與推送.md`(該檔 grep 不到「先裝好工具」)。
- 後果:S11 的 manual grep 只查「代碼審與推送手冊含 uncovered」,會放過 `skills/lumos-code-loop/SKILL.md` 那句舊話。

## finding 5:第二個終止訊號用預設 `force_rc=2`,掛鉤會當成放行
severity: minor
blocking: 否

- spec 段落:範圍 2 中斷那條
- 引句:「第一個 SIGTERM、SIGHUP、Ctrl-C 轉成 `KeyboardInterrupt`,第二個強制結束。」
- 佐證:file: `scripts/lumos:80191`。第二個訊號走 `os._exit(st.force_rc)`,預設 `force_rc=2`。
- 佐證:`scripts/hooks/pre-push:716-718`。`code-loop check` 回 rc 2(不是 1,也不到 128)時走 fail-open。
- 具體結果:只有第一個訊號會變成 130 並停下。直接對 python 子程序連送兩次 SIGTERM,rc 是 2,推送放行。
- ⚠ 掛鉤自己對 INT 與 TERM 有 trap(`scripts/hooks/pre-push:363-364`),多數終端操作打不到這條路,所以我只列 minor。
- 修法:呼叫 `_situation_rule_signals` 時帶 `force_rc=130`。

## finding 6:RETIRE-IF 的分母在治理帳裡數不出來
severity: minor
blocking: 否

- spec 段落:RETIRE-IF
- 引句:「占同期整專案命令事件(含 `uncovered`、`suppressed-new` 與擋下)的多數」
- 佐證:file: `scripts/lumos:87885-87887` 的 `_cl_say_lint_block` 與 `scripts/hooks/pre-push:644-646` 的 `pp_record_block code-loop`。擋下事件只記泛用的 code-loop 理由,不帶「這次擋下是整專案命令造成的」標記。
- 後果:「擋下」這一項無法歸因。
- 修法:要嘛給擋下事件加標記,要嘛把分母改成只數 `events` 能辨認的兩種。

## finding 7:「只改專案檔」那條的現況描述不準
severity: minor
blocking: 否

- spec 段落:〈不做〉
- 引句:「只改專案檔、`Directory.Build.props` 或規則設定檔、沒改任何 `.cs` 的推送」
- 佐證:file: `scripts/lumos:46508-46510`。`.csproj` 是依賴宣告檔,會進 `pairs`。
- 實際結果:走到 `no-files`,但原因字串是「這次改動的副檔名沒有對應的檢查工具宣告」,不是「沒有要掃的檔」。結果同樣放行,只有文字不同。

## finding 8:輸出接線有幾處沒點名函式、也沒有條款釘住
severity: minor
blocking: 否

- spec 段落:範圍 4、範圍 3
- 引句:「新增告警閘(檔案命令與整專案命令都一樣):已抑制的不進新增告警的比對;另外把兩邊已抑制的用同一套指紋比一次」
- 問題:範圍 3 逐支點名了函式,範圍 4 的 `suppressed_new` 輸出(`lint-new` 文字、放行小結、擋下訊息)沒點名。
- 問題:`--json` 兩個新欄位、擋下理由「另有 N 支檔沒被檢查」(`_lint_new_block_bits`)在 S1 到 S13 都沒有斷言。`t_stop_lint_hook` 只比對鍵集合,不比對 `--diff` 路徑的值。
- 後果:這幾處照字面實作也可能漏接,測試不會紅。

## 實務隱患逐類

- **守衛面(新舊版混用、舊宣告、舊帳):**
  - 舊工具忽略新檔。spec 已寫進〈不做〉,N3 提醒也補了。
  - `lint-project.json` 壞掉會讓整道閘自動放行,連 `.lumos/lint.json` 的檔案命令也不跑。這與依賴宣告的先例一致,spec 已明寫。
  - 已抑制的結果不再算告警,所有宣告的工具都受影響。spec 的守衛面有承認。
- **併發:** 無新增風險。每次呼叫各自建暫存資料夾與工作樹。
- **效能與資源:** spec 已涵蓋兩次整棵取出與建置,以及預算與清掃。我沒看到新的缺口。
- **回滾:** 回退節已列出無聲失效與殘骸清理的補救,我沒有新增。

## 逐節結論
- 白話、為什麼、實測、用詞:已讀,無 finding。
- 範圍 1、5、6、8:已讀,無 finding(範圍 1 與 7 的措辭落差見 finding 3)。
- 範圍 2:finding 1、finding 5。
- 範圍 3:finding 2、finding 8。
- 範圍 4:finding 8。
- 範圍 7、9:finding 3、finding 2。
- 範圍 10:finding 4。
- 〈不做〉:finding 7。
- 驗收條款與預期值表:finding 8。

我在 `/tmp/lumos-seat-work/CSharp檢查閘真的擋/整合-sonnet` 沒建過任何檔,清理指令已照派工詞字面跑過。

最嚴重 severity 是 major,blocking 共 1 條(finding 1)。
