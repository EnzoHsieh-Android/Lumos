severity: minor

上一輪六條重大問題(P1–P6)的修補我沒有找到重大缺陷。下面 6 條都是 minor。

## 1. 「建置前先刪」的守衛只查 Info.plist 有沒有被忽略,同資料夾的追蹤檔照刪

severity: minor
blocking: no

- 輸入:`app` 是 `Stubs/Fake.app`,`.gitignore` 寫 `Info.plist`(或 `*.plist`),同資料夾有追蹤中的 `keep.txt`。
- 結果:開跑前檢查放行,`rmtree` 把整個資料夾刪掉,`keep.txt` 在工作目錄消失。隨後 judge 以「工作目錄有改動」回 2。按功能跑時,該資料夾裡沒提交的修改會直接不見。
- 前提是設定指錯,且忽略規則剛好只蓋到 Info.plist,很窄。
- 建議:另查 `git ls-files -- <app>` 必須是空的。

引句:「if run(["git", "-C", root, "check-ignore", "-q", os.path.join(app, "Info.plist")])[0] != 0:」
file: `scripts/templates/ios-e2e-run.sh:357-360`、`:492`
依據: repro: 臨時 git 專案加假 xcrun/maestro,`build: "true"`,分別跑修前、修後腳本
```
old del rc 0 keep.txt exists: True
new del rc 2 keep.txt exists: False
擋下:工作目錄有沒提交的改動或沒追蹤的新檔:Stubs/Fake.app/keep.txt(...);這次不寫紀錄
 D Stubs/Fake.app/keep.txt
```
歸因:有證據的修復回歸(上面兩版對照)。

## 2. 為了同一份 Maestro 而改 PATH,也改掉了截圖腳本找其他工具的順序

severity: minor
blocking: no

- Maestro 所在資料夾被整個搬到 PATH 最前面。用 Homebrew 裝時,那就是 `/opt/homebrew/bin`。
- 截圖腳本原本會先找到使用者排在前面的同名工具(例如版本管理器的 java 墊片),現在找到的是 Maestro 旁邊那支。流程與截圖因此也可能用到不同的 java。
- 本機的 Maestro 在 `~/.maestro/bin`,資料夾裡只有它,不受影響。
- 建議:只放一個內含 `maestro` 捷徑的臨時資料夾到最前面。

引句:「path = os.pathsep.join([os.path.dirname(os.path.abspath(shutil.which(MAESTRO) or MAESTRO)), os.environ.get("PATH", "")])」
file: `scripts/templates/ios-e2e-run.sh:541-542`
依據: repro: PATH 為 `mine:fake:...`,`mine` 與 `fake`(maestro 所在)各有一支 `helper`,截圖腳本印 `command -v helper`
```
old path rc 0 helper= old-path/mine/helper
new path rc 0 helper= new-path/fake/helper
```
歸因:有證據的修復回歸。

## 3. 說明寫「只是會說建完找不到 App」,實際常見的是另一句

severity: minor
blocking: no

- 建置失敗被管線吃掉、留下半個套件夾時,印的是「讀不到識別碼、不是完整的 App」。
- 腳本自己的註解寫,真的 Xcode 建置失敗就是留下半個套件夾。

引句:「忘了加也不會驗到舊的 App」
file: `skills/lumos-android-evidence/ios-e2e.md:54`
依據: repro: `build: "mkdir -p build/Lab.app/Frameworks; false | cat"`
```
? install 回 1:建出來的 build/Lab.app 讀不到識別碼、不是完整的 App:多半是 build 接了管線把失敗吃掉(...)
```
歸因:有證據的修復回歸(這句是修補新增的,修前沒有)。

## 4. 流程檔開頭先寫一行 `---` 時,appId 檢查整個跳過

severity: minor
blocking: no

- 輸入:`---\nappId: dev.lab.other\n---\n- launchApp`,或註解行後接 `---`。
- `head` 取到的是空字串或只有註解,回 None,所以開別的 App 不會被擋。
- `maestro check-syntax` 對這種檔回 0 errors。我沒有在模擬器上驗它實際開哪個 App。
- 建議:先去掉開頭的文件標記與註解行,再切段。

引句:「head = re.split(r"^---\s*$", open(path, encoding="utf-8-sig", errors="replace").read(), maxsplit=1, flags=re.M)[0]」
file: `scripts/templates/ios-e2e-run.sh:420-427`
依據: repro: 抽出 `flow_app_id` 直接呼叫
```
appId leading --- None
appId comment+--- None
appId bom 'dev.lab.other'
appId crlf 'dev.lab.other'
appId var None
Checked 1 file: 0 with errors, 0 errors.
```
歸因:有證據的原有漏查(修前完全沒有這道檢查,修後對這種寫法結果相同)。

## 5. 被引為真跑證據的輸出檔,有一段沒跑成、有一段是舊版訊息

severity: minor
blocking: no

- 「1b 同一版再跑一次:先刪舊 App,Xcode 增量建置要重新產出」那段實際被開跑前檢查擋下(`docs/` 有改動,回傳碼 2),什麼都沒驗到。
- 第 3 段印的是「識別碼是 (讀不到)」,現行程式已經不會印這句。
- 刪掉舊 App 後的增量建置,只能從第 4、6 段截圖通過間接看出成立。

引句:「輸出在 `governance/review-reports/code-iOS端到端驗收/s16-真跑輸出.txt`」
file: `governance/review-reports/code-iOS端到端驗收/s16-真跑輸出.txt:30-36`、`:52-55`
依據: file: `governance/review-reports/code-iOS端到端驗收/s16-真跑輸出.txt:31`
歸因:未判定(只有證據檔,沒有兩版可比)。

## 6. 指令表新列寫「2 沒寫紀錄」,但中斷時回 2 而且有寫紀錄

severity: minor
blocking: no

- 流程途中送 TERM,回傳碼 2,同時寫下「沒判完」的紀錄。這個措辭沿用自 Android 那一列。

引句:「沒有記憶體與效能。結束碼同上一列(0 通過、1 沒過或沒判完、2 沒寫紀錄)」
file: `skills/lumos-project-notes/commands/04-自檢與健康.md:27`
依據: repro: 流程途中送 TERM
```
old term flow 2 [('fail', [])]
new term flow 2 [('unjudged', [])]
```
歸因:有證據的原有漏查(回 2 並寫紀錄的行為兩版相同)。

## 三問

### ① 原問題修好了嗎

P1、P2 用自寫的假工具專案對照修前 `59096570` 與修後腳本;P3–P6 把修後的程式改壞,跑對應的單支測試。修前版本的測試我沒有跑。

| 問題 | 證據 | 結論 |
|---|---|---|
| P1 舊 App 記成通過 | `false \| cat` 與產物放到別處:修前回 0、`pass`;修後回 1、`unjudged` | 已修 |
| P2 中斷判成沒過 | 有截圖、在流程中與截圖中送 TERM:修前 `fail`;修後 `unjudged`,兩版都回 2 | 已修 |
| P3 UDID 改 `booted` 測試照綠 | `-k t_ios_e2e_pick_simulator_ok` 紅,log 可見 `simctl install booted`。這次的複製樹漏了 `test_quality.py`,另有雜訊紅燈 | 有抓到,但這一次執行不乾淨:靠 log 與斷言 `simctl install {want} ` 對照判定 |
| P4 核對挪到截圖前 | `-k t_ios_e2e_app_identity`:只紅「S8 截圖那時內容換了」(12 過 1 紅) | 已修 |
| P5 只擋一個方向 | `-k t_ios_e2e_platform_switch`:只紅「S23 iOS 換成 Android」(9 過 1 紅) | 已修 |
| P6 點開頭判法放寬 | `-k t_ios_e2e_gate_uncovered_skips`:只紅「S25 點開頭的在別的資料夾底下」(6 過 1 紅) | 已修 |

### ② 正常、錯誤與相鄰路徑

自寫腳本的結果:
- 正常建置連跑兩次:`old twice 0 0` 與 `new twice 0 0`。
- `app` 路徑名字帶空白、結尾斜線、`./` 開頭:兩版都是兩次回 0。
- 開跑前送 SIGINT:回 2,印「還沒開跑就被中斷」,沒有堆疊。
- 按功能跑且有舊 App:回 1,沒有安裝。

忽略規則:在臨時 repo 試 `build/`、`*.app`、`*.app/`、`build/**`、`/build`、`DerivedData/`、`**/Build/Products/`、`Lab.app/` 等 11 種,App 資料夾存在與不存在時 `check-ignore` 都回 0,沒有誤擋。

讀碼判定(沒有跑測試):
- Android 的截圖判法以 `platform == "ios"` 分開,維持舊行為。
- `_e2e_uncovered_modules` 抽出共用函式後,判式等價。
- 產物路徑與 `_E2E_UNLISTABLE_FIX` 組出的字串跟原本相同。
- 現在 HEAD 的 `ios-e2e-run.sh`、測試檔、掛鉤、技能說明與 `e56aec49` 無差異;`scripts/lumos` 只多了接主線帶進的改動。

### ③ 新發現在修前、修後的結果

見各條的歸因行:第 1、2、3 條是修補帶進來的;第 4、6 條是原有漏查;第 5 條未判定。

### 沒驗到的
- 沒跑整套測試、沒開模擬器、沒跑 xcodebuild。
- `t_ios_e2e_android_unchanged`、`t_ios_e2e_interrupt`、`t_ios_e2e_stale_app`、`t_ios_e2e_preflight_target` 沒有實跑(四支額度用完),後三支要測的行為有用自寫腳本部分對照。
- 同批小修裡「設定檔讀不懂時講對平台」只讀碼,沒重現。

## 固定席逐條

| 節點 | 判定 |
|---|---|
| bound-tests-gate(INVARIANT) | 不影響:修補沒動合約測試的挑選與執行 |
| lumos-cli-read(INVARIANT) | 不影響:`scripts/lumos` 的改動都在端到端驗收函式,沒碰 search |
| 測試假綠形態(INVARIANT) | 不違反:中斷測試有前置斷言;舊 App 的案例在修前腳本上會得到通過,現場走得到 |
| guard-kill(兩條 INVARIANT) | 不影響:沒碰 guard kill 的回傳碼與 JSON 輸出 |
| codex-harness、pitfalls-code-loop、測試執行器、code-loop 守衛盲區 | 不影響:修補差異沒改進場掛鉤、pre-push、切片或分級邏輯 |
| 只列名的其餘節點 | 依改動範圍判不影響,沒有逐篇讀 |

作者表態裡跟這次修補有關的 `infra-signal`(中斷):我的對照結果支持。

## 清理

- 我的席位目錄已用指定指令刪除,`git status` 跟開工時相同。
- 還留著一個我自己第一次改壞驗證產生的暫存現場:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-wk9tkg6g`。當時 `TMPDIR` 還沒指進席位目錄,而派工詞限定只能刪自己那一層,請編排者確認後刪。

總結:最高嚴重度是 minor。
