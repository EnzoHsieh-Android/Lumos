severity: major
<!-- 來源:審查席逐字稿最後一則 -->

**1. 分層與依賴方向:大致對齊,一處沒講清楚**

- 掛在 `command-notes-hook.py` 的工具前段,共用程式另開 `_rulesfirst.py`、`_cmdwrites.py`,跟 `command-notes-hook.py` 配 `_changedfiles.py` 的切法一樣。
- 查規則走 `impact --files-stdin` 加鍵,掛鉤不自己解析筆記,方向也對。
- 「匯入失敗就退回原行為」符合共用模組的放置判準(`_hookshared.py` 檔頭)。
- 沒講清楚的是掛鉤端怎麼呼叫 lumos,見 F3。

**2. 命名與錯誤處理:大致對齊**

- 開關 `LUMOS_RULES_FIRST_OFF=1` 跟 `LUMOS_STOP_LINT_OFF`、`LUMOS_ENTRY_HOOK_OFF` 同一種命名。
- 「事件帳記 off,並且講一次」跟 `_hookshared.py` 的 `_say_switched_off` 同一種出聲方式。
- 「沒查成就放行並講明」跟 `impact-hook.py` 的失敗說明一致。
- 不對齊的地方是跳脫的描述(F2)和記號清理天數(F5)。

**3. 第二種做法:不對齊**,見 F1、F2、F4、F5。

**4. 落點:三篇本身合理,少一篇**(F6)

- 新開 `Systems/改檔前先擋一次` 當兩支新檔的家,合理。
- `指令改檔偵測` 是 `command-notes-hook.py` 的家,該寫進去。它的 responsibility 目前沒有「擋」這件事,實作時要一併改。
- `hook信任邊界` 收改裁決策,合理。

---

**F1 指令解析另寫一套,沒提到專案裡已有的切指令程式**
severity: major
blocking: 是 — 會變成專案裡另一套獨立的 shell 解析,`cd` 與變數的判法各走各的。
引句:「先拆成一個個簡單指令,跟著 `cd` 與寫在同一條裡的變數走」
file: `scripts/hooks/claude/bypass-ask-hook.py:889`

- `bypass-ask-hook.py` 已經有 `_Normalizer`(第 329 行,處理續行、註解、heredoc、引號)、`_tokens`(第 546 行)和 `_Walker`(第 889 行)。`_Walker` 追 `cd`、子殼層、管線與變數。
- `deploy-verify-hook.py:249` 與 `:466` 需要同樣能力時,做法是逐字照抄那一段,再用 `t_deploy_hook_verbatim_copies` 守住。理由記在 `Systems/hook信任邊界`。
- 設計稿的依據來源與 PRIOR-ART 都沒提這兩處,也沒說為什麼不沿用。
- 建議照抄加守衛;不能沿用就寫明理由。

**F2 說沿用現有跳脫,描述的行為跟現有函式不同**
severity: minor
blocking: 否 — 結構仍是同一個框,實作時對齊即可。
引句:「框內是規則,沿用現有注入框與跳脫(框線字樣換掉、控制字元拿掉)」
file: `scripts/hooks/claude/command-notes-hook.py:133`

- 現有的 `_frame_injected` 是把含框線字樣的**整行丟掉**,不是換掉,也不拿控制字元。「換掉」是 `_plain_label` 對單一標籤的做法。
- 直接沿用的話,夾了框尾字樣的規則會整條消失,S11 的「全部留在框內」過不了。照 S11 做就得另寫一種跳脫。
- 設計也沒說 `_rulesfirst.py` 的框從哪來。現行是每支掛鉤一份逐字複本加守衛。

**F3 ⚠ 沒寫掛鉤用哪條路叫 lumos**
severity: minor
blocking: 否 — 設計沒有主張另開一條路,只是沒寫,實作時可能走偏。
引句:「`impact --files-stdin` 的每一項多認得一個鍵 `rules_only`」
file: `scripts/hooks/claude/command-notes-hook.py:242`

- 鄰居的做法是 `_load_notes_hook()` 借 `impact-hook.py` 的 `_find_lumos_script` 和查詢函式。那是唯一准許的「掛鉤載掛鉤」例外。
- 現有的 `_run_impact_files`(`impact-hook.py:1059`)送出的鍵是寫死的,帶不了 `rules_only`。要改它就得依規定把 `NOTES_API` 加一。
- 如果 `_rulesfirst.py` 自己解析 lumos 路徑、自己開子程序,就是第二條呼叫路徑。請在設計裡寫明走哪一條。

**F4 ⚠ lumos 端抽規則沒指定沿用哪支讀法**
severity: minor
blocking: 否 — 在 lumos 內部,指定沿用即可。
引句:「那一項只回那支檔的規則(哪一篇、哪一種、整句原文)」
file: `scripts/lumos:92704`

- 已有的讀法:`_arch_target_note_rules` 走 `_note_summary_entries` 與 `parse_rule_fields` 判作廢;`_contract_key_matches`(第 100912 行)註明是全檔唯一的合約行掃描;`_reread_rule_entry`(第 84867 行)判一條摘要算不算規則類。
- 設計沒點名任何一支,也沒定義「合約行」含哪幾種。這幾支的範圍並不相同。

**F5 記號清理 14 天,跟沿用的快取資料夾做法衝突**
severity: minor
blocking: 否 — 只影響清理天數,改成 7 天或寫明另走一路即可。
引句:「14 天沒動的順手刪」
file: `scripts/hooks/claude/_hookshared.py:55`

- 鄰居建「自己的那一格」都用 `_cache_dir_under_home`,它每次呼叫會刪掉超過 7 天的檔。
- 沿用它,14 天做不到。不沿用,就得自己再寫一套建資料夾加清理。

**F6 落點漏了 lumos 端改動的那篇**
severity: minor
blocking: 否 — 補一行 `lands_in`。
引句:「  - Systems/hook信任邊界」
file: `docs/lumos-toolchain-knowledge/Projects/查一支檔的筆記加速_計劃.md:11`

- `--files-stdin` 當初落在 `改檔前推播`、`派工鏡頭`、`retrieval-ranking`、`lumos-refcheck`。
- 本案在它上面加 `rules_only` 鍵和回應的 `rules` 欄,三篇 `lands_in` 沒有一篇是管這個查詢介面的。建議加上 `Systems/改檔前推播`,它也是現有內文提到 `--files-stdin` 的家。

不對齊共 6 條,其中 major 1 條
