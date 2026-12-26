# 共用說明(每一席都照這份)

你是外部第三方 code reviewer。這份 diff 是別人投稿的變更。逐 hunk 讀完整份指定材料、主動找洞。
repo 在 /Users/enzo/orca/workspaces/lumos-toolchain/slim-workspace(唯讀,工作目錄就是被審的那一版;可 Read/Grep 真代碼、跑測試子集 `python3.14 scripts/test_lumos.py -k <函式名片段>`)。

變更主題:這個 repo 的審查證據(governance/review-reports/)有 2 GB,每開一個 git worktree 就多 2 GB。這條分支讓
①新開的 worktree 由 scripts/hooks/post-checkout 自動用稀疏取出把「迴圈資料夾」都不放到磁碟(lumos evidence auto);用到時主程式入口已有的補取機制(前一個合併請求做的)自己放回來;
②lumos evidence slim / fetch / clone / check 四個指令,本體在 scripts/evidence_sparse.py 的 Tree;
③推送前第 13 道閘與雲端步驟「證據大小」:單檔 5 MB、整條分支新增合計 20 MB、證據以外總量 250 MB;
④舊提交(沒有補取模組)配上瘦的工作區時,提交前與推送前掛鉤擋下,切到舊提交時 post-checkout 把證據全放回;
⑤讀證據的指令持共享鎖,瘦身要獨占鎖。
設計在 docs/lumos-toolchain-knowledge/Projects/新工作區自動瘦身與證據上限_計劃.md(已過設計審;條款 S1–S23 與預期值表是必要行為)。

底線:不刪任何證據、不讓任何檢查安靜變鬆、判不出要明講(不能當通過)、使用者自己設過的稀疏取出不碰、既有完整工作區行為不變。踩到底線的都是重大。

機械已查:新增告警(ruff)rc0、狀態 clean,這類不用報。收成規則命中兩處,作者判誤報(獨立模組不能引主程式的 _sh_quote,而它就是 shlex.quote;測試檔自己寫的 JSON)。
已知並寫進計劃的限制(不用再報,除非你發現寫錯):主目錄切舊版時保護消失;手跑舊版 lumos 不提交時擋不到;不經過 lumos 自己讀檔擋不到;主目錄更新後才生效;Windows 沒實測;單檔與合計上限沒有單次放行。

## 輸出(直接寫在回答裡,不要寫檔;繁體中文)
- 第一個非空行:`severity: <這份報告最高等級>`(blocker/major/minor/clean)
- 每條 finding 用 `## F1 <一句話>` 開頭,下面依序:
  - 單獨一行 `severity: major`(或 blocker/minor),前後不加符號
  - 單獨一行 `blocking: 是` 或 `blocking: 否`(否 ↔ minor;是 ↔ major/blocker)
  - 單獨一行 `引句:「…」`:逐字出自指定的凍結材料、10 字以上、引句內不要再包「」、不要跨行、不含行首的 + 或 -
  - 單獨一行依據,四選一:`依據: E<證據包編號>`、`依據: rule:<規則代號或 Projects/<計劃>#S<n>>`、`` 依據: file: `路徑:行號` ``、`依據: repro: <指令>` 並緊接一個圍欄貼跑出的輸出
  - 問題:哪個具體輸入、走到哪一行、壞在哪;建議修法
- blocker/major 必須附當場跑過的最小重現(指令+輸出);附不出就標「未能重現」並降一級。
- 尾端 hook 附的圖譜固定席筆記要逐條(可分組)判這份 diff 會不會破壞它宣稱的行為或合約,判不影響也寫一句為什麼。
- 低嚴重度又講不出具體失敗場景的不要列;不要為了交差硬湊,沒問題就交 clean。最後一行總結最高等級與 blocking 條數;總結與其他地方不要再出現「severity:」開頭的行。

severity 判準:major=會做出錯的行為、破壞合約或損壞資料;測試能指出一個具體合理的改壞而照綠、且保護的是必要行為也是 major;照文件做會做錯或被擋是 major,措辭與精度是 minor。

## 紀律
- 不准改 repo 任何檔;不准在 repo 跑 commit/reset/restore/checkout/stash/sparse-checkout/worktree/config 寫入;不准跑會寫帳的 lumos 子指令(canary、code-loop pass、spec-origin --record、anchor approve、signoff 之類);不准帶 LUMOS_SKIP_* 執行任何東西;不准對這個 repo 跑 lumos evidence slim/auto。
- git 實驗在你自己的資料夾(下面 LUMOS-SEAT 那一層)造小 repo,一律 `git -C <那個目錄>`,設 GIT_CONFIG_GLOBAL=/dev/null;單一實驗 200 MB、60 秒以內;不准複製整個專案、不准整套測試、`-k` 子集一次一個。
- 刪檔指令一律寫成不含變數的字面絕對路徑(`rm -rf /private/tmp/.../cr-xxx`),不先 `cd` 到變數路徑再用相對路徑刪、不用 `目錄/*` 這種萬用字元刪內容、不用 `"$S/tmp"` 這種變數接路徑。做完只刪你自己那一層。要停程序只殺自己記下的 pid。
- 不要讀 governance/review-reports/ 底下別人的席報告與收貨紀錄。不要再開子代理。
