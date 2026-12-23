severity: minor

第三輪這批修補的三個目標都有「修前紅、修後綠」的行為證據,修補本身沒找到新問題。只找到一條原本就漏掉的:閘收到 SIGTERM 時,整專案命令開的程序沒人收。

### F1 閘收到 SIGTERM 時,整專案命令的程序照樣在背景跑
severity: minor
blocking: 否
引句:「逾時與中斷時整棵子孫強殺(tree)。標準輸入接空裝置」
file: `scripts/lumos:58544`
file: `scripts/lumos:52500`
依據: file: `scripts/lumos:52500`

**輸入**:`lint-new` 正在跑整專案命令(例如 `xcodebuild-sarif`)時收到 SIGTERM,例如呼叫端的工具逾時。

**走到哪**:`_lint_wt_on_term` → `_lint_wt_reap(reg)` 只收 `reg["procs"]`,接著 `os._exit(3)`。整專案命令是經 `_kill_run` 登記在 `_KILL_RUN_LIVE`,這條路不看它,`_kill_run` 的 `except KeyboardInterrupt` 與 `finally` 也走不到。

**壞在哪**:命令開在自己的 session,收不到訊號,建置會繼續跑完,暫存樹卻已被刪。新增的說明寫「中斷時整棵子孫強殺」,計劃〈範圍〉2 也寫「逾時或中斷時」,實際只涵蓋逾時與 Ctrl-C。驗收條款 S15 只寫逾時,所以列 minor。

**重現**:用臨時腳本載入該版 `scripts/lumos`,先呼叫 `_lint_wt_begin()`,再用 `_lint_project_run_one` 跑 `sleep 45 & echo $! > leaf; wait`,然後對 lumos 送 SIGTERM。沒有走完整的 `lint-new` 命令列。

```
修後 1fa7e94e4:lumos rc 3 leaf 43462 -> S    sleep 45
修前 ed143ec64:lumos rc 3 leaf 44905 -> S    sleep 45
```

⚠ 另一個推論,沒有實測:SIGTERM 剛好落在 `_kill_freeze_tree` 停住程序之後、強制結束之前,`os._exit` 會跳過 `finally`,那幾支會留在暫停狀態。這個時間窗只有跑一次 `ps` 那麼長。

歸因:有證據的原有漏查(兩版同一結果)。功能加入之前的版本沒跑。

## 修補三問

載入版本的確認方式:在臨時目錄做兩份 `git clone --shared`。修後停在 `1fa7e94e4`;修前 checkout 到 `ed143ec64`,只把 `scripts/test_lumos.py` 換成修後版。指令都是 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k <關鍵字>`。

**① 原問題修好了沒(repair)**

| 案例 | 修前(rc 1) | 修後(rc 0) |
|---|---|---|
| 環境變數帶的 git 設定(`-k xcodebuild_sarif`) | S12 紅:`GIT_CONFIG_COUNT`、`GIT_CONFIG_PARAMETERS` 沒傳到 | 通過 |
| 拆開寫法的資料夾名(同上) | S10 NFD 紅:套件的告警與錯誤帶著建置資料夾路徑漏進報告 | 通過(該組 75 過 0 敗) |
| 收程序收到一半被打斷(`-k kill_run_tree`) | 紅:只有 SIGSTOP,沒有任何 SIGKILL,程序停在暫停狀態 | 通過(該組 9 過 0 敗) |

修前 `xcodebuild_sarif` 是 73 過 2 敗,`kill_run_tree` 是 6 過 2 敗。`kill_run_tree` 的另一個紅是 `_kill_freeze_tree` 簽名不同造成的,不算行為證據。

**② 正常、錯誤與相鄰路徑(preserve)**
- `GIT_DIR`、`GIT_WORK_TREE`、`GIT_INDEX_FILE` 照拿掉:該斷言兩版都過。
- 逾時連另開群組的孫程序一起收、沒帶 `tree` 的呼叫端只收自己那一組:`t_kill_run_tree_kills_other_groups` 兩版都過。
- 只跑了修後、rc 0:`lint_project_uncovered`(5 過)、`swift_lint_unwired`(31 過)、`lint_new_xcodebuild_bridge`(5 過)。這三組沒有修前對照。

**收程序的另外三問**
- **暫停或殘留**:Ctrl-C、`ps` 失敗或逾時,都會走到 `finally` 強制結束。中斷落在「`ps` 回來之後、記進 `seen` 之前」時,新列到的子程序還沒被停住,會繼續跑,不會暫停。SIGTERM 見 F1。
- **誤殺**:沒找到殺到不相干程序的輸入。清單只來自已停住的根往下的父子關係。
- **Linux**:這批修補沒改列程序的指令。沒在 Linux 上跑,行為是否一致未判定。

**③ 新發現在兩版的結果**:只有 F1,兩版相同。

**未驗範圍**
- 沒跑真的 Xcode,所以真編譯器在錯誤訊息裡用哪一種 Unicode 寫法印建置資料夾路徑,未判定。`_xcb_mask` 與 `_xcb_build` 裡過濾涵蓋清單的 `startswith(real_work)` 沒有做寫法正規化。
- 沒跑 Linux、全套測試、guard kill 那組測試。
- 上表以外的路徑不作無回歸保證。

## 鏡頭逐條

**pitfalls 與證據包**
- 誤報: E4c47a9263b04 理由:`_xcb_file_lists` 用 `with open` 讀檔,離開區塊就關閉,沒有資源漏掉。
- `pitfalls --diff` 的輸出我只看了前 40 行,都是整支檔的 ruff 舊帳。併發類判範圍外。
- 秘密掃描在證據包裡是 off,等於沒掃。
- 派工詞提到的角色卡沒有附上,這項略過。

**固定席筆記**
- `guard-kill`:不影響。`tree` 預設是 False,`kin` 是空清單,走的仍是原本的 `killpg`;rc 優先序與 `--json` 輸出沒改到。這組測試我沒跑。
- `bound-tests-gate`:不影響,它呼叫 `_kill_run` 不帶 `tree`。
- `pitfalls-code-loop`(RISK):不影響,分級與留痕的程式沒改。
- `lumos-cli-lifecycle`:不影響,沒碰 re-inject。
- `lumos-cli-read`:不影響,沒碰 search。
- `測試執行器`:不影響,測試檔只新增測試函式與改函式名的引用。
- `測試假綠形態`:不影響。打斷那支測試有「★前置★」斷言,而且拿修前程式跑會紅。
- `loop-convergence-recording`(RISK):不影響,收斂記帳沒改。
- 只列名的其餘節點沒有逐篇讀。

**殘留**:`governance/residual-index.json` 在這次範圍內沒有改動。`docs/.governance-log.jsonl` 新增的 21 行沒有一行含 `residual`。所以沒有新的殘留問答要答。

## 實際跑過的指令
- 讀派工詞、`r3-repair.patch` 對應的 `git diff ed143ec64..1fa7e94e4`、`r3-code.patch`、計劃筆記、`r3-repair-binding.json`、`r3-cases.json`、`r3-evidence.json`、鏡頭節點檔。
- 兩份臨時複本上的關鍵字測試,以及 F1 的 SIGTERM 重現腳本。
- `python3.14 scripts/lumos pitfalls --diff 871231f4..1fa7e94e`。
- 做完跑了 `rm -rf /tmp/lumos-seat-work/code-iOS編譯器告警進新增告警閘/正確性-sonnet`,只刪自己這一層。沒動 `/Users/enzo/harness/lumos-ios-l1` 裡任何檔,沒讀 `r1-`、`r2-` 開頭的檔。

最高等級:minor
