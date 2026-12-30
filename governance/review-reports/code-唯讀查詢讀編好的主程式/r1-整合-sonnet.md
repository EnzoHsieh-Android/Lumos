severity: minor

### 1. 手冊說「家目錄別人能寫就不用快取」,程式沒有查家目錄本身
severity: minor
blocking: 否
引句:「家目錄或 `~/.cache` 是別人能寫的也不會用」
依據: repro: `chmod 777 $T/h2`(隔離的臨時 HOME,先裝好)後跑 `$T/h2/.local/bin/lumos --help`
```
drwxrwxrwx
shared-7832861-02e7bf7b…-6461675f…      ← 家目錄 0777,編好的那份照樣建了
```
- `skills/lumos-project-notes/commands/07-安裝維運.md:10` 與 `Systems/查詢啟動檔.md:22` 的 PITFALL `[觸發:…家目錄或快取資料夾別人能寫…]` 都這樣寫。
- `scripts/query_launch.py:96` 的 `trusted_box` 從 `expanduser("~")` 往下,只查 `.cache`、`lumos`、`build` 這三層,家目錄本身不查。
- 主程式的 `_mkdir_trusted_under_home` 也一樣不查家目錄,所以錯的是文字。讀的人會以為有這道保護,排查「為什麼沒變快」時也會往錯的方向查。

### 2. 手冊說跑 `lumos install` 「它會講原因」,快取資料夾不可信時它一句都不講
severity: minor
blocking: 否
引句:「(只更新工具來源不會換入口),它會講原因」
依據: repro: 臨時 HOME 先 `mkdir .cache; chmod 777 .cache`,再跑 `python3 scripts/lumos install`,接著跑裝好的 `lumos --help`
```
✓ 查詢入口: …/h1/.local/bin/lumos → …/h1/.local/share/lumos/entry.py(只讀不寫的查詢用編好的主程式,…)
rc=0
(之後 ~/.cache 底下仍是空的,沒有 lumos/build)
```
- `_install_entry`(`scripts/lumos:44852` 起)只檢查 `~/.local/share/lumos` 與 `PATH` 上 `python3` 的版本,不看 `~/.cache`,也不看編譯警告。
- 照手冊做的人看到打勾、沒有任何原因,會以為已經在用快取。

### 3. ONBOARDING 說「目錄搬家才要重裝」,但這次升級本身就要重裝一次
severity: minor
blocking: 否
引句:「這個目錄搬家才要重裝」
依據: rule:Projects/唯讀查詢讀編好的主程式_計劃#S18
- 位置是 `ONBOARDING.md:60`。
- 計劃寫明「只更新主目錄、沒重跑安裝的機器,入口還是舊捷徑」,要重跑一次 `lumos install` 才變快。
- 啟動檔筆記也寫「入口要等重裝才會換」,所以日後改 `ENTRY` 範本同樣要重裝。
- 已經裝過的人照 ONBOARDING 只做 `git pull`,永遠不會變快。行為仍然正確,只是沒加速。

### 4. 三份使用者文件還寫舊的「捷徑直接指到來源」
severity: minor
blocking: 否
引句:「手冊與說明一起改,這幾處現在寫捷徑指到原檔」
依據: file: `docs/指令參考.md:216`
- 漏掉的是:
  - `docs/指令參考.md:216`:「全域指令…即時生效(那是捷徑連結)」。
  - `docs/command-reference.md:216`:「the global command are symlinks」。
  - `RELEASING.md:75`:「全域指令(捷徑指向來源 clone)」。
- 計劃列的改寫清單與 S18 的搜尋範圍都沒包含這三支。
- 「`git pull` 就生效」仍然成立,過時的是機制的說法。裝與卸那兩節也沒提入口檔與 `~/.cache/lumos/build/`。

### 5. `teardown` 的確認清單與 lumos-deinit 筆記沒列新增的刪除項目
severity: minor
blocking: 否
引句:「對稱移除 cmd_install 裝的東西:全域指令(Unix 捷徑與入口檔 / Win lumos.cmd)、編好的主程式」
依據: file: `scripts/lumos:45134`
- `teardown` 按確認前印的清單只寫 `~/.local/bin/lumos`、skills、hooks 與外掛。
- 它呼叫的 `cmd_uninstall` 現在還會刪 `~/.local/share/lumos/entry.py` 與 `~/.cache/lumos/build/`。
- `Systems/lumos-deinit.md:55` 對 `uninstall` 範圍的描述同樣沒補。
- 刪的都是自己裝或自己產生的東西,影響只在揭露不完整。

### 6. 裝過新入口後,`install` 不帶 `--force` 的提示看不出現在指向哪一份主程式
severity: minor
blocking: 否
引句:「if dst.is_symlink() and (dst.resolve() == src or _entry_main(dst) == str(src)):」
依據: repro: 裝好之後,從另一份複本跑 `python3 $T/src2/scripts/lumos install`
```
⚠ …/h2/.local/bin/lumos 已存在(→ …/h2/.local/share/lumos/entry.py),加 --force 覆寫
rc=2
```
- `scripts/lumos:44920` 用 `dst.resolve()`,現在解出來永遠是入口檔。
- 以前這行會印出另一個工作區或主目錄的主程式路徑,使用者據此決定要不要覆蓋。現在要自己打開入口檔看 `MAIN`。
- 建議在 `_entry_main(dst)` 讀得到時印它。

### 證據包逐筆
- 誤報: Efc62553a2758, E35805813d576, Ecf3266f0d298, Ed10063f2b906, E062413a3e973, E5eb564a6d5e0, Eb06dd8b772a0, Ee1438cfa5832, E947743d7be88, E3f1fe013e749, Ebe251458d4af, Eb543a3921042 理由:開檔處都用 `with`。`_save` 的 `os.open` 拿到描述子後立刻交給 `with open(fd)`。
- Efd5da2dd1c6e、E876b46d7022a、Ec13ee3166176(事件迴圈、外呼、並行):沒有非同步、網路或平行工作,同意不適用。
- Eec3e726527a6(記憶體):64 MB 上限只管編好的那份;主程式原檔整份讀入是必要的,沒有發現問題。
- Ef346573f6e5f(熱路徑):`_find` 最多看幾份,沒有問題。但表態引的 `t_query_launch_same_output` 只驗輸出相同,量不到效能,不能當背書。
- secret-scan 有 1 支太大沒掃到,我沒有另外掃。

### 固定席筆記
- **lumos-cli-lifecycle**(re-inject 合約):這份差異沒碰紀律區塊注入,不影響。d2 作廢、d7 新增跟程式一致。
- **lumos-cli-read**(search 排除 superseded):查詢邏輯沒改,編好的那份來自同一份原文,不影響。
- **測試假綠形態**(還原翻紅要有前置斷言):我讀到的幾支新測試段落有 `★前置★` 斷言。沒有實跑。
- **bound-tests-gate**、**design-loop**:檢查與閘直接叫原檔,不經入口,不影響。
- **codex-harness**:兩家掛鉤是同一批檔,`_trusted_lumos` 的改動一起帶到,不影響。
- **測試執行器**、**測試共用主程式**:`compiled` 從 `_build` 抽出,行為相同。`t_shared_build_only_inside_run` 的說明已照計劃改。
- **slim 三篇**(安裝器、一行安裝、解除安裝):精簡版複製成一般檔;蓋在新入口上時先刪捷徑再複製,不會沿捷徑寫穿入口檔。這是讀 `slim/install.py` 判的,沒跑。
- **anchor-integrity**:簽章清單加了 `query_launch.py`,它不在安裝到專案的清單裡。
- **lumos-deinit**:見第 5 條。
- **其餘只列名的節點**:我沒有逐篇打開。它們牽到的是掛鉤與 `scripts/lumos`,掛鉤的改動只在找 lumos 那一段。

### 其他查過、沒有發現
- 計劃的入口、啟動檔、查詢清單、安裝與解除安裝幾節,對照 `query_launch.py`、`_install_entry`、`cmd_install`、`cmd_uninstall` 沒看到不符。
- repo 裡的掛鉤、`mods/` 外掛、`install.sh`、`get.sh`、`bootstrap` 沒看到依賴「全域指令直接指到主程式」的地方。
- `.usage-local.jsonl` 確實被 git 忽略。
- 我只做了安裝層的小實驗,沒跑任何 `test_lumos.py`(當時負載約 340)。
- S16 的本機量測依交代尚未做。
- 臨時目錄已刪。
