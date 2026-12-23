severity: major

## 發現

### F1:`lumos init` 在別的 repo 的掛鉤環境裡,會在不該啟用的地方啟用分段帳(修補引入)(題號 be-api-compat)
severity: major
blocking: 是
引句:「r = _lens_git(root, "rev-parse", "--show-prefix")」
依據: repro: 用 `GIT_DIR=<別的 repo a>/.git`,分別在「不在 git 裡的資料夾」和「repo b 的子資料夾」跑 `python3.14 <舊或新>/scripts/lumos init --no-hooks --name p`
```
old init plain   → 沒有「分段帳已啟用」,沒有 docs/.ledger,沒有任何帳檔
new init plain   → ✓ 分段帳已啟用 … 產生 docs/.ledger/FORMAT 與四本帳檔
old init b/sub   → 沒有啟用
new init b/sub   → ✓ 分段帳已啟用 … 產生 docs/.ledger/FORMAT 與帳檔
```

- **原因**:修補拿掉了 `_ledger_enable_blocked` 的 `rev-parse --show-prefix` 和 `_ledger_enable` 的 `status` 這兩處 `unset=`,改靠 `cmd_ledger` 入口清環境變數。
- **漏掉的呼叫端**:`_scaffold_project`(`lumos init`)直接呼叫 `_ledger_enable(root)`,不經過 `cmd_ledger`。
- **走到哪裡出錯**:只帶 `GIT_DIR` 時,git 把目前資料夾當工作樹,`--show-prefix` 回空字串、離開碼 0。「不在 git 裡」和「只支援 repo 根」兩道擋下都失效。
- **違反什麼**:計劃預期值表的 S23「不在 git 儲存庫裡跑 `lumos init` → 沒有 `docs/.ledger`、沒有舊帳」,以及〈做法〉「舊帳不在 repo 根的 `docs/` 時不支援啟用」。
- **觸發條件**:比較窄,要在帶著 `GIT_DIR` 的環境裡跑 `init`(附加工作樹的掛鉤、在掛鉤裡跑的測試或腳本)。這正是本次修補要處理的那種環境。
- **修法**:把那兩處的 `unset=_ledger_inherited(root)` 加回來,或讓 `_ledger_enable` 自己在入口處理。另補一條「帶別人的 `GIT_DIR` 跑 `init`」的測試;新增的測試只走 `ledger enable`,抓不到這條。
- **筆記**:`Systems/分段帳.md` 寫「問 git 都帶 `_ledger_inherited` 給的清單」,這兩處現在不符。
- **歸因**:有證據的修復回歸(修前 ebc903a73 不啟用,修後 8d856d1e 啟用)。

### F2:相對的 `GIT_WORK_TREE=.` 會讓別的資料夾被當成「專案自己指定的」,誤報少分段
severity: minor
blocking: 否
引句:「os.path.realpath(Path(root) / tree) == os.path.realpath(root):」
依據: repro: `GIT_DIR=<a 的絕對路徑>/.git GIT_WORK_TREE=. lumos ledger cat canary --repo <不在 git 裡、自己有帳的資料夾>`
```
old → rc=0 {"mine":1}
new → rc=2 ⚠ 分段帳有問題:git 裡有、磁碟上沒有 1 個分段(例 docs/.ledger/canary/…-aaaaaaaa.jsonl)
```

- **原因**:相對路徑是接在 `root` 後面解的,`.` 對任何 `root` 都會相等,於是只清臨時索引,拿 a 的檔案清單來比。
- **實際影響**:方向是多擋,不會放行。我實測 `git --git-dir=.git --work-tree=. commit` 的掛鉤確實拿到 `GIT_WORK_TREE=.`;但要出事還需要 `GIT_DIR` 是絕對路徑(兩個都相對時 git 找不到儲存庫,判得對),所以很窄。
- **修法**:例外只認絕對的 `GIT_WORK_TREE`,或再確認 `GIT_DIR` 解出來的東西跟這個 `root` 有關。
- **歸因**:有證據的修復回歸。

### F3:專案只靠 `GIT_DIR`(沒設 `GIT_WORK_TREE`)指到儲存庫時,少分段仍然安靜放行
severity: minor
blocking: 否
引句:「if tree and os.environ.get("GIT_DIR") and not os.path.lexists」
依據: repro: 把 `.git` 搬到別處、刪掉一個已提交的分段,用 `GIT_DIR=<store> lumos ledger cat canary --repo <專案根>`
```
old → rc=0 {"old":"c-dironly"}
new → rc=0 {"old":"c-dironly"}
```

- **原因**:只設 `GIT_DIR` 時,git 把目前資料夾當工作樹,這也是「專案自己指定」的一種寫法。例外條件要求兩個變數都在,所以全部清掉,結果變成「不在 git 裡」。
- **邊界**:上一輪點名的是兩個變數都設的情況,那個已修好;這是同一族剩下的一種。筆記的「不適用」寫「自己用環境變數指到儲存庫的」,範圍比程式寬。
- **歸因**:有證據的原有漏查(兩版結果相同)。

## 核對三問

**① 原問題的修復效果有什麼行為證據?**
- **少分段照樣擋**:專案沒有 `.git`、兩個變數都指到自己時,刪掉分段後修前 rc=0(放行),修後 rc=2。絕對路徑、相對路徑(`../store` 加 `.`)、捷徑三種都一樣。
- **`ledger` 指令看 `--repo` 那個 repo**:`-k t_lsplit_foreign_git_env` 在修後 10 過 0 敗。把新測試放到修前程式上跑是 8 過 2 敗,紅的是 S14(比兩個提交)和「專案自己靠變數指到儲存庫」。S12(啟用)在修前本來就綠。
- **筆記的不適用條件**:跟程式大致一致,例外見 F1、F3。

**② 正常、錯誤與相鄰路徑是否仍成立?**
- **仍成立**:只有 `GIT_WORK_TREE` 的一般 repo、帶別人的 `GIT_DIR` 加 `GIT_INDEX_FILE`、附加工作樹裡 `git commit -- <路徑>` 的掛鉤(少分段照樣擋,兩版相同)、`GIT_WORK_TREE` 指到別人。
- **不成立**:`lumos init` 這條相鄰路徑(F1),以及相對的 `GIT_WORK_TREE`(F2)。
- **入口清掉環境變數之後**:`cat`、`check`、`enable` 後面的路我沒找到受影響的地方。
- **沒驗到**:`root` 是指定工作樹的子資料夾、且沒有 `.git` 的情況我只讀了程式,沒實跑。依程式會全清,跟修前相同。

**③ 新發現的案例在修前、修後各是什麼結果?** F1 修前不啟用、修後啟用。F2 修前 rc=0、修後 rc=2。F3 兩版都是 rc=0。

## 證據包逐筆

- **E40a01d1b51b1**(2161):開了立刻 `os.close`。誤報。
- **E233b1db79605**(2212):是類別定義那一段。誤報。
- **E3f8f4fdab723**(2392):是 `open` 方法的定義與說明。誤報。
- **Eea502162f613**(2398):把檔案把手交給呼叫端;先讀分段才開舊帳,錯誤路徑不會留沒關的檔。誤報。
- **Ec354124f4356、Ee70c93774857、Ea2996c2fd657**(2431、2453、29494):都用 `with`。誤報。
- **E2abfe4459f26**(2860):關管線後把標準輸出改指到空裝置,程序隨即結束。誤報。
- **E714349a4d28b**(36754):下面緊接 `with fh_cm`。誤報。
- **Efd5da2dd1c6e、E876b46d7022a**(py-eventloop、py-external):本次修補沒有非同步碼。對外呼叫只有 git 子程序,走既有的 `_lens_git`,有逾時。

## 圖譜固定席

這次修補只動 `scripts/lumos` 的分段帳區、`Systems/分段帳` 筆記和一支測試。以下按名單分組判斷,依據是修補差異的範圍,沒有逐篇開筆記全文。

- **推送前掛鉤與代碼審那組**:code-loop守衛main-direct盲區、bound-tests-gate、pitfalls-code-loop、guard-kill、anchor-integrity、risk-tiered-review、推送前一次列出全部擋下原因、雙向門放行、逃逸自動記。不影響;掛鉤沒改,讀帳路徑在一般掛鉤與附加工作樹下實跑結果不變。
- **帳本讀者與寫者那組**:autonomous-loop、審查帳離線統計、loop-convergence-recording、cross-family-audit、design-loop、canary-audit、reversibility-governance-ledger、治理帳例行紀錄分流、卷證壓縮存放。不影響;讀寫順序與格式沒動,只改問 git 時帶哪些環境變數。
- **安裝、生命週期那組**:lumos-cli-lifecycle、slim-get、slim-install、slim-uninstall、lumos-deinit、公開精簡版。`lumos-cli-lifecycle` 涉及的 `init` 受 F1 影響;其餘不影響,安裝與卸載的程式沒動。
- **指令讀取與守衛那組**:lumos-cli-read、cochange-guard、lumos-refcheck、check-r-guard、check-t-sentinel、doctor-irreversible-hint、節點範圍與索引守衛、core-invariant-baseline、judge-severity-gate、授權與歸屬。不影響;這些功能的程式沒改。
- **測試那組**:測試假綠形態、測試執行器、arch-alignment-lens、test-quality-handbook。不影響;新增案例用真 git 與行為斷言,缺口是沒蓋 `init`(F1)。
- **其餘計劃節點**:派工鏡頭、回頭重讀指紋、規格類、收斂與撤不做清單類、推播、引用座標、異常派工單、末輪修補複看、前端知識、test-layers、刪除傳播守衛、CSharp誠實層、規格閘。不影響;這次修補沒碰它們的程式路徑。
- **帳本拆成分段檔_計劃**:受影響,違反 S23(F1)。

整篇最高等級是 major,來自 F1 一條;另有兩條 minor。實驗只在我自己的臨時目錄做,做完已刪掉那一層,repo 的 `git status` 跟開場時一樣。

模型 ID:claude-sonnet-5-6
