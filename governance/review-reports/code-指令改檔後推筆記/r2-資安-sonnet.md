severity: minor

### F1 防護守衛的動態載入判定仍有放行的寫法

severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_git_entry_env.py:1063`
引句:「動態載入而看不出載的是哪一支(參數裡沒有寫明別支 .py 的檔名)也算用到:名字可以是拼出來的。」

有一條資安發現,細節在保密段。位置是 `_gee_uses_of`。目前鉤子資料夾裡沒看到用到這些寫法的正式碼,所以這是守衛的縱深缺口,不是現在就能利用的洞。

歸因:有證據的原有漏查(修前、修後兩版用同一支探針比對,指令與結果在保密段)。

## 固定席筆記逐條判

| 筆記 | 判定 | 理由與界線 |
|---|---|---|
| lumos-cli-lifecycle(re-inject 只改 sentinel 之間) | 不影響 | 這次 `scripts/lumos` 只替合併器子程序加了 `PYTHONIOENCODING`,沒碰 re-inject。 |
| 測試假綠形態(還原翻紅釘要配前置斷言) | 不影響合約本身 | `t_git_entry_env_other_files_guard` 新增了註冊表的前置斷言。F1 是守衛涵蓋面問題。 |
| bound-tests-gate、guard-kill、lumos-cli-read 的合約 | 不影響 | diff 沒動 code-loop check、guard kill、search 的路徑。合約綁的測試我沒跑。 |
| pitfalls-code-loop、測試執行器、改檔前推播 | 不影響 | `impact-hook.py` 在資安面只改了冷卻標記用真路徑,以及抽出 `_voice_path`,標記仍在暫存目錄的同一個會談資料夾。 |
| 只列名的其餘節點 | 未逐篇讀 | 沒有從 diff 看到資安面的牽連。 |

## 看過判為沒問題的重點

以下除註明外都是讀碼判斷,沒有逐項實跑。

- **新准的兩個 git 旗標**:`cat-file --batch-check` 與 `rev-parse --show-object-format` 只讀,不會跑專案指定的轉換程式或寫檔。`cat-file` 兩次呼叫都帶 `no_fetch=True`。
- **超過就不讀**:`_read` 最多讀上限加 1 位元組。`_fitting` 按加總大小篩過才取內容。
- **`Book.trim` 的刪除範圍**:只掃通過 `_stop_dir_ok` 檢查的自家資料夾第一層 `*.json`,不遞迴。遇到連結只會刪掉連結本身。
- **「還沒印出去的話」讀回後**:有檔名的列照樣經 `_plain_label` 清理、`_frame_injected` 框起來,整段限在上限的一半。
    - 總數為 0 的列不進框,程式只會存固定字串進去。要改這段內容得手改家目錄裡的 0700 存檔,屬刻意偽造,不列發現。
- **檔名進訊息**:我看過的路徑都經清理後在框內,框外的整句沒有帶檔名。
- **`said` 記號改用 `_claim_mark`**:名稱由雜湊與固定代碼組成,走不出資料夾。
- **`_odd_roots`**:路徑有做 `re.escape`。候選只來自已登記的工作區,之後仍要過 `usable` 的同 repo 檢查。
- **`_hookevent.py`**:三層連結檢查加上 `O_NOFOLLOW`。`t_hook_event_stays_in_project` 實跑 4 passed, 0 failed。
    - 我在 `scripts/hooks/claude/` 用寫檔呼叫型樣掃過,往專案資料夾裡寫的只看到這一處。其餘命中看起來寫在家目錄或暫存目錄,只抽讀了部分。
    - 檢查與寫入之間的時間差屬併發類,範圍外。
- **`merge-claude-settings.py` 與 `scripts/lumos` 的小改**:沒有新的命令拼接或下載來源。
- **公開內容**:快照裡的筆記與考題描述的是本次一併修好的行為,沒看到尚未修補的利用步驟。新增行沒掃到信箱、權杖或密碼。本回覆的保密段在 F1 補掉前不要貼進公開紀錄。我沒看別席報告與 r1 卷證原文。

## 三問

1. **第一輪重大問題是否修好**:我只驗了資安相關兩項。
    - 事件寫入不出專案:上述考題通過。
    - 守衛繞法:整串路徑與變數名兩類現在會紅,但仍有 F1 的缺口。
    - 其他重大問題沒驗。
2. **有沒有弄壞別的行為或夾帶**:資安面沒看到。一般行為歸別席。
3. **新函式與同類做法是否一致**:`trim`、`once`、`_fitting`、`_contents` 沿用了既有的目錄信任檢查、原子佔名與 git 單一入口,沒看到另起一套。

沒跑:全套考題、`command-notes` 相關考題、Windows、Codex 實機。實驗資料夾 `資安-sonnet` 已刪。

**總結**:只有一條 minor(守衛的縱深缺口),沒找到可直接利用的洞。
