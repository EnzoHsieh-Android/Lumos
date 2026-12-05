severity: major

以下條目都在 repo `/Users/enzo/harness/lumos-choice-fixes` 下查證,工作目錄只讀,沒跑寫帳的指令。

## (①) 逐格列舉

### a. 現行 argparse 選項(`python3.14 scripts/lumos choice-layer --help`)

選項共 9 個:位置參數 `cl_result`(結果檔)、`--template`、`--diff`、`--branch`、`--part N`、`--list 編號`、`--redo 檔:行`(可重複)、`--withdraw 檔:行`、`--reason`。

現行派發順序見 `file: scripts/lumos:84699`:withdraw、part、template、result。先命中的模式直接 return,其餘選項不看也不擋。

四種模式 × 選項。「讀」代表現行有用到;「忽略→擋」代表現行靜默忽略、設計改成 rc 2。

| 選項 \ 模式 | 記判讀(R) | 取份(P) | 出材料(T) | 撤回(W) |
|---|---|---|---|---|
| 結果檔 | 讀 | 忽略→擋 | 忽略→擋 | 忽略→擋 |
| `--list` | 讀 | 讀 | 忽略→擋 | 忽略→擋 |
| `--part` | 忽略→擋(S1) | 讀 | 設計判成 P 模式,放行 | 忽略→擋 |
| `--template` | 忽略→擋 | 放行(唯一可同給) | 讀 | 忽略→擋 |
| `--withdraw` | 忽略→擋 | 忽略→擋 | 忽略→擋 | 讀 |
| `--redo` | 忽略→擋 | 忽略→擋(見 F1) | 讀 | 忽略→擋 |
| `--reason` | 忽略→擋 | 忽略→擋 | 忽略→擋 | 讀 |
| `--diff` | 忽略→擋 | 忽略→擋(見 F1) | 讀 | 讀 |
| `--branch` | 忽略→擋 | 忽略→擋(見 F1) | 讀 | 讀 |

設計的表與現行程式逐格對得上,只有「讀」變成「擋」。差別只在 P 模式。P 欄的 `--diff`、`--branch`、`--redo` 三格,是現行文件寫明可同給的下法,見 F1。

### b. 所有教人或組 choice-layer 指令的字串,上線後判定

| 來源 | 指令 | 判定 |
|---|---|---|
| `skills/lumos-project-notes/commands/06-代碼審與推送.md:19` | `--template [--diff <A..B>] [--redo <檔>:<行>]` | 放行 |
| 同上 | `--part <n> --list <編號>` | 放行 |
| 同上 | `<結果.json> --list <編號>` | 放行 |
| 同上 | `--withdraw <檔>:<行> --reason "…"` | 放行 |
| 同上 `:20` | `--template --redo <檔>:<行>` | 放行 |
| 同上 `:23` | `choice-layer --template` | 放行 |
| `scripts/lumos:84430` | `--part <n> --list {lid}`、`<結果.json> --list {lid}` | 放行 |
| `scripts/lumos:85559`、`85750`、`86088` | `--template`、`<結果> --list <編號>` | 放行 |
| `scripts/lumos:84428`、`84474` | `重跑 lumos choice-layer --template` | 放行 |
| `scripts/lumos:84695` | `--template` | 放行 |
| 判讀材料的作答說明 | 查過,沒有 choice-layer 指令字串 | 不適用 |
| `README.md:338`、`skills/lumos-code-loop/SKILL.md:16` | 只提到 `lumos choice-layer`,沒有帶選項的指令 | 不適用 |
| `docs/.../Projects/選擇點存活回指條款_計劃.md:127` | `--template [--diff <範圍>] [--part <n>] [--redo <檔>:<行>]` | 字面上單一指令同時帶 `--part` 與 `--diff`、`--redo`,**會被擋(見 F1)** |

`scripts/test_lumos.py` 既有測試的選項組合,全部放行:

- `t_choice_layer_template`(`:154990`):`--template --diff`、`--part 1 --list`、`--part 2 --list`、`<ans> --list`
- `_ckl_setup`(`:154966`):`--template --diff`、`<ans> --list`
- `t_choice_layer_record_validate`(`:155046`):`<file> --list`
- `t_choice_layer_withdraw`(`:155128`):`--withdraw --reason --diff`、`--template --diff --redo`
- `t_choice_layer_template_parts`(`:155344`):`cmd_choice_layer(template=True, diff=…, redo=…)` 直呼,以及 `--part 2 --list`
- `t_choice_layer_minor_r1`(`:155385`):`<bom> --list`、`--part 1 --list`
- `:155682`、`:157924`、`:158549`:`--template --diff`,後者加 `--redo` 兩次

沒有任何既有測試會被誤擋。

### c. 照抄延伸的下法

- `--template --diff A..B --part 2 --list X`:設計的表會擋。
- `--template --redo X --part 2 --list L`:設計的表會擋。
- `--redo` 搭 `--part`:設計的表會擋。
- `--branch` 搭 `--part`:設計的表會擋。
- 只有 `--template --part 2 --list L` 明寫放行。

## Findings

**1.** 〈做法〉1 的表,「取份」不讀 `--diff`、`--branch`、`--redo`

引句:「取份(`--part`):讀 `--list`、可帶 `--template`;不讀結果檔、`--withdraw`、`--redo`、`--reason`、`--diff`、`--branch`。」

問題:`選擇點存活回指條款_計劃` 範圍 8 的文法是單一指令 `lumos choice-layer --template [--diff <範圍>] [--part <n>] [--redo <檔>:<行>]`。這是現行寫明可同給的下法。

手冊 06 第 19 列先教 `--template [--diff] [--redo]`,再教其他份用 `--part <n> --list <編號>`。照手冊把同一行加 `--part 2 --list X`,現行會取第 2 份,`--diff` 與 `--redo` 靜默忽略。

照 spec 字面做,取份模式不讀 `--diff`、`--redo`、`--branch`,這條合法延伸下法會被 rc 2 擋下。S2 只釘 `--template --part 2 --list <編號>`,沒釘帶 `--diff` 或 `--redo` 的版本,實作者得自己決定。

〈做法〉1 寫「只有 `--template` 加 `--part` 照現在走取份」,但沒說這時 `--diff`、`--redo` 算不算讀。表與 S2 對這一格是矛盾或空白。

佐證:file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:127`,file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:19`,file: `scripts/lumos:84699`

severity: major
blocking: 是
判準:實作者必須自己決定 P 模式下 `--diff`、`--redo`、`--branch` 擋不擋,擋就違反既有文件文法,不擋又違反表,會做錯決定。

**2.** 〈做法〉2 把 `detail` 前面接上新字樣,而 `_choice_kill_judge` 的摘錄會 fallback 到 `detail`

引句:「`detail` 前面接「逾時:壞版測試跑超過時限 N 秒」」

問題:`_choice_kill_judge` 取摘錄是 `r.get("fail_excerpt") or r.get("detail")`。逾時列的 `fail_excerpt` 是 `_kill_fail_excerpt(m_tail)`,測試命令沒輸出時是空字串。

S3、S4 預期值表的輸入就是 `sleep 30` 假命令,完全沒輸出。這時 `fail_excerpt` 為空,會 fallback 到新的 `detail`。結果:

- reason 變成「壞版測試跑超過時限:上限 2 秒:逾時:壞版測試跑超過時限 2 秒…」,同一句話重複。
- `finish` 加的「最後輸出:」標籤貼在 `detail` 上,不是輸出,誤標。
- 現行逾時列的 `detail` 本來是空的,所以今天沒這個問題;新增 `detail` 內容才引入。

spec 沒定義「摘錄為空時要不要印『最後輸出:』」。S4 要求「摘錄前應有『最後輸出:』」,用 S4 自己的輸入根本跑不出無歧義的結果。

佐證:file: `scripts/lumos:82356`(judge 的 `fail_excerpt or detail`),file: `scripts/lumos:28170`(`_kill_fail_excerpt` 沒輸出時回空字串),file: `scripts/lumos:29498`(逾時列現行不設 `detail`)

severity: major
blocking: 是
判準:照字面實作並跑 S4 自己的輸入,會印出重複又誤標的訊息。

**3.** `timeout_s` 無條件進位與 S3 預期值的前提

〈做法〉2 只寫「逾時上限無條件進位成整數秒」,S3 預期值寫 `LUMOS_KILL_TIMEOUT_FLOOR=2` 時 `timeout_s` 是 2。上限是 `max(b_elapsed*5, floor)`(`file: scripts/lumos:29331`、`29488`)。

- S3 預期 `timeout_s` 為 2,前提是基準耗時 ≤ 0.4 秒。基準也要起 shell 與測試命令,慢機器上超過 0.4 秒,上限就是 2.5 秒以上、`timeout_s` 變 3,測試翻紅。
- floor 給小數(例如 `2.5`)時,實際 2.5 秒就逾時,訊息卻印「超過時限 3 秒」。進位方向讓「超過 N 秒」在不到 N 秒時成立,與〈實務隱患〉自己說的「不寫跑了 N 秒」精神不合。
- 非數字的 floor:`file: scripts/lumos:29331` 吞掉 `ValueError` 用預設 20,所以非數字不會出事。`inf` 時永遠不逾時、`nan` 時 `max` 取到第一個值,也走不到進位,不會崩。這幾種輸入我只讀碼判斷,沒實際跑,標 ⚠。

severity: minor
blocking: 否
判準:S3 的測試輸入有機器速度相依,屬測試設計精度;進位方向影響的是訊息精度,不是行為。

**4.** 〈做法〉4 自檢的鍵與值比對,實作選擇悖離既有慣例

引句:「鍵要是表裡的列號、值要是那一列候選之一」

候選字串由型錄反引號內文原樣取出,不做空白正規化(`file: configs/ast-grep/kotlin-android/check.py:1457`)。

- 型錄候選與常數字面差一個空白,或撤掉 C-1 到 C-4 任一列(列號撤後就不在表裡),都會讓整張選擇點表判壞。這是 loud failure,不是靜默,方向是擋推送。
- spec 沒說這種擋下是預期。S9 只用合成的 `C-99` 與 `$A == $B` 驗。
- 這與 `CHOICE_TIERS` 不同:它以類別為鍵,撤列不會牽連。
- 〈實務隱患〉寫「規則包舊、沒有 `first` 時靜默退回舊挑法」,和這裡「型錄與常數不一致時整表判壞」是兩種失效模式,spec 只寫了前者。

severity: minor
blocking: 否
判準:失效是大聲的,維護者撤列時會立刻看到,屬維護性提醒。

**5.** 〈做法〉1「主模式」決定的訊息主詞與「該怎麼下」未定義

引句:「不讀的一律 rc 2、印「擋下:<模式>不用 <選項>」並說該怎麼下」

- 主模式是排最前的那個。S1 的結果檔加 `--part` 主模式是取份,通用訊息會是「取份不用結果檔」,方向和使用者要的「記判讀」相反。spec 只對 S1 特例寫了「--part 是印材料用」。
- 其他組合沒指定。例如 `<結果.json> --list X --template`,主模式是出材料,通用句會叫人拿掉結果檔,但使用者多半是想記判讀。
- 「選項有沒有給」用 `is not None` 還是真值判斷也沒寫。`--part 0`、`--withdraw ""`、`--reason ""` 兩種寫法結果不同。現行 `file: scripts/lumos:84702` 用的是 `is not None`。
- `--part` 少給 `--list` 時,與結果檔衝突訊息和現行「--part 要跟 --list 一起給」兩者的先後也沒定義。

severity: minor
blocking: 否
判準:屬訊息措辭與邊界細節,不改動合法下法的放行與擋下。

**6.** 〈做法〉4 的修補範圍(只供提醒,沒另算 finding)

挑法是先挑類別、再挑節點、最後挑候選(`file: scripts/lumos:81730`)。優先候選只在「已挑到 ROR 類別」之後才生效。

複合條件行如 `if (a > b && flag)` 同時有 ROR、LCR、UOI 節點,ROR 先被挑到的機率仍只有類別數分之一。S7 只用單一 C-1 節點,看不出這個。〈做法〉4 自己寫了「只有挑到 ROR 那一類的行受影響」,所以不另列為 finding。

## 各節狀態

- 白話、根因、查世界、實測、用詞:已讀,無 finding。
- 〈做法〉1:F1、F5。
- 〈做法〉2:F2、F3。
- 〈做法〉3:已讀,無 finding。N 的算法(`p["order"]` 扣掉基準不綠的)在存活判定下必然 ≥ 1,合併判存活的列也進得了 `p["rows"]`(`file: scripts/lumos:83522`)。
- 〈做法〉4:F4;已查 C-1 到 C-4 的優先候選都真的在各自那列的候選裡(`file: skills/kotlin-idioms/checks-catalog.md:1683`)。
- 落點、不做、驗收條款、預期值表、回退、實務隱患:已讀,除 F1、F2、F3 外無 finding。
- 固定席節點:
  - `Systems/guard-kill` 的兩條 INVARIANT(rc 優先序、`--json` 純度)不受影響。新增欄位只進列,不改 verdict;`--json` 純度只約束成功跑完的 stdout 單行。
  - `Systems/規格閘`:模式互斥是新增的擋下,不動既有決策語意,但 F1 會讓其中記載的 `--part` 文法與新規則打架。

最嚴重 severity:major,blocking 共 2 條(F1、F2)。

清理:臨時目錄 `/tmp/lumos-seat-work/design-選擇點變異回報修補/邊界-sonnet` 是空的,內容為零,依編排者指令留給編排者用整行字面指令刪除。
