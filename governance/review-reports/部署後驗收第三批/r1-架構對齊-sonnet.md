severity: major

## 1. 分層與依賴方向:對齊

- 收工比對放在原鉤子檔,和現在的做法一樣。
  - 鉤子本身讀待驗收檔、讀收據(`_read_receipts`),寫入走同一個快取目錄 `sh._cache_dir_under_home("deploy-verify", ...)`,對照 `scripts/hooks/claude/deploy-verify-hook.py:1303`。
  - 擋下記帳走 `_record_block` 呼叫 `lumos deploy-verify --record-stop-block`(`scripts/hooks/claude/deploy-verify-hook.py:1725`)。
  - 計劃只在這個入口多收一個 `--count` 之外的數字參數,方向不變,沒有鉤子匯入主程式。
- 「把剩餘秒數算法與寫待驗收那段抽成模組層函式」放在同一支鉤子檔內,不抽到共用模組。這符合 `Systems/hook信任邊界` 的分流(鉤子之間不互相載入)。
- 抽出的剩餘秒數算法就是現有的 `_left`(`scripts/hooks/claude/deploy-verify-hook.py:1026`,不帶 1 秒下限)。它沒有另做第三種預算算法。
- 快照新增 `UserPromptSubmit` 事件,和 `scripts/hooks/claude/stop-lint-hook.py:542` 同形,事件註冊走 `scripts/merge-claude-settings.py:133`(HOOK_BUDGET)與 `:270-328`(各事件註冊),形狀相同。
- 設計裡有兩件事我判不準,標 ⚠ 交編排者:
  - 計劃要讓鉤子自己寫一份快照檔,內含 `prompt_id`。`scripts/hooks/claude/stop-lint-hook.py:254` 已經有 `stop-turn/<會談>` 的回合起點紀錄。計劃讀的是自己的檔,沒跨鉤子讀對方的私有格式,結構上合理。但「兩支鉤子各存一份回合編號」是否算重複,要看編排者怎麼定。我不硬判。
  - 計劃的收據新欄位 `revisions` 由 `scripts/lumos` 寫,鉤子讀。這個方向和現在鉤子讀收據(`_read_receipts`)一樣。但版本註記要怎麼取,鉤子與 `scripts/lumos` 各寫一份,計劃沒提任何守衛讓兩邊對齊。
- 計劃的「不加預算(維持 15 秒)」與預算表 `scripts/merge-claude-settings.py:133` 一致。

## 2. 命名與錯誤處理:大致對齊,有一條 minor

- 寫檔方式對齊:暫存檔加 `os.replace`,對照 `scripts/hooks/claude/stop-lint-hook.py:259-262`;附加寫入用 `O_APPEND|O_NOFOLLOW`,對照 `scripts/hooks/claude/deploy-verify-hook.py:1309`。快取目錄走 `_cache_dir_under_home` 再過 `_stop_dir_ok`,也一樣。
- 失敗放行與存活事件的做法一樣:一律 `mark("error"|"timeout", ...)` 後結束碼 0,對照 `scripts/hooks/claude/deploy-verify-hook.py:1312`、`:1730`。
- 命名沿用 `via`、`cluster_key`、`revisions`、`.snap.json`。現有檔是 `<會談>.pending.jsonl`,字尾樣式一致。
- 一處不一致:子程序進入旗標用命令列 `--snapshot`。專案現有的自我重啟做法用環境變數,見 `scripts/hooks/claude/memory-sweep.py:882`(`_CHILD_ENV`)與 `:890`。

  引句:「`__main__` 在讀標準輸入之前先看命令列有沒有 `--snapshot`,有就走快照、不讀標準輸入」

severity: minor
  blocking: 否

## 3. 第二種做法:有兩條不對齊,其中一條是 major

**(a) 鉤子開背景子程序、不等它。**
- 專案裡所有 `Popen(... start_new_session=True)` 都在同一次鉤子內等結果、逾時就殺整個群組:
  - `scripts/hooks/claude/deploy-verify-hook.py:1066`
  - `scripts/hooks/claude/stop-lint-hook.py:450`
  - `scripts/hooks/claude/memory-sweep.py:890`(`communicate(timeout=limit)`,逾時 `_kill_tree`)
- `grep Popen|start_new_session|detach` 沒有任何「鉤子叫起來就結束、子程序脫離存活」的前例。計劃自己也承認「鉤子被砍不會連帶砍它,它最多再跑 30 秒」。
- 鄰居有「鉤子結束時不留殘留程序」的做法,而 `memory-sweep` 的外層看門就是為此設計的。

引句:「背景子程序:用同一支鉤子檔、帶內部旗標 `--snapshot` 與 {會談編號, 回合編號, repo 根} 三個參數叫起來,自成一個程序群組、標準輸入接空、輸出丟掉;鉤子叫起來就結束(不等它)。」

severity: major
blocking: 是

**(b) 鉤子連叢集。**
- 現有守備邊界寫在 `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md` 的 WHY:「鉤子只開兩種不連叢集的 kubectl(讀本機設定、本機組 kustomize)」,且 `[test:t_deploy_hook_local_only_budget]` 綁了它。理由是用戶端試跑會連 API 伺服器,AKS 憑證外掛還可能在鉤子裡觸發登入。
- 計劃在鉤子(含收工那次,在 15 秒預算裡同步讀)新增 `kubectl --context ... get deployment -o json` 連叢集。
- 計劃只在〈實務隱患〉改了「收工那次只讀本機快取」的說法,沒處理這條 WHY 與綁定測試,也沒說明為何現有理由(憑證外掛觸發登入)在這裡不成立。這是第二種做法,要翻掉一條既有決策。
- 證據:`scripts/merge-claude-settings.py:132`(註解「命中時最多開幾個不連叢集的 kubectl」)。

引句:「子程序讀:每個目標一次 `kubectl --context <叢集代號> -n <namespace> get deployment -o json`,單次逾時 8 秒,整個子程序 30 秒」

severity: major
blocking: 是

## 4. 落點:合理,有一個小提醒

- 計劃的 `lands_in` 只寫 `Systems/部署後驗收`。這篇現有 140 行,管 `scripts/lumos` 與 `scripts/hooks/claude/deploy-verify-hook.py` 兩支檔,責任範圍已涵蓋「記錄部署的鉤子、收工對收據並擋下」。新機制是同一支鉤子的新事件,不另開節點是對的。
- 小提醒:該篇的 WHY(上面第 3 點 b)與 `scripts/merge-claude-settings.py:132` 的預算註解都要同步改。計劃〈範圍〉第 5 項只提到註解與負責範圍,沒點名要改那條 WHY 與它綁的 `t_deploy_hook_local_only_budget`。這是文件同步的疏漏,不算落點錯誤。

不對齊共 3 條,其中 major 2 條。

- 背景脫離子程序:major。
- 鉤子連叢集、翻掉既有 WHY 與綁定測試:major。
- 內部旗標用命令列而非 `_CHILD_ENV` 環境變數:minor。

另有兩處我沒硬判,留給編排者:第 1 問的回合編號重複存放,以及版本註記取法在鉤子與主程式各寫一份、缺守衛。
