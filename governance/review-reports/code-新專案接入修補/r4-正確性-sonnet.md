severity: major

1. `lumos init --force` 的提示在 `docs/knowledge` 佈局的專案上會造出第二個空圖譜,把原圖譜蓋掉
severity: major
blocking: 是
引句:「    return ("lumos init --force", "、".join(lack)) if lack else (None, "")」
file: `scripts/lumos:36556`
失敗場景:
- 輸入是一個 git repo,圖譜放在 `docs/knowledge/`(`_vault_in` 明文支援的佈局),沒有 `scripts/lumos` 和 `CLAUDE.md`。
- `_project_wire_cmd` 回 `lumos init --force`。`enforcement`、`bootstrap` 中間態和 install 結尾提示都會教人跑這句。
- `cmd_init` 的 slug 只在既有圖譜名以 `-knowledge` 結尾時才沿用,否則用 repo 目錄名。所以 `docs/knowledge` 會讓 `init --force` 另建 `docs/<repo名>-knowledge`。
- `_vault_in` 把 `*-knowledge` 排在 `docs/knowledge` 前面,之後所有指令都改指向空的新圖譜。
- 實跑(沙箱 HOME、`LUMOS_HOME` 指到修後 clone):
  - `p2/docs/knowledge/Systems/a.md` 存在,`lumos enforcement --repo p2` 印「在專案根跑一次 lumos init --force」。
  - 照做 `lumos init --force --no-pull` 後,`docs/` 底下多了 `p2-knowledge`。
  - `lumos doctor` 開頭印 `vault: .../docs/p2-knowledge`,`lumos show a` 回「圖譜裡找不到叫「a」的筆記」。原筆記沒被刪,但被遮住了。
- 為什麼測試沒抓到:`t_wire_suggestion_actually_wires_half_project` 只造了 `init --no-hooks` 產出的 `*-knowledge` 佈局,沒有 `docs/knowledge` 這個現場。
- 基準版 96297778 的 bootstrap 中間態教的是不帶 `--force` 的 `lumos init`。它在既有圖譜上只刷紀律區塊,不會建第二個圖譜。`enforcement` 當時教 `install --force`。
歸因:未判定。
- 提示改教 `init --force` 是本變更主題引入的:基準版 96297778 教 `lumos init` 或 `install --force`,修前 d7e02266 已教 `init --force`,所以不是 r4 修補造成。
- `cmd_init` 的 slug 缺陷在基準版就有(cmd_init 內的註解提過同型事故)。
- 兩版(d7e02266 與 9be80f40)對同一個專案的輸出都是 `init --force`,證據只能說「修補前後都有」。
- 修法方向:`_project_wire_cmd` 在圖譜不是 `*-knowledge` 時帶 `--name`,或讓 `cmd_init` 認 `docs/knowledge`。

2. 已 vendor 的舊專案只缺 `CLAUDE.md` 時,bootstrap 不再接 git hooks
severity: minor
blocking: 否
引句:「        wire_cmd = _project_wire_cmd(root)[0] if vault is not None else None」
file: `scripts/lumos:39318`
失敗場景:
- 輸入是有 `docs/w-knowledge`、`scripts/lumos`、`scripts/merge-claude-settings.py`、`scripts/hooks/`,但沒有 `CLAUDE.md` 的 git repo。例如團隊把 `CLAUDE.md` 加進 `.gitignore`,新機器 clone 下來就沒有它。
- 基準版 96297778:bootstrap 印「裝 repo hooks」,`core.hooksPath` 設成 `scripts/hooks`。
- 修後 9be80f40:bootstrap 印「有 vault(w-knowledge)但還沒接上——跑 `lumos init --force` 補齊」,`core.hooksPath` 留空。
- 這是「每台機器要重接 hooks」那條路徑。使用者得改跑會 pull 並覆蓋工具檔的 `init --force` 才接得上。
- 判準換成三樣齊備是刻意的,Issue 也這樣要求。我只是指出這個行為變化沒有任何測試釘住:`t_bootstrap_relative_home...` 只驗了「三樣齊但沒有 `merge-claude-settings.py`」這一邊。
歸因:有證據的修復回歸,指本變更主題相對基準版 96297778,不是 r4 修補。
- 基準版 `wa`(三樣齊)與 `wb`(缺 `CLAUDE.md`)都走 hooks。
- 修後 `wa` 走 hooks,`wb` 走中間態。
- d7e02266 對 `wb` 我沒另跑,因此 r4 修補前後是否相同未判定。

## 三問

**①原問題修復效果的行為證據**
- 六條 Issue 對應的新增測試我都用 `-k` 跑過,全綠:`wire_cmd_edges`、`install_hints_init`、`bootstrap_relative`、`t_bootstrap_autoinit`、`enforcement_suggest`、`vendor_message`、`anchor_consumer`。
- 這只證明測試過,不證明問題解決。
- 獨立驗證:
  - claim:沒圖譜的專案,`enforcement` 教 `lumos init`。
  - input:空 git repo。
  - case_source:我自造,非作者案例。
  - 修後:輸出照預期。基準版輸出 `install --force`。
  - comparison:行為確實改變。
- 不適用或未判定:
  - `_print_vendored_copy` 的三種訊息:我只讀了程式,沒另造輸入;測試 `t_vendor_message_first_init_vs_refill` 為綠。
  - `.gradle.kts` 跳過:我讀了 `_stack_ext_counts` 的三處呼叫端(doctor、`_init_config_skeleton`、派工詞),判斷方向正確,但沒對 `_init_config_skeleton` 另造輸入。

**②修補處的正常、錯誤、相鄰路徑**
- `_anchor_files_for`:ANCHOR_FILES 與 `_VENDORED_ALL` 的差集實算只有 `scripts/test_autonomous_loop.py`,消費專案不會漏掉其他錨點。
- bootstrap 判準換成 `_project_wire_cmd` 後:

| 現場 | 基準版 | 修後 | 結果 |
|---|---|---|---|
| 三樣齊 | hooks | hooks | 不變 |
| 缺 `CLAUDE.md` | hooks | 中間態 | 變了,見 finding 2 |
| 獨立圖譜根 | 中間態 | 說本身是圖譜 | 變了,是修補目標 |

- `resolve()`:相對的 `--lumos-home ../../src`(經捷徑)在基準版與修後都能跑完 bootstrap,rc 0。我沒另造「不存在的路徑」或「需要 clone」的現場。
- 這些輸入我只讀了程式,沒實跑。
- init 後完整性檢查:
  - vendor 來源無效時 `_vendor_toolchain` 回 None,`scripts/lumos` 不在,判失敗,與基準版同向。
  - `_vendored_pending` 以 `scripts/lumos` 為清單首位,新判準不會把「複製中斷」判成功。
- 錯誤路徑:`docs/` 讀不了時,`lumos enforcement` 在基準版與修後都因 `_vault_in` 丟 `PermissionError`。這是兩版相同的既有缺口,不是回歸。

**③新發現的同一案例在修前、修後各是什麼**
- finding 1:
  - 基準版 96297778:bootstrap 教 `lumos init`,`enforcement` 教 `install --force`。兩者都不會造出第二個圖譜。
  - 修後與 d7e02266:都教 `init --force`,照做會造出第二個圖譜。
- finding 2:見上表,缺 `CLAUDE.md` 那列。

## 圖譜、manifest、角色卡

- 圖譜:
  - `lumos-cli-lifecycle` 的 ★INVARIANT★(re-inject 只覆蓋 sentinel 之間的內容)未被碰:我讀 diff 沒有動 `_reinject_*`。`_print_vendored_copy` 只改訊息。
  - `lumos-cli-read`、`bound-tests-gate` 等其餘固定席:diff 沒有碰搜尋、綁定測試或 guard-kill 的邏輯,判不影響。
  - 我沒逐篇讀固定席的全文。
- manifest:
  - 我沒跑 `lint-new`、ruff。
  - 讀 diff 沒看到 F、B、E7、C901 類問題,但 `cmd_bootstrap` 的分支數確實增加,是否過閘我沒驗。
- be-api-compat:
  - 受影響的對外輸出是 CLI 文字。
  - 我 grep 過,沒有程式解析舊的「結尾自癒」「installer 漏」字樣,只有測試。
  - `lint-new` 多印的一行走 stdout,不影響 `--json` 最後一行的契約。
- be-authz:本次改動沒有新增端點,不適用。
- 未驗範圍:
  - Windows 路徑;`resolve()` 對不存在路徑與需要 clone 的現場。
  - `_nodehome_is_skeleton` 對「純改名且內容未變的空殼節點」的行為。這種節點不在 `route_src` 內,會被當成新建而豁免,我判斷影響很小。

總結:最高等級 major

清理指令(照編排者給的字面指令,我沒執行):`rm -rf /tmp/lumos-seat-work/code-新專案接入修補/正確性-sonnet`
