severity: major

### F1 「重跑安裝後開關應還在」綁的考題沒有重跑安裝
severity: major
blocking: 是
依據: repro: 把合併腳本複製到實驗資料夾、加一行 `settings.pop("env", None)` 後對含開關的設定檔跑一次,再搜整個考題夾
```
改壞後 env = None
grep LUMOS_COMMAND_NOTES scripts/lumos_tests/*.py → 只有 test_command_notes.py:666(off = {...})
t_cmdpush_off_switch 函式本體含 merge|install|settings|_sync_global 的行數 → 0
```
引句:「[S23] 當開關設成 0,前後掛鉤應不印字、不存檔;重跑安裝後開關應還在。」

`t_cmdpush_off_switch` 只驗「設 0 就不印、不存檔」。〈預期值表〉寫的「在暫存家目錄重跑安裝、`env` 段逐字相同」完全沒做,其他考題也沒有任何一支在設定檔裡放 `env`。

合併腳本哪天重建整份設定、把 `env` 丟掉,考題會全綠。結果是使用者關掉的掛鉤在下次更新後自己打開,而這正是〈回退〉第 1 步。現在的行為是對的,缺的是守它的考題。

最小改法:在 S23 考題裡先寫入含 `env` 的 `settings.json`,跑兩次 `_sync_global_hooks`,斷言 `env` 逐字相同。

### F2 計劃說存檔不存指令文字與檔案內容,實際存了提交訊息、作者姓名與信箱
severity: minor
blocking: 否
依據: repro: 臨時專案以作者 `Zed <zed@example.invalid>` 提交 `SECRET-SUBJECT-123`,叫一次指令前掛鉤,讀存檔的 `log` 欄
```
log = [162, '000…000 2a31e79… Zed <zed@example.invalid> 1798604863 +0800\tcommit (initial): SECRET-SUBJECT-123']
```
引句:「只存路徑、指紋、時間、工作區,不存指令文字與檔案內容。」

`_changedfiles._log_mark` 把動作紀錄的最後一行整行存進 `~/.cache/lumos/command-notes/*.json`。〈實務隱患〉另寫「資安:存檔只有路徑、指紋、時間」,也不成立。Systems/指令改檔偵測沒提這件事。

最小改法:改存那一行的雜湊,找位置時逐行比雜湊;或把這兩句改成照實寫。

### F3 預期值表的「甲隔一小時才跑」沒有考題
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_command_notes.py:471`(`t_cmdpush_two_sessions` 整支沒有撥時鐘,也沒改時段檔時間)
引句:「另一題乙跑完後甲隔一小時才跑下一條」

未能重現(本席不開複本,沒辦法拿改壞的掛鉤跑考題),原本算 major,降一級。

具體改壞:把 `Book.others` 的 `st_mtime_ns >= since` 換成固定的「最近 10 分鐘」。S7 裡所有時段都只差幾秒,照理仍然全綠。實際上別人一小時前改的檔,會被寫成判不出並推給我。

唯一撥到一小時前的是 S11 成本考題,它驗的是「到期的時段檔不打開」,方向相反,接不住這個改壞。

最小改法:S7 加一題,乙跑完後用撥時鐘的方式讓甲隔一小時才跑。

### F4 預期值表另有兩列寫的跟考題做的不一樣
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_command_notes.py:1407`
引句:「500 支與 5,000 支都碰一下、等超過 1 秒後連跑兩條」

- **S11**:考題只跑 50 與 500 支,沒有 5,000。超過 200 支時 `_tree` 改走整棵列出,但 5,000 支的量級沒有考題驗過。
- **S28**:表寫「連跑只讀指令後 7 支都推出」(引句:「連跑只讀指令後 7 支都推出」)。`pause` 在停期間改 2 支時,只斷言 `set(more) <= set(sent(...))`,原本那五支恢復後有沒有推出沒驗。

最小改法:照表補上,或改表並記進〈跟計劃不同的地方〉。

### F5 「已經知道是舊版就直接逐支查」的參數沒人傳,跨工作區時旗標每區試一次
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/command-notes-hook.py:482`
引句:「五支的筆記都推出,旗標每條指令只試一次」

`notes_for_changed` 有參數 `old`,說明寫「已經知道 lumos 是舊版,直接一支一支查」,但唯一的呼叫端 `Run.ask` 從不傳它。

一條指令牽到兩個工作區時,舊版會被多試一次一次查多支的旗標,多開一個注定回 2 的程序。考題只考單一工作區,所以看不到。

最小改法:`Run` 記住 `old`,下一個工作區傳進去;或拿掉這個參數。

### F6 計劃說說明文件與 codex-harness 要寫四個限制等內容,兩處都沒寫齊
severity: minor
blocking: 否
依據: file: `skills/lumos-project-notes/commands/08-自動跑的.md:12`
引句:「[[Systems/codex-harness]] 寫清楚:改完才看到不是改之前、四種不推、四個限制」

- **codex-harness**:這次只加了註冊與重新信任兩行 WHY。改完才看到、四種不推、四個限制、判不出、Windows、怎麼關掉都沒有。
- **08-自動跑的.md**:四個限制只寫了「Codex 子代理」。另外三個沒寫:其他工具改的檔、壓成一筆合進來、沒寫時段的來源會被算成這條指令。
- **指路走不通**:那一列叫讀者「看 lumos 自己圖譜」,消費專案裡沒有那份圖譜。其中第三個限制直接關係到「把別人的改動算成自己的」。
- **少講一件事**:那一列寫「沒查成會講,下一條再試」,沒說試兩次沒成就不再試。

最小改法:08 那一列補三個限制與「只試兩次」;codex-harness 加一行 SEE 指到指令改檔偵測,或改計劃。

### F7 問題單那句「沒設定時當成 C# 專案」漏了多平台寫法
severity: minor
blocking: 否
依據: file: `scripts/lumos:8702`
引句:「沒設定時當成 C# 專案,只讀 C# 測試檔。」

這句在 repo 的問題單第 26 行,不在本次差異包裡。

`load_platforms` 只在沒有 `platforms` 鍵時才看 `test_profile`。用 `platforms` 寫法、某平台 profile 是 Python 的專案,最上層沒有 `test_profile`,Python 測試檔一樣會被讀。照這句去重現或判斷,會以為缺 Python 測試檔不影響。

其餘部分對得上:沒有 `platforms` 也沒有 `test_profile` 時,預設是 `csharp-xunit`。

最小改法:改成「`test_profile` 與 `platforms` 都沒設時」。

## 固定席筆記逐條判

- **lumos-cli-lifecycle(★INVARIANT★ re-inject 只動 sentinel 之間)**:不影響,差異沒碰 re-inject。新加的兩行 WHY 跟程式對得上。
- **改檔前推播**:有改到。冷卻分子代理、`NOTES_API`、先套防護、缺共用檔的行為四處,跟程式一致。
- **測試假綠形態(★INVARIANT★ 還原翻紅要有前置斷言)**:不破壞,新考題多處有 ★前置★ 與 ★對照★。覆蓋缺口見 F1、F3。
- **bound-tests-gate、guard-kill、lumos-cli-read(各有 ★INVARIANT★)**:不影響,`code-loop check`、`guard kill`、`search` 的路徑都沒動。
- **pitfalls-code-loop(★RISK★)、loop-convergence-recording、design-loop、canary-audit、judge-severity-gate**:不影響,審查迴圈的程式沒改。
- **測試執行器**:不影響,只多一支考題檔與既有考題的調整。
- **回合結束寫法檢查**:有改一行,符合 `_hookshared.py` 現況。
- **hook逾時預算**:新掛鉤 30 秒、內層照 0.7 算,跟共用複本一致。
- **lumos-deinit、slim-install、slim-get、slim-uninstall、授權與歸屬、節點範圍與索引守衛**:安裝清單加了兩支檔。合併腳本的呼叫端只找到安裝與反安裝兩條,安裝那條先複製再合併。
- **check-r-guard、check-t-sentinel、cochange-guard、lumos-refcheck、doctor-irreversible-hint、reversibility-governance-ledger、core-invariant-baseline、test-quality-handbook、arch-alignment-lens,以及列出的各份 Projects 筆記**:只列名,從改動範圍看不影響,沒有逐篇重讀。

## 看過判沒問題

- **r5 後的六處**:
  - 「只給別支匯入的檔」的守衛有好壞兩面樣本。修前修後比對只有 `_changedfiles.py` 不同,且是獨立提交。
  - 准許表列了逐字複本。
  - 整批逾時只算第一支失敗,程式與新舊版考題一致。
  - 暫停與恢復補推的程式路徑對得上,考題缺口見 F4。
  - 舊版什麼時候講明,符合 S29。
  - 開子程序只准兩種寫法,各種別名樣本都有。
- **lint 放行四條**:都站得住。實跑 ruff,C901 與 B007 落在逐字複本 `_wt_changed_nofilter`;同一段函式說明確實在 10 支掛鉤裡。`impact-hook.py` 那條指的是 `build_ranked_context`,複雜度改前改後都是 16。另外 `main` 從 11 變 14,不屬於這條放行的理由。
- **筆記現況描述**:graph-sync-coverage、lumos-cli-lifecycle、派工鏡頭、hook信任邊界、codex-harness 這次新增的行,抽對程式沒發現不符。指令改檔偵測寫「冷卻期間只補推事故」,漏了決策表列,屬措辭精度。
- **舊版混用的實測**:卷證 `old-lumos-mix-result.txt` 兩個舊版、12 格都有推出,對上計劃要求。
- **證據包的位置**:E 列的資源與併發點是開檔、鎖、暫存檔寫入。我看過的鎖與 `Popen` 都有收尾,沒有另立發現。棧別五題的表態我沒找到可反駁的地方,效能數字未重量。
- **本席沒做的**:沒有跑任何考題,也沒開複本。實驗資料夾已照指定指令刪除,repo 的 `git status` 只有開始時就在的兩筆未追蹤項。

**總結**:主要行為跟計劃大致對得上。要修的是 S23 的考題沒考「重跑安裝」(F1);其餘是一句不實的「存檔不存內容」、幾處預期值表與考題或說明文件對不齊。
