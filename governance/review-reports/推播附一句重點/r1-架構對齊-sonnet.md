severity: major

先說明兩件事。派工詞標了 `LUMOS-ARCH-TARGET: on`,但機器附加段沒有附「[目標架構]」段(固定席節點也沒附),所以沒有目標規則可比,下面只照既有鄰居比。我也沒有建過任何暫存目錄,不用清。

## 1. 分層與依賴方向
大致對齊,有一處待確認。

- **抽取與清洗放在 lumos,掛鉤只做版面**:這和 `decision_rows` 的做法一樣。lumos 在 `cmd_impact`(`scripts/lumos:81101`)算出資料,掛鉤的 `_rows_to_voice`(`impact-hook.py:1028`)再挑列。
- **冷卻窗內不帶旗標**:這對上 `in_cooldown` 時才加 `--incidents-only` 的既有寫法(`impact-hook.py:1075-1078`)。
- **實驗工具匯入探針函式**:`ablation_lumos_first.py:29` 已經匯入探針的函式(含私有的 `_atomic_write_*`),所以「匯入」本身有前例。
- **⚠ 跑法有差**:既有實驗工具跑場次是 `subprocess.run([... PROBE ...])`(`ablation_lumos_first.py:249-250`),自己不跑 `run_one`。計劃改成自己跑迴圈、直接呼叫 `run_one`(`scenario_probe.py:1147`),理由寫得清楚(探針每場刪沙盒,判定程式沒東西看)。
- **⚠ 可能出現第二套驅動迴圈**:`run_job` 已有 pending 與 fatal 標記、額度帳和 stop 事件(`:213-232`),`is_valid`、`needed` 和 `load_results` 管無效場與補跑。計劃的「無效場、補跑、有效場數」沒說重用哪些。
- **不硬判**:我判不準它會不會長出第二套,審查席請設計方明說重用範圍。
- **無跨層直呼**:沒看到。

## 2. 命名與錯誤處理
- **旗標與狀態鍵對齊**:
  - `--key-lines` 對上 `--incidents-only` 這類旗標。
  - `key_lines_status` 對上 `bound_status`、`extcode_status`(`scripts/lumos:84734`)這類 `*_status` 鍵。
  - 原因代碼 `no-mainline` 對上 `_lens_trusted_ref` 的 `no-base`、`no-mainline`(`:76163`)。
  - 「抽取丟例外就給空清單加 `internal`,名單照印」符合掛鉤 fail-open 的慣例。
  - 看不懂的值當預設,等同 `_impact_knob`(`:80972`)的退回預設。
- **不對齊(minor)**:環境變數 `LUMOS_IMPACT_PUSH`。
  - `_impact_knob` 的說明寫著「LUMOS_IMPACT_* env 僅供 goldset 網格消融,非使用者旗標」(`scripts/lumos:80972-80975`)。它讀數字,而且是在 lumos 端讀。
  - 掛鉤與 lumos 端的使用者開關慣例是 `LUMOS_<名>_OFF` 或 `LUMOS_SKIP_*`,只認 `"1"`(`lumos-entry-hook.py:361`、`check-graph-sync.py:967`、`scripts/lumos:62344`)。
  - 新變數用了保留給消融的前綴,卻是給使用者的三值字串,而且由掛鉤讀。
  - 結構是對的,只是命名與值域跟鄰居不同。
severity: minor
  - blocking: 否
  - 引句:「環境變數 `LUMOS_IMPACT_PUSH`,值 `name`(預設,現況)、`line`(名字加重點)、`off`(不印筆記清單)」
- **⚠ 輸出截斷與清洗的順序和上限**(不計入):
  - 鄰居是先截再跳脫:`_lens_contract_lines` 用 `s[:200]`(`:82983`),`_lens_author_name_show` 用 `s[:limit]` 再 `_lens_name_esc`(`:84789`)。
  - 計劃是先 `_lens_visible` 再截 200 字。跳脫會變長,可能截在 `\uXXXX` 中間。
  - 掛鉤端 `_plain_label` 預設 `cap=120`(`impact-hook.py:546`),計劃的上限是 200,沒說掛鉤傳不傳 cap。
  - 這可能是正確性問題,我判不準歸不歸一致性,留給別席。

## 3. 第二種做法
- **不對齊(major)**:`PITFALL:` 與 `RULE:` 的抽取。計劃說這兩種「沒有現成的可信版抽取」,要新寫一支,但現成的有兩套,新寫的會是第三條路。
  - `_arch_target_note_rules(n)`(`scripts/lumos:76345`)已經是「從可信版本讀節點、抽 `RULE`、剔除 superseded」的寫法。
    - 它由 `_arch_target_node_lines` 用 `git show ref:rel` 加 `_note_from_text`(`:76465-76468`)餵入,走的是 `_note_summary_entries(n)`(`:4936`)。
    - 這就是「可信版 RULE 抽取」,只是寫死了 `RULE` 一種前綴。
  - `_slot_summary_entries(env, prefixes)`(`:4950`)已經按前綴抽、接回續行、算 `slot_parse`,只是吃 `env`(工作樹)而不是文字。
  - 合約走 `_contract_key_matches`(`:82798`)是對的。
  - 一致的做法是把 `_arch_target_note_rules` 或 `_slot_summary_entries` 泛化成「吃節點物件、吃前綴」,不是另寫一支。
  - 另外,計劃的「摘要裡的合約」與 `_contract_key_matches` 掃全文逐行不完全同範圍(`:82798-82801`),⚠ 我判不準是有意放寬,留給設計方確認。
severity: major
  - blocking: 是
  - 引句:「`PITFALL:` 與 `RULE:` 沒有現成的可信版抽取,新寫一支,續行接回與作廢判定用筆記格子檢查的共用函式」
- **⚠ Wilson 區間**:計劃只寫「報表另印每組違規率的 Wilson 區間」,沒說借哪支。
  - 既有的是 `scripts/lumos:24631` 的 `_wilson_interval`,探針用 `_wilson()`(`scenario_probe.py:1298`)借它,並寫明「單源」。
  - 若新工具自己算一份,就是第二種做法;若借同一支,則對齊。請設計方明寫。
- **⚠ 識別字**:計劃定「4 字以上」,既有的 token 正則多是 `{2,}`,也就是 3 字以上(`scripts/lumos:75737`)。
  - 計劃的依據欄已把 4 標成沒有校準的起始值。
  - 專案裡本來就沒有共用的識別字切詞,所以不算第二套,只提醒數字與鄰居不同。
- **對齊的部分**:
  - 讀哪一版沿用 `_lens_trusted_ref`。
  - 清洗沿用 `_lens_visible`。
  - 截 200 字沿用 `_lens_contract_lines` 的數字。
  - 預算用 deadline 風格。

## 4. 落點
`lands_in` 三篇本身合理,但實驗工具那支新檔和探針的改動沒有家。

- **對齊**:
  - `改檔前推播.md` 的 `about_code` 是 `impact-hook.py`,放開關與重點段正確。
  - `retrieval-ranking.md` 管 `scripts/lumos` 的 impact,放 `--key-lines` 正確。
  - `hook信任邊界.md` 管概念層,放重開舊裁定與守不住的部分合理。
  - 計劃範圍第 5 項要改的「自由文字零輸出」舊說明確實在 `改檔前推播.md:19`。
- **不對齊(minor)**:新檔 `governance/eval/push_ablation.py` 和被改的 `scripts/scenario_probe.py` 都沒進落點。
  - 範圍第 5 項只寫「三篇家筆記」。
  - 但 `Systems/每支檔有家.md` 的規則是新增的程式檔沒家會被提交前與推送前擋下。
  - 鄰居做法:`governance/eval/ablation_lumos_first.py` 的家是 `Systems/ablation-lumos-first.md`(`about_code` 第 9 行)。
    - 該篇的 `responsibility` 只管消融結果的篩選與合併,不管對照實驗本身,所以不能直接塞進去,要不擴充範圍、要不另開。
  - `scenario_probe.py` 的家在 `codex-harness.md` 與 `lumos-cli-lifecycle.md`,改它的三個選用參數該寫回那裡。
severity: minor
  - blocking: 否
  - 引句:「手冊與三篇家筆記補上開關、可信版本與守不住的部分」

不對齊共 2 條,其中 major 1 條。另有 4 個 ⚠ 待設計方確認,不計入:實驗工具的驅動迴圈與無效場重用、Wilson 借用、截斷順序與 cap 120、識別字門檻。

被審材料:`/Users/enzo/harness/lumos-push-key-line/governance/review-reports/推播附一句重點/r1-snapshot.md`
