severity: major

我讀完整份 spec,另外讀了 `scripts/lumos` 的 `_e2e_gate_fps`、`_e2e_gate_modules`、`_e2e_uncovered_modules`、`_gradle_module_of`、`_gradle_build_dirs_at`、`_e2e_relpath_err`、`_e2e_paths_err`、`_cl_say_e2e_*`、`_codeloop_e2e_step`,以及測試總檔的 `_MMG_TREE` 與 `t_e2e_gate_uncovered_module`。我沒有執行新規則,因為它還不存在,結論都是用字面推演得出的。

**z1:`buildSrc` 同時有建置檔和設定檔時,照字面實作會判成全域建置檔,跟 spec 自己的宣稱與預期值表矛盾**
severity: major
blocking: 是。照字面做會讓使用者照訊息把 `buildSrc` 加進 `non_app_dirs` 後仍被擋,所以判為 major。

- 位置:〈推送前判定〉第 4 步「buildSrc」與「全域建置檔」兩條,以及預期值表 S3 第 6 列(`buildSrc` 有自己的建置檔,預期 `["buildSrc"]`)。
- 問題:buildSrc 那一條的條件是「m 是空的或正好是 P」。`buildSrc` 有自己的 `build.gradle.kts` 時,m 是 `buildSrc`,既不是空的也不是 P,所以 buildSrc 那條不成立。接著判全域建置檔:`buildSrc` 底下若也放著 `settings.gradle.kts`,m 就是「底下有設定檔的建置根」,於是 `buildSrc/build.gradle.kts` 和 `buildSrc/settings.gradle.kts` 被判成全域建置檔。
- 具體輸入:`buildSrc/settings.gradle.kts` 加 `buildSrc/build.gradle.kts` 加 `buildSrc/src/main/kotlin/Dep.kt`,而且 `non_app_dirs` 列了 `buildSrc`。
  - 這個版型很常見,例如 `buildSrc` 的設定檔用來引用 `../gradle/libs.versions.toml`。
  - `Dep.kt` 算模組 `buildSrc`,被資料夾項免除。
  - 兩支建置檔算全域建置檔,資料夾項不免除,所以照樣擋。
  - 擋下訊息還寫「不屬於任何模組」,事實上它在 `buildSrc` 底下。
- 矛盾:第 4 步寫「buildSrc 裡的建置腳本算 buildSrc 的檔,不算全域建置檔」,字面規則做不到。S3 第 6 列「`buildSrc` 有自己的建置檔,改裡面的檔,預期 `["buildSrc"]`」也只在 `buildSrc` 沒有設定檔時成立。
- 佐證:file: `scripts/lumos:95451` 的 `_gradle_module_of` 對 `buildSrc/build.gradle.kts` 回 `buildSrc`,所以 m 確實是 `buildSrc`,不是空的也不是 P。
- 修法方向:buildSrc 那一條改成「路徑含 `buildSrc` 段、上一層 P 是 git 根或建置根,而且 m 是空的、是 P、或是 `P/buildSrc`」,並先於全域建置檔判。

**z2:混合擋下時 `gate_code` 記成 `uncovered-module`,撤除條件會少算**
severity: minor
blocking: 否。這只影響回頭看的統計,不影響擋不擋。

- 位置:〈推送前判定〉第 5 步與 RETIRE-IF。
- 問題:兩類同時擋下時 `gate_code` 是 `uncovered-module`,治理帳不會留下 `uncovered-build-file`。RETIRE-IF 以「六個月沒有 `uncovered-build-file` 紀錄」為撤除條件,會把混合擋下漏算。
- 佐證:file: `scripts/lumos:104937` 治理帳 `extra` 只寫 `gate_code`,不寫 `uncovered_build_files`。
- 建議:補一句統計時另看 `reason` 是否含全域建置檔,或把 `uncovered_build_files` 是否非空也記進帳。

**z3:建置類檔名五條漏掉 `gradle/gradle-daemon-jvm.properties`**
severity: minor
blocking: 否。〈實務隱患〉已承認清單寫死,這裡只是補一個真實檔名。

- 位置:〈名詞〉建置類檔名五條。
- 問題:Gradle 8.8 以後用來鎖 daemon JVM 的 `gradle/gradle-daemon-jvm.properties` 不符合任何一條,改了仍照舊不出聲。
- 佐證:file: `scripts/lumos:95438` 的 `_GRADLE_BUILD_NAMES` 只收 `build.gradle*`,這支檔也不在此名單。
- 建議:歸進第三條旁邊,或列入〈實務隱患〉的認不到清單。

**已讀,無 finding 的部分**

- 名詞、為什麼、需求原話、現況:對照程式後都屬實。`_e2e_gate_modules` 的過濾順序、「`android` 只有設定檔時不出聲」、`_cl_say_e2e_next` 目前是互斥分支,這幾項都成立。
- 全域建置檔判法:巢狀併入建置、建置根底下一層又有設定檔、`android/` 版型、`build-logic/` 版型都推得通。兩種設定檔名都在時只要有一個就算建置根,沒有問題。
- 模組自己放 `gradle.properties` 或 `gradle/libs.versions.toml`(例如 `app/gradle.properties`):m 是 `app`,`app` 不是建置根,走模組那一擋,沒有問題。
- 設定檔是資料夾或符號連結:`present` 只收一般檔,所以不算建置根。這是病態輸入,spec 的處理合理。
- 免除規則:「路徑正好等於 `non_app_dirs` 的一項」與既有模組免除互不打架。設定檢查只禁止 `non_app_dirs` 的項在 `app_dirs` 的項底下,所以預期值表 S2 第 152 列的設定(`app_dirs` 列 `android/app`、`non_app_dirs` 列 `android`)合格。`./gradle.properties` 這種寫法會通過 `_e2e_relpath_err`,也會被 `_e2e_norm` 正規化。
- 這一擋在 `_e2e_gate_fps` 的位置:仍在「主線設定不同」那一擋之後,「指紋相同就判不用驗」之前,而且受 `if pushed[1]` 保護。指紋不同時仍會擋,擋下訊息的補法也正確。被推送提交沒有 e2e 段時走原本的路,沒有新問題。
- 既有測試 `t_e2e_gate_uncovered_module` 的每一列(S6):`_MMG_TREE` 裡沒有任何 `settings.gradle*`,所以沒有任何資料夾是建置根。用到建置類檔名的列(`android/gradle.properties`、各模組的 `build.gradle.kts`)都走模組規則,結果跟改之前相同,「跟改之前相同」成立。
- 預期值表其餘列:S2 的 `android/` 與 `build-logic/` 版型、S3 的 `tools/buildSrc` 與 `android/buildSrc` 都推得通,答案與表一致。
- 引用與同步清單:`Systems/android-e2e-acceptance`、`Systems/gradle模組認法`、`Issues/多模組專案設定只列一個模組時別的模組安靜漏掉` 都存在。
- 固定席三個節點:
  - `Systems/android-e2e-acceptance`:不影響既有合約,新增的是更多擋下,沒有放寬。
  - `Systems/gradle模組認法`:`_gradle_module_of` 與 `_gradle_build_dirs_at` 的現有行為不變。
  - 多模組那份 Issue:本來就是「留下一項」,這份計劃是收尾。

最嚴重 severity 是 major,blocking 共 1 條(z1)。
