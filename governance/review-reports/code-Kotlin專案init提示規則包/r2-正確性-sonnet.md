severity: minor

審查範圍:第 2 輪修補(修前 74c965b50 到修後 3069b9b93),只動 `run_doctor` F 段、`_kt_lint_unwired` 和測試。我只找到 1 個 minor,其餘三個鏡頭都沒有發現。我已刪除臨時目錄。

### F1 Kotlin 加 eslint 並存時,兩份範本都教人「存成 .lumos/lint.json」,eslint 那份沒教合併
severity: minor
blocking: 否

- 位置:`scripts/lumos` 健檢 F 段 eslint 那則(`for _tool, _names, _tpl in _lint_hits`)。
- 失敗場景:
  - 輸入是根目錄有 `eslint.config.js`,又有 `.kt`,而且沒有 lint.json。
  - 我真跑 `doctor`:先印 Kotlin 範本(有教「已經有的話把 kt 這一鍵併進去」),再印 eslint 範本(只寫「把下面這份存成 .lumos/lint.json」)。
  - 照順序各存一次,後存的 eslint 會蓋掉 kt。
  - 這不會損壞資料:重跑 `doctor` 時 lint.json 已宣告但沒有 `kt` 鍵,Kotlin 那則會再印一次,所以會自己救回來。
- 歸因:有證據的修復回歸。
  - 修前版本在這個組合只印 eslint 一則,沒有雙範本。
  - 修後兩則同時出現,衝突才有。
  - 查證:兩版各跑 `doctor | grep -c`,修前 1 則,修後 2 則。
- 引句:「②把下面這份存成 .lumos/lint.json "」
- 佐證:file: `scripts/lumos:4207-4212`
- 重現:`w/kteslint` 骨架執行 `lumos doctor`,依序存兩份範本。

## 固定席與鏡頭回答

**修復(repair)與原本行為(preserve)分開報**

- repair ①:Kotlin、eslint 新式、eslint 舊式三份範本印出後,照字解析都過 `_lintcheck_validate`。
  - 我把 Kotlin 範本存成 lint.json 跑 `lint-check --smoke`,冒煙通過。
  - 把 eslint 範本存成 lint.json 跑 `lint-check --smoke`,冒煙失敗,因為本機沒裝 eslint。範本本身格式沒問題。
- repair ②:Kotlin 加 eslint 且沒有 lint.json 時,修後同時印出兩則與兩份範本(2 則);修前只有 1 則。
- repair ③:`_kt_lint_unwired(root, _lf)` 改成吃 F 段已讀的那份。
  - 行為與重讀完全相同。
  - 沒有測試能釘住「不再重讀」,這條只能算程式碼層面成立,測試層面未判定。
- preserve:
  - a、b、c、d、e、g 都成立,下面逐項列證據。
  - a 由 `t_doctor_lint_kotlin_hint` 的既有案例涵蓋,我沒另外對沒 `.kt` 的 repo 跑一次。
  - d 的壞 JSON 情況跑了 `t_doctor_lint_kotlin_hint` 的兩個壞檔案例。
  - e 我另跑了 `{"kt": []}`:有 `kt` 鍵所以不印 Kotlin 那則,印「命令列表為空」的宣告問題。
  - e 再跑 `lint.json` 內容是 `[1]`:印 Kotlin 那則。
  - g 的 `--ci` 退出碼修前修後都是 0。
  - f 的 init 收尾輸出我看了一次 `init` 實際輸出,eslint 與 Kotlin 兩則分行並列,沒有寫 lint.json。這項沒跑修前版本對照。
  - 測試 `-k kotlin_hint` 9 passed 0 failed。

**鏡頭 a(F 段分支)**
- 「沒宣告且成立」那條 `elif ... pass` 正確略過通用那句。
- 後面的 `elif bad`、`elif problems`、`else` 沒有被誤跳或誤進。
- 有宣告但沒 `kt` 時,Kotlin 那則在開頭印一次,後面照舊走格式健康與宣告形狀那幾則。
- 沒有重複、漏印或矛盾。

**鏡頭 b(真跑)**
- 我真跑了 `init --name demo --no-hooks` 與 `doctor`。
- init 先印 eslint 那則,再印 Kotlin 那則,各自下一行獨立印 `lumos doctor`。
- 範本存法的衝突見 F1。

**鏡頭 c(路徑)**
- 我把工具鏈複本放在 HOME 底下、目錄名「工具 鏈」(有空白與中文)。
- 範本印成 `$HOME/'工具 鏈'/configs/...`。
- 存成 lint.json 後 `lint-check --smoke` 冒煙通過。
- 工具鏈不在 HOME 底下時,印出的是 shlex 引號包住的絕對路徑,同樣可用。
- 這項沒有退步。

**鏡頭 d(新測試的抓錯力)**
- 我在臨時複本上做了四個改壞:
  - m1:detekt 命令拿掉 `{LINT_SARIF_OUT}`。
  - m2:ast-grep 命令拿掉 `{LINT_FILES}`。
  - m3:eslint 命令拿掉 `{LINT_SARIF_OUT}`。
  - m4:Kotlin 那則放回「只在沒有 eslint 命中時印」。
- 四個改壞都讓 `t_doctor_lint_templates_pass_lint_check` 轉紅;m3 是 2 failed,其餘各 1 failed。
- 範本印壞成非 JSON 時,輔助函式丟 `ValueError`,測試的 try 接住、轉成「恰一份」那條紅。
- 輔助函式靠「範本:」字樣切段。目前範本與周邊文字沒有多餘的「範本:」,我沒找到會誤切的實際輸入。
- 「Kotlin 加 eslint」那條只查有 `kt` 和 `tsx`,沒查恰兩份。這只是覆蓋面,不構成 finding。

**固定席節點(圖譜鏡頭)**
- 固定席節點分兩類,這份 diff 都沒有破壞其合約。
- 第一類是 search 濾網、re-inject、guard kill、bound-tests、design-loop 處置閘、測試假綠形態。
  - 這些 INVARIANT 管的是別的函式。
  - 這份 diff 只動 `run_doctor` F 段、`_kt_lint_unwired` 與新測試,沒碰這些路徑。
  - `測試假綠形態` 要求修 bug 的釘子配前置斷言。新測試先斷言印出恰一份範本,而且 m1 到 m4 都翻紅。
- 第二類是 pitfalls-code-loop 與 loop-convergence-recording 兩個 RISK 節點。
  - 它們管的是推送閘與審查帳。
  - 這份 diff 只改健檢提醒,提醒是空清單、不計 issues、不改退出碼。
- 派工詞沒有帶殘留徽章或「新增殘留」段,所以沒有殘留決策要逐型答。

## 三問

1. 原問題(Kotlin 加 eslint 時 Kotlin 提醒被吃掉)已修復:修前 1 則,修後 2 則,範本全部過格式校驗。
2. 修補處的正常、錯誤與相鄰路徑仍成立:無宣告、有宣告但沒 kt、壞 JSON、`{"kt": []}`、頂層非物件、工具鏈本體都沒有重複、漏印或矛盾,`--ci` 退出碼不變。
3. F1 的同一案例,修前只有 1 則 eslint 範本,沒有蓋掉的問題;修後兩則並存,造成蓋掉。

未驗範圍:
- `.kts` 與多個 `.kt` 的計數沒測。
- init 收尾對「已有 vault」路徑沒測。
- 沒跑不帶 `-k` 的全套。

總結:最高嚴重度 minor
