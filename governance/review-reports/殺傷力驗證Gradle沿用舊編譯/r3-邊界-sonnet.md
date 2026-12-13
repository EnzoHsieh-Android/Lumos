severity: minor

我照〈做法〉三條規則寫了原型,把 S4 每一列和你列的怪輸入都跑過,沒找到 blocking。原型的值判定我用「取 `=` 或 `:` 後面的字母、數字、底線、連字號字元」,因為 spec 沒定義值怎麼切。另外用實驗專案 `gradlew` 配假 java,實測環境變數接值。

S4 全部六列結果跟預期一致。`--watch-fs`、`TRUE`、兩道都出現、`sh -c "…--watch-fs…"` 都被擋,`--no-watch-fs` 配單一 `GRADLE_OPTS=` 照常跑。`--WATCH-FS` 也被擋,`org.gradle.vfs.watchx=`、`.watch.debug=` 不誤擋。

1. 〈做法〉「工具關不掉就不跑」第②條,值的切法沒定義
severity: minor
blocking: 否 這些怪輸入的差別只落在多擋這一側,不會把壞法放成存活。
引句:「值不是 `false`(不分大小寫;這個屬性名只套後界、不套前界」
- 值怎麼切,spec 只寫「值不是 false」。原型照字元類切的結果如下。
  - `-Dorg.gradle.vfs.watch= test`、`-Dorg.gradle.vfs.watch=` 結尾:值是空字串,被擋(符合「不是 false」)。
  - `-Dorg.gradle.vfs.watch="false"`:被擋,但 shell 去引號後 Gradle 實際看到 false。
  - `=falsex`、`=false-x`:被擋。
  - `=false;echo`、`=false x`:放行。
- `org.gradle.vfs.watch = true`(等號兩邊空白)放行。這種寫法本來就不是有效的 `-D`,不構成漏判。
- 值的切法沒寫死,實作者各切各的,S4 的測試也釘不住邊界。

2. 〈做法〉「判錯的方向只會是多擋」這句不成立
severity: minor
blocking: 否 〈實務隱患〉已承認包裝類寫法看不到,這條只是漏列一個單行就能寫的形式。
引句:「判錯的方向只會是多擋:`--watch-fs` 後面又接 `--no-watch-fs`」
- 反例是 `env -i PATH="$PATH" HOME="$HOME" ./gradlew test`。`env -i` 把兩個環境變數一起清掉,整條字串裡 `JAVA_OPTS`、`GRADLE_OPTS` 一個字都沒出現。我跑原型,結果是放行(pass),工具加的屬性沒了,又回到會誤判存活的狀態。
- 對照:`env -u JAVA_OPTS -u GRADLE_OPTS ./gradlew test` 會被第③條擋住。
- 〈實務隱患〉列的漏洞是包裝腳本檔、變數展開、引號拆開、包裝腳本裡的 `export`。`env -i` 是單行明文,不在那份清單裡。
- 建議把 `env -i` 補進〈實務隱患〉的不可見清單,或加一條整詞 `env` 帶 `-i` 的偵測。

3. 〈做法〉環境變數接值,原值以反斜線結尾時附加屬性被吃掉
severity: minor
blocking: 否 原值本身已是壞值,結果是 JVM 起不來而不是靜默放成存活。
引句:「各自設成原值後面接一個空白與 `-Dorg.gradle.vfs.watch=false`」
- 實測:拿實驗專案 `gradlew` 配假 java,`JAVA_OPTS='-Xmx1g\ -Dorg.gradle.vfs.watch=false'`(原值 `-Xmx1g\`)。`gradlew` 裡的 `xargs -n1` 把空白跳脫掉,合成單一參數 `ARG[-Xmx1g -Dorg.gradle.vfs.watch=false]`,屬性沒獨立出來。
- 真 JVM 很可能因為這個參數起不來,那次回非零。起不來時整組基準都紅,會被判成基準紅的錯誤,而不是殺掉或存活。
- 其他怪值我也跑過:原值含換行、單引號、雙引號包空白的片段,附加的屬性都正常獨立成一個參數。原值含未成對的雙引號時 `gradlew` 在附加前就語法錯誤。這兩種跟 nowatch 為假時的結果一樣。

4. 〈做法〉新函式對 None、空字串、非字串 run_cmd 的行為與放的位置沒寫
severity: minor
blocking: 否 現況對這幾種輸入已有各自的處理,只要實作時別把檢查插錯位置。
引句:「`cmd_guard_kill` 拿到平台的 `run_cmd` 之後、建工作樹之前判」
- `scripts/lumos:30754-30757` 已有 `if not run_cmd:` 印訊息回 2。檢查若插在它前面,`None` 會讓 `re.search` 丟 TypeError。原型對 None 和 5 都是 `NONSTR` 例外。
- `scripts/lumos:29964` 的 `_run_cmd_expand` 用 `str(run_cmd)`,所以清單形式的 `run_cmd` 今天不會在這裡崩。新函式若不先判型別,就把一個今天能繼續跑的情形變成崩潰。
- 對照 `scripts/lumos:30618` `_choice_cs_cmd_problem` 先判 `isinstance(str)` 並回「現在是什麼型別」。spec 沒說這裡學不學。
- 〈做法〉第一條也沒講 `extra_env` 的值是 None 時怎麼辦。目前沒有呼叫端對 `JAVA_OPTS`/`GRADLE_OPTS` 給 None,是理論洞。`_cs_trx_run` 把 None 換成結果夾路徑,而 `_kill_run` 對 None 做字串接值會 TypeError。

5. S5 與 RETIRE-IF 的樣本數鑑別力不足
severity: minor
blocking: 否 S5 是 manual 驗收,spec 自己也承認樣本偏小。
引句:「實驗專案原案例至少 10 次、實驗專案的 Android library 模組與 app 模組各挑一個會被殺的壞法至少 5 次」
- 以 spec 自己引的 2.5% 漏抓率算,0.975 的 10 次方約 0.78、5 次方約 0.88。即使修法完全沒效,這兩組仍有 78% 與 88% 的機率全對。
- 實驗專案原案例兩次都漏,真實漏抓率可能高很多,10 次還有鑑別力。library 與 app 兩個模組的漏抓率沒量過,5 次可能抓不到差別。
- RETIRE-IF 的「200 筆全同機率不到 1%」(0.975 的 200 次方約 0.6%)只在 200 筆全是「該被殺」的壞法時成立。spec 沒要求挑會被殺的壞法。

6. 預期值表 S4 缺列,第③條的「兩個都要出現」沒有獨立失敗點
severity: minor
blocking: 否 屬測試覆蓋寫法,不影響設計正確。
引句:「只含 --no-watch-fs、org.gradle.vfs.watch=false、或只寫到其中一個環境變數時 應 照常跑」
- 〈驗收條款〉S4 寫了三種放行情形,預期值表只有一列放行:`GRADLE_OPTS=-Xmx2g ./gradlew --no-watch-fs …`。它同時帶「只寫一個環境變數」和「`--no-watch-fs`」,哪一個壞掉都只會讓這一列紅,分不出來。
- 表裡沒有 `-Dorg.gradle.vfs.watch=false` 單獨照常跑的列,也沒有「只有 `JAVA_OPTS`」的列。
- 建議各補一列,讓 `t_kill_nowatch_problem_is_error` 能逐條守。

已讀,無 finding:〈名詞〉、〈不做〉、〈回退〉、〈審計修正紀錄〉。內部交叉引用我逐一核對過:
- 呼叫端清單:`scripts/lumos:51146`、`85590`、`85846/85848` 是 spec 列的 `nowatch=False` 的四處。`30850`、`30912`、`31606`、`32487`、`32755`、`32812`、`32958` 加上經 `self.runner` 的兩處,剛好是 spec 說的九處。
- `_run_bound_tests`(`scripts/lumos:17274`)也服務修正關卡,所以〈不做〉裡的「修正關卡」不是漏列。
- 計算:6 次全對約 86% 與 200 筆全同不到 1%,數字對。

實務隱患鏡頭,逐類答:
- **效能**:有,spec 已寫(每次建置多掃一次檔)。
- **外部呼叫與設定相容**:`JAVA_OPTS`/`GRADLE_OPTS` 也傳給非 Gradle 的指令(Maestro、sbt 等 JVM 工具),多一個不認得的 `-D` 無害。
- **安全**:無。屬性是固定字面值,不拼進使用者輸入。
- **並行**:無新增共享狀態。spec 不用模組層旗標,`run_env` 是每次呼叫自己的複本(`scripts/lumos:94585`)。
- **符號與路徑**:無。
- **使用者輸入逃逸**:僅第 3 條的反斜線結尾。

固定席逐條判:
- **`Systems/guard-kill` 的 INVARIANT rc 優先序**:不影響。新增的 error 列走既有 `_kill_err_all`,error 照既有優先序回 2,不新增回傳碼。
- **`Systems/guard-kill` 的 INVARIANT `--json` 純度**:不影響,前提是新檢查的診斷不印到 stdout,而 error 列走結果列、不走 stdout。
- **`Systems/規格閘` 的 `_kill_run` 環境用 `_choice_shard_scrub_env`**:不影響,spec 的環境改動接在它之後。

最嚴重 severity:minor,blocking 共 0 條。

`/tmp/lumos-seat-work/殺傷力驗證Gradle沿用舊編譯/邊界-sonnet` 已刪。
