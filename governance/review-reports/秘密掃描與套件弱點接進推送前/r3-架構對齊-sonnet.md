severity: minor

我只讀了被審材料、首輪前掃對照和這一輪的修補差異,沒有改檔,也沒有建臨時目錄,所以不用刪任何東西。程式部分對照的是同層既有做法。

## 1. 分層與依賴方向:大致對齊,有一處說明不足

對齊的部分:
- 掛鉤接法照 Room 守衛那一段走:自己叫 `lumos secret-scan`、自己的略過環境變數、離開碼 1 記擋下、128 以上整支停、其他非零印「沒檢查」後放行。對照 file: `scripts/hooks/pre-push:786-802`、file: `scripts/hooks/pre-push:89-108`。
- 開程序沿用 `_lint_spawn`。先拿專案根解工具、再把絕對路徑交給 `_lint_spawn`,這跟 `_choice_scan` 現在的寫法一模一樣。對照 file: `scripts/lumos:84425`、file: `scripts/lumos:47471`。
- 登記與收尾沿用 `_lint_wt_begin`、`_lint_wt_end`、`_lint_wt_reap`,沒有另寫。對照 file: `scripts/lumos:46458`、file: `scripts/lumos:46471`。
- 設定讀法用既有的 `_nodehome_reader`,主線候選用既有的 `_push_mainlines`。對照 file: `scripts/lumos:54104`、file: `scripts/lumos:75840`。
- 推送範圍留自己的集合算法是第四套。這個理由站得住:計劃有實測兩種推送形狀會錯,算法寫成一支具名函式,並且已在收斂 Issue 補了一段。我確認過那篇 Issue 的對應段落存在。
- 沒有跨層直呼。

不對齊(minor):
- 計劃把 `_choice_sg_run` 的等待、逾時、收尾迴圈抽成共用函式,沒講放哪、怎麼處理 ast-grep 專屬的部分。`_choice_sg_run` 現在綁了常駐記憶體輪詢(`_CHOICE_SG_RSS_POLL`、`_CHOICE_SG_RSS_MAX`)和 `_ChoiceNoTool`、`_ChoiceUnverifiable` 兩種例外,gitleaks 這邊用不到也不該被這組上限管。不講清楚,實作時容易走成「秘密掃描呼叫選擇點區的私有函式」或「兩邊各留一份」。file: `scripts/lumos:84379`。

severity: minor
blocking: 否
引句:「把那一段抽成一支共用的函式,`_choice_sg_run` 與秘密掃描都叫它,不各寫一份」

## 2. 命名與錯誤處理:大致對齊

對齊的部分:
- 程式內鍵名用 `mode`,不寫 `"gate": …` 字面,跟新增告警閘一致。file: `scripts/lumos:48633`。
- 略過環境變數 `LUMOS_SKIP_SECRET_SCAN` 與記 `skipped-env`,跟 Room 守衛同形。file: `scripts/lumos:58780`。
- 乾淨的記 `passed` 進本機帳,登記進 `_GOV_LOCAL_PAIRS`,跟 `("room-guard","passed")` 同形;寫的時候不標硬擋,符合 `_gov_routes_local` 的條件。file: `scripts/lumos:1638`、file: `scripts/lumos:1841`。
- 擋下訊息第一行走 `_say_block`,放行指令走 `_lint_waive_cmd`,都是既有的單一出口。file: `scripts/lumos:22876`、file: `scripts/lumos:46953`。
- 「沒檢查」離開碼 3,跟新增告警閘的沒檢查到同碼。
- 計劃主動指出的偏離都附了實測理由,我不列為不對齊:先讀設定再看略過、淺層版本庫排除邊界提交、沒檢查進本機帳(Room 守衛的 `skipped` 進版控帳)。對照 file: `scripts/lumos:58770`。

不對齊(minor):
- 「同一次推送放寬照放寬前判」的規則多了第二套,而且沒交代怎麼收斂。
  - 新增告警閘只比起點與終點兩版,放寬照起點那一版判。Room 守衛與存量漂移只讀被推那一版。file: `scripts/lumos:48633`、file: `scripts/lumos:58837`。
  - 這份改成被推版、基準版、主線候選各版取最嚴,而且共用同一個事件種類 `relax-deferred`,意思卻不同。
  - 計劃自己實測證明「下一次推送起生效」不成立,但 `_lint_new_relax` 的提示仍寫「放寬從下一次推送起生效」,計劃沒說同族閘有沒有同樣的洞、要不要記 Issue。
  - 推送範圍那一項有寫「之後怎麼併」,這一項沒有。
  - 另外,「嚴到鬆」的排序計劃沒說是否沿用既有的 `_LINT_NEW_MODE_RANK`,可能再多一張排序表。

severity: minor
blocking: 否
引句:「被擋下的推送沒有上遠端,下一次推送的基準還是原來那一版(實測連推兩次都被擋)」

## 3. 第二種做法:沒有 major,有一條 minor 和兩個 ⚠

- 另立放行檔或指紋格式:沒有。放行走 `lint-waive`,`secret:` 前綴跟 `kt-situation:`、`choice:` 同一種做法,記帳也帶 `scope`。
- 另寫叫外部工具與逾時的包裝:沒有。沿用 `_lint_spawn`,只加兩個選用參數,不給時行為不變。
- 另立一套「沒檢查」的說法:沒有。沒檢查 rc3、不擋,跟新增告警閘的環境不可用同方向。
- 閘接的位置:Room 守衛之後、回頭重讀之前,有理由,也有「中斷就停」清單那一列。
- 設定鍵、環境變數命名:沒有另立一套。

不對齊(minor):放行檔分類。
- 既有做法是在 `_lint_waivers_split` 加第三份(選擇點 `choice:`),同時改所有呼叫端。
- 這份不動它,另開一支函式把第一份再切成 `secret:` 與其他。
- 結果是同一個前綴分類有兩層切法;現在只有兩個呼叫端,所以代價小。但下次再加前綴時,接手的人要猜該動哪一層。
- 理由只有「既有測試照三份解包」,沒寫之後怎麼收。file: `scripts/lumos:47019`、file: `scripts/lumos:47030`、file: `scripts/lumos:47046`。

severity: minor
blocking: 否
引句:「另開一支函式把它回的第一份(新增告警那一份)再分成」

⚠ 交編排者,我判不準,不計入下面的條數:
1. 訊號處理。`_lint_wt_begin` 的處理器只接 SIGTERM,印「沒檢查到」後 `os._exit(3)`。file: `scripts/lumos:46528`。另有 `_situation_rule_signals` 接 SIGTERM、SIGHUP、Ctrl-C,兩段式、轉成 KeyboardInterrupt、離開碼 2,而且它的說明文字專門解釋過為什麼這裡不照 `_lint_wt_on_term` 直接離開。file: `scripts/lumos:83390`。計劃選擇擴充前者,改成 128 加訊號編號,實質理由成立:掛鉤只把 128 以上當中斷,離開碼 2 會被當成「沒檢查、放行」。但計劃沒提另一套,也沒連到它的家節點 `Systems/guard-kill`。既有做法本身就有兩套,所以我不硬判,請編排者決定要不要在計劃補一句。
2. 逾時怎麼歸類。新增告警閘把工具逾時當環境問題、自動放行(`_lint_new_classify`)。這份把逾時判「沒掃」並擋下,還新立 `not-scanned` 種類。file: `scripts/lumos:48479`。計劃有寫理由:逾時是這次推送內容造成的,而且沒有線上檢查補位。這是刻意的語意分歧,但同族閘從此有兩種逾時語意,要不要統一留給人裁。

## 4. 落點合不合理:合理

- 新開 `Systems/secret-scan` 是對的。形狀跟 `Systems/room-guard` 一致:`about_code` 都列 `scripts/lumos` 與 `scripts/hooks/pre-push`,`responsibility` 寫了負責與不負責。
- 其餘八篇補一行的分工跟落點現況吻合:
  - 放行分類進 `pitfalls-lint-adapter`。
  - `_lint_spawn` 加參數進 `pitfalls-code-loop`。
  - 訊號處理決策進 `hook逾時預算`。
  - 等待迴圈進 `規格閘`。
  - 本機帳進 `reversibility-governance-ledger`。
  - 閘數與順序進 `bound-tests-gate`。
- 計劃寫的閘數「10 改 11、7 改 8」,跟現況 `bound-tests-gate` 與掛鉤註解的 10 與 7 對得上。
- 新頂層指令的登記處,對照 `room-guard`,說明表在 `scripts/lumos:92977`,解析器在 `scripts/lumos:94320`,分派在 `scripts/lumos:94704`,跟計劃列的一致。
- 兩個小的對不上,不影響落點:
  - `hook逾時預算` 的 `about_code` 只列 `scripts/merge-claude-settings.py`,但它已在記 `_lint_wt_begin` 的決策,有先例。
  - 計劃說狀態檔「那個資料夾建不出來時就不帶」,實際掛鉤在 `_PP_TMP` 建不出來時直接擋,所以這個分支走不到。對照 file: `scripts/hooks/pre-push:340-343`。

不對齊共 2 條,其中 major 0 條
