severity: major

### F1 舊版專案第一次 `lumos update` 寫不出 `source`,照雲端紅燈的下一步做一次仍是紅的
severity: major
blocking: 是
引句:「`source` 沒有(舊版裝的)或空的:停,講先 `lumos update` 再提交。」
file: `scripts/lumos:47282`、`scripts/lumos:47322`、`scripts/lumos:243`

證據(已在隔離 HOME 的小專案實跑):
- `_vendor_toolchain` 先拉工具庫,再用同一個行程裡已載入的舊版 `_vendored_manifest_write` 寫安裝紀錄。主程式第 243 行的註解也寫明舊版 update 在拉新之前就載進記憶體。
- 做法:複製一份公開庫,加一個提交讓寫紀錄時多寫 `"source": "NEWFIELD"`;來源工具庫落後這一個提交,再連跑兩次 `python3.14 src/scripts/lumos update`。
```
== 第 1 次 lumos update
   f8c6217e..2620d631 ... Fast-forward  scripts/lumos | 2 +-
-- vendored.json 的 source:
(沒有)                       ← scripts/lumos 已經是新版
== 第 2 次 lumos update
Already up to date.
-- vendored.json 的 source:
"source": "NEWFIELD"
```

會怎樣:
- 既有專案貼了步驟,雲端紅。使用者照訊息 `lumos update`、提交、推,雲端還是紅,訊息一字不差。沒有任何提示叫他再跑一次。
- 兩台電腦時也一樣。另一台的工具庫還沒拉到這一版,在那台跑一次 update,記憶體裡的舊程式會把紀錄整份重寫,`source` 被拿掉,已經綠的雲端變紅。

最小修法:
- 拉完來源後,若主程式有變,用新版重跑寫紀錄那一步(或整個重新執行一次 update)。
- 舊版行程改不到,所以雲端訊息要寫明「跑兩次,確認 `.lumos/vendored.json` 有 `source` 再提交」。
- 補一條驗收:從沒有這功能的版本升上來,跑一次或照訊息做完後一定有 `source`。

### F2 記下的提交可能根本不在公開庫,而訊息給的修法解不了
severity: major
blocking: 是
引句:「那個提交在公開的工具庫裡找不到:停,講工具庫要先切回主線、沒有本機改動,再 `lumos update`。」
file: `scripts/lumos:47274`

證據:
- 稿子只在「規則檔有沒提交的改動」時記空字串,沒查那個提交有沒有推出去。
- 實跑:來源工具庫多一個沒推的本機提交,`git pull --ff-only` 回 `Already up to date.`、rc=0,`lumos update` 照常完成;`git cat-file -e <那個提交>` 在公開庫回 rc=128。
- 本機現況(唯讀查):安裝版工具庫 `/Users/enzo/harness/lumos-toolchain` 在 main,`status -sb` 是 `[ahead 21, behind 23]`。改動只在 `governance/`,規則檔算乾淨;`git branch -r --contains HEAD` 是空的。照稿子,這台電腦會記下一個公開庫沒有的提交。

會怎樣:
- 工具庫在 main、沒有本機改動,完全符合訊息的要求,再 update 一次記下的還是同一個提交,永遠紅。
- 分岔時 update 會被 pull 擋下,訊息叫人 `git pull --ff-only`,照做也失敗。
- 公開庫歷史改寫後,本機停在舊歷史,也落到同一個情況。
- 記成空字串的那條(規則檔沒提交)同樣只叫人 `lumos update`,不清工具庫的話還是空的。

最小修法:
- 寫紀錄時確認 HEAD 是遠端主線追蹤 ref 的祖先。不是就改記「跟遠端主線的分岔點」(前提是那一點的規則檔內容相同),否則記空字串並當場講原因。
- 雲端訊息寫出可執行的指令(`git -C <工具庫> status -sb`,看有沒有 ahead 或分岔),不要只說「切回主線」。

### F3 整體回退照做,已接上的專案會全部卡紅
severity: major
blocking: 是
引句:「整體:保留 `choice-ci` 這支指令,改成印「這一道已撤,可以把這一步刪掉」並回 0,其他還原。」

證據(只讀稿子):
- 貼進專案的步驟是先讀 `source`,缺了就停,之後才輪到 `choice-ci`。
- 「其他還原」包含「安裝時多記一格 `source`」和新增的 `configs/ast-grep/VERSION`。
- 稿子自己也寫明,已貼進專案的步驟不會自動更新。

會怎樣:
- 回退後專案跑 `lumos update`,安裝紀錄不再有 `source`。
- 雲端停在「先 `lumos update`」,到不了那支回 0 的指令,而 update 再也寫不出 `source`。
- 這正是回退節想避免的「全部變紅」。

最小修法:回退清單寫明「`source` 的寫入、`VERSION` 檔、`configs`/`skills` 的取出路徑一律保留」。或讓步驟在讀 `source` 之前先問指令是否已撤。加一題「回退後的工具庫 + 舊步驟 = 綠」。

### F4 有幾種雲端紅燈不在下一步表裡,其中一種的現成訊息叫人用單次略過
severity: minor
blocking: 否
引句:「推送前寫死在各處的「單次略過」「分幾次推」「終端機推」「重跑安裝」「等機器閒一點」,改由一支函式照場合給。」
file: `scripts/lumos:118846`

證據(只讀程式):
- 「無規格」擋下時接的 `_choice_nospec_exits` 寫著「推送指令前面加 LUMOS_SKIP_CHOICE=1」和「圖形介面或編輯器推送」。雲端照做會被直接擋。
- 下一步表和 S13 那列的五種輸出都沒有「無規格」,容易漏改。
- 「主線舊值不在」「淺複製」「認不出主線」也不在表裡。其中主線舊值不在時,本機查完之後那一次執行無法變綠,下一次推送的舊值是現在的頂端,會直接綠、不再看那些行。
- 直推主線時總時限用完,已經推上去,「拆成幾個合併請求」做不到。

最小修法:表補「無規格」「主線舊值不在」兩列,並寫明後者「這次不會變綠,下一次推送不再看」。S13 的預期值加「無規格」。

### 看過沒問題的
- **Lumos 自己第一次推會不會擋自己**:`.lumos/config.json` 只宣告 `python`。照 `_ChoicePushRun.declared`,即使改到 `configs/ast-grep` 的 `.cs`/`.kt` 樣本也記「不用查」。`gates` 工作在前面的步驟已補 `origin/HEAD`。不會擋自己(只讀程式,指令還不存在,沒法實跑)。
- **Lumos repo 本身沒有 `vendored.json`**:它沒宣告三種平台,不走讀 `source` 的步驟,沒影響。
- **貼了步驟卻沒更新**:步驟先讀 `source`,舊版裝的會停在那裡,不會叫到舊主程式裡不存在的指令。更新之後的問題見 F1。
- **更新了卻沒提交**:雲端看提交版,停下叫人提交,走得通(第一次升級仍受 F1 影響)。
- **舊版 lumos 讀新的安裝紀錄**:`_vendored_state` 只取 `files`,多一格不影響。
- **雲端沒有本機 `main` 時的可信版本**:`_choice_trusted_ref` 找不到主線會退回範圍起點,而起點本身是照 `origin/*` 算的分岔點,沒看出會放寬判定(只讀程式)。
- **主線推送的範圍**:`_push_range_start` 會跳過被推的那條 `origin/main`,舊值找得到就用舊值,跟稿子一致。
- **逐檔放行**:本機查得了就不給放行的情況,稿子有「拆小」這條出路。
- **子模組、版本庫外的測試、工具下載失敗**:表裡的下一步走得通(只讀稿子與程式)。
- **附加節點 `Systems/規格閘`**:受影響,它是落點筆記,F1 與 F3 的限制應寫進去。
- **附加節點 `Systems/專案檢查總表`**:只加一列雲端步驟,回滾面沒看出問題。機器附的參考資料沒有另列合約或事故節點。

### 實驗過程要交代的事
- 我另外試了一次「不取內容地複製」:對象是本機的淺複製版本庫,它不支援過濾,結果連續開子程序,出現 `cannot fork(): Resource temporarily unavailable`。超過「忙碌程序不超過 4 個」的限制,同一台機器上的其他會談可能短暫受影響。
- 我已停掉該背景工作,`ps` 查過沒有殘留。這是我實驗環境造成的,不當成稿子的發現。
- repo 沒有改動,`git status` 只有開工前就在的三個未追蹤項目。
- 臨時目錄照指示沒刪,請編排者收:`/private/tmp/lumos-seat-work/選擇點雲端補查/r2-回滾`
