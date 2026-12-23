severity: clean

沒有「跟專案既有做法不一樣」的發現。

## 三問

**1. 分層與依賴方向:對齊**
- `scripts/lumos:88556` 只在既有的 `_git_foreign_env` 呼叫上加 `errors="replace"`。呼叫者、被呼叫者和所在的層都沒變。
- `scripts/test_lumos.py:127591` 起的 `t_lint_new_xcodebuild_real` 走的仍是 `_csg_declare` 加 `_csg_verdict`,和同組的閘測試一樣,沒有跨層直呼內部函式。

**2. 命名與錯誤處理:對齊**
- `errors="replace"` 是守衛測試 `t_every_text_mode_git_call_tolerates_undecodable_output`(`scripts/test_lumos.py:15962`)要求的統一寫法。
- 沒裝工具時印一行「略過」、仍跑一條真斷言、然後 `return`。鄰居也是這個形狀:
  - `_swiftlint_real`(`scripts/test_lumos.py:127134`)
  - detekt 那支(`scripts/test_lumos.py:148680`)
  - ast-grep 那批(`scripts/test_lumos.py:146563`)

**3. 第二種做法:沒有引入**
- `_ktpack_sg` 的註解(`scripts/test_lumos.py:144874`)寫明 `_SrcOnly` 專指缺來源 repo 的產物。這次把「沒有 Xcode」移出跳過通道,方向和它一致。
- 這次比鄰居多做一步:沒工具時照樣跑閘,驗它回「環境不可用」或「沒檢查到」。用的是既有的 helper,不是新機制。
- ⚠ 交編排者(不算 finding):圖譜裡兩條教訓對「沒裝工具怎麼辦」寫得不一樣。
  - `docs/lumos-toolchain-knowledge/Systems/secret-scan.md:50` 寫「沒裝工具一律 raise _SrcOnly」。那裡成立的前提是 CI 會裝 gitleaks(同檔第 52 行,`.github/workflows/ci.yml:146`)。
  - 新寫的 `Systems/pitfalls-lint-adapter.md:64` 說走跳過通道會判紅,應改驗不靠工具的斷言,但沒點出「CI 裝得了的工具」這個分界。
  - 這是既有筆記之間的落差,不是這份 diff 的程式引入的。要不要在 `[不適用:]` 補一句「CI 會裝的工具照裝」,由編排者決定。

不對齊共 0 條,其中 major 0 條。

## 這輪特別要看的四點
1. **沒有 Xcode 那條斷言**:它要求狀態是指定值、`new` 為空,且理由文字含「找不到 xcodebuild」或「建置失敗」。閘若沒跑而回乾淨,狀態對不上,會紅。這次沒有另外改壞程式驗證。
2. **Linux**:用拿掉 `xcodebuild`、`xcrun` 的 PATH 模擬,走到「環境不可用」,1 過 0 敗。沒在真的 Linux 上跑;程式在 `ok` 為假時不呼叫 `xcodebuild -list`。
3. **只有命令列工具的 Mac**:用 `DEVELOPER_DIR=/Library/Developer/CommandLineTools` 模擬,走「沒有 Xcode」分支,1 過 0 敗。
4. **其他真工具測試**:用 `which` 搜過一輪,swiftlint、detekt、ast-grep、dart、pwsh 缺工具時都是印一行後繼續或 `return`。看到因缺工具丟 `_SrcOnly` 的只有 `ssh-keygen` 那支(`scripts/test_lumos.py:203099`),它這次沒改。gitleaks 與 oasdiff 的各支呼叫端沒有逐一打開看。

## 固定席筆記
- **`lumos-cli-lifecycle`、`lumos-cli-read`、`bound-tests-gate`、`guard-kill`、`design-loop` 的合約行**:這次改動沒碰重注入、search 過濾、代碼審閘、guard kill、處置閘的程式路徑,沒有影響。
- **`測試假綠形態`(修 bug 的釘要有前置斷言證明現場成立)**:新分支的斷言比對了閘給出的理由文字,能分辨走到的是哪條路。
- **`reversibility-governance-ledger`、`pitfalls-code-loop` 與只列名的節點**:只看了清單,沒逐篇開。就這兩處程式改動的範圍,我沒看到牽連。

## 實際跑過的指令
- 讀審材 patch 與固定席清單,對 `scripts/test_lumos.py`、`scripts/lumos`、`ci.yml` 與相關筆記做 `grep`、`sed`。
- `python3.14 scripts/lumos search "真工具 沒裝 略過 跳過"`
- `-k t_lint_new_xcodebuild_real`,分別用 noxc PATH 和命令列工具的 `DEVELOPER_DIR`,各 1 過 0 敗。
- `-k t_every_text_mode_git_call`,7 過 0 敗。

沒跑完整 Xcode 的真建置,沒開模擬器。沒有建 `/tmp/lumos-seat-work/code-ios-l1-ci-fix/架構對齊-sonnet/`,所以沒有東西要刪。`/Users/enzo/harness/lumos-ios-l1-cifix` 目前的 `git status` 有 `docs/.governance-log.jsonl` 已改、`governance/review-reports/code-ios-l1-ci-fix/` 未追蹤;我沒手動改任何檔,收貨時請確認這兩項是預期的。
