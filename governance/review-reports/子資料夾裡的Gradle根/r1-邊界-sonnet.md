severity: minor

整份已逐節讀完,最高等級是 minor。〈掃描〉〈站錯資料夾〉的演算法,我用原型實跑過。〈預期值表〉S1 各列都對得上第 1~4 步的字面,r1 到 r7 的總深度上限六層也對得上。交叉引用目標都存在,只有〈依據來源〉引的〈實作紀錄〉大輸入是空標題(見 5)。

**逐節判**
- 〈名詞〉〈為什麼〉〈需求原話〉〈現況〉:已讀,無 finding。
- 〈不做〉〈回退〉:已讀,無 finding。
- 〈規則寫明〉〈同步清單〉:有 finding,見 1。
- 〈驗收條款〉〈預期值表〉:有 finding,見 1、3、6。

1. 〈驗收條款〉S5 的手動步驟,沒脈絡的人照做不出來。
severity: minor
   blocking: 否,只是驗證步驟寫不全,不會讓實作做錯。
   引句:「複製到暫存區、搬進 `android/` 子資料夾、照〈規則寫明〉寫最小 e2e 設定之後」
   - S5 要「照〈規則寫明〉寫最小 e2e 設定」,但〈規則寫明〉只給 `app_dirs`、`apk`、`build`。
   - 設定檢查還要 `flows` 列的檔真的存在。file: `scripts/lumos:58287-58300` 的 `_e2e_cfg_err` 逐項查 `app_dirs` 與 `flows`,不存在回「在專案裡不存在」。
   - 我看了 `~/harness/lumos-android-lab-multimodule`:沒有 `.lumos`、沒有 `.maestro`,也沒有任何流程檔。S5 沒說要補流程檔。
   - 複本「搬進 `android/`」之後要提交,否則開跑前檢查擋「工作目錄有沒提交的改動」(file: `scripts/lumos:58911` 的 `_e2e_precheck`),`check` 也要有 HEAD。S5 沒寫這步。
   - 實驗專案路徑寫死 `~/harness/...`,換一台機器不存在。
   - 另外,該專案的 `build-logic/settings.gradle.kts` 是巢狀建置根,正好會走到新的歸零規則,S5 沒提它。

2. 〈站錯資料夾〉的判定式有三處沒定義清楚。
severity: minor
   blocking: 否,不寫實作者可自己選,但三種寫法的結果不同。
   引句:「給的資料夾底下沒有 `.lumos/macrobench.json`,而 `git -C <root> rev-parse --show-toplevel` 回得出一個不同的資料夾」
   - 「底下沒有 / 有 `.lumos/macrobench.json`」沒說用存在判斷還是一般檔判斷。現有程式兩種都有:`scripts/lumos:56538` 的 `path.exists()`,以及 `scripts/lumos:4686` 的 `.is_file()`。設定檔是資料夾時,`exists()` 版會擋人去 git 根,而載入器在那裡只回「JSON 格式壞了?」。
   - `_nodehome_git` 回位元組,spec 沒寫解碼與去結尾換行。同檔的 `_nodehome_split_z` 用 `os.fsdecode`。我查過含空白、中文的路徑,`rev-parse --show-toplevel` 本身沒問題。
   - 其餘邊界實測符合 spec:`.git` 裡面與裸倉庫回 rc=128 → None 不擋、worktree 與符號連結回實際路徑、`--repo` 給不存在的路徑或檔案時 `_lens_git` 回 None。

3. 〈站錯資料夾〉第 3 點說「推送前掛鉤與 `code-loop check` 不受影響」,對 `code-loop check --repo <子資料夾>` 不成立。
severity: minor
   blocking: 否,範圍 3 的目標是 android-e2e 六個子指令,這是漏看的平行路徑。
   引句:「推送前掛鉤與 `code-loop check` 不經過這支分派」
   - file: `scripts/lumos:105574-105600` 的 `cmd_code_loop`:`--repo` 只檢查是目錄,直接當 `repo_root`。
   - file: `scripts/lumos:105079`:接著把它傳進 `_e2e_gate_evaluate`。
   - 這跟 spec 〈為什麼〉第二點描述的是同一個「安靜回 none」。
   - 不帶 `--repo` 時會往上找 `.git`,沒這個問題。掛鉤用 `--repo .` 且在工作樹頂層,也沒問題。
   - spec 該寫明這條不在範圍內,或一併處理。

4. 第 4 步與〈回退〉寫「Gradle 檔都在 git 根的專案,輸出跟現在一樣 / 提醒不同就退」,對有巢狀建置根的專案不成立。
severity: minor
   blocking: 否,S4 現有測試沒有這種專案,所以測不出來;影響的是 `max_files` 截斷時留哪些檔。
   引句:「Gradle 檔都在 git 根的專案,兩個數相同,順序跟現在一樣」
   - git 根有 `settings` 又有 `build-logic/settings.gradle.kts` 這類併入建置時,新規則會把 `build-logic` 底下歸零、多走三層。
   - 例子:實驗專案複本 `~/harness/lumos-android-lab-multimodule` 就是這個版型。
   - 此時 `build-logic` 的檔排序提前(離建置根 0 層),讀到的檔集合與順序都和改之前不同。

5. 〈實務隱患〉的效能一條沒有任何驗收條款,證據也懸空。
severity: minor
   blocking: 否,不改不會做錯行為,只是成本沒被約束。
   引句:「檔數上限照舊 200 支,大輸入的耗時見〈實作紀錄〉」
   - 〈依據來源〉與〈實務隱患〉都寫「大輸入耗時見〈實作紀錄〉」,但該節是空的,S1 到 S6 沒有任何一條量耗時。
   - `max_files` 只在走完整棵樹之後才截斷,不限制走訪的資料夾數。
   - 我用原型量過:300 個各有 `settings.gradle.kts` 的建置根,每個底下 3 層、每層 5 個資料夾,舊規則走 9301 個資料夾(0.31 秒),新規則走 46801 個(1.56 秒),約 5 倍。
   - 建置根越多線性放大。三個呼叫端都不是推送閘的熱路徑,所以只算 minor。

6. 第 1 步「是一般檔」會讓符號連結的 `settings.gradle.kts` 也算建置根,跟前半的建置根定義不同。
severity: minor
   blocking: 否,後果只是多走幾層,上限仍是總深度六層。
   引句:「一個資料夾直接放著設定檔(檔名在 `_GRADLE_SETTINGS_NAMES`,而且是一般檔)時」
   - spec 說建置根定義沿用前半。前半從提交樹問,只收一般檔,符號連結不算(file: `scripts/lumos:59606-59620` 的 `_e2e_gate_tree` 與 `_gradle_tree_present`)。
   - 掃描用 `os.path.isfile`,會跟著符號連結走,所以指到 repo 外檔案的連結也會讓該資料夾歸零。讀內容時又因 `_path_resolves_in_root` 而略過。
   - spec 沒寫這個差異。

**三個固定席節點**
- `Systems/gradle模組認法`:不影響。這份只新增「掃描用同一個設定檔定義算層數」,沒動前半的建置根判定。筆記第 51 行「留給第四批後半決定」那句確實存在,同步清單那項成立。唯一的差異是 6。
- `Systems/android-e2e-acceptance`:不影響。節點沒有合約行;新增的只是分派開頭多一道擋,不放寬任何既有的擋。
- `Systems/lint-declaration-health`:不影響。KEY 行講的是佔位符與接線,A1、A2、A3 的判定式 spec 明說不動,只是掃描讀到更多檔。

**實務隱患逐類**
- 併發:無。只讀檔,加一次 git 子程序(20 秒逾時,失敗當判不出、不擋)。
- 效能:見 5。
- 資源:無。沒有連線或鎖,`open` 都是 with 區塊。
- 回滾:整個提交 revert,沒有格式變動,成立。
- 金流、對外送出、不可逆三個「已排除」:排除理由成立。這次改動確實只掃描和印訊息。六個子指令自己會寫帳(例如 `waive` 寫事件帳),但新的那一道只會多擋、不會多寫。

總結:最高等級是 minor,共 6 條,blocking 共 0 條。
