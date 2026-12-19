severity: major

我讀完整份 spec,對照程式碼和臨時 repo 實跑過。實跑在 `/tmp/lumos-seat-work/多平台寫法讀設定與站錯資料夾小修/邊界-sonnet/`,已刪。交叉引用都在:三篇 Issues、五篇 Systems、`Projects/子資料夾裡的Gradle根_計劃` 都存在。

**1. 鏡頭備援「每支測試檔用哪個平台的寫法」沒有規則(範圍 1、S2)**
severity: major
blocking: 是——實作者得自己發明檔案歸屬規則,而 S2 與預期值表只驗單一平台,錯的選擇測不出來。
- 引句:「鏡頭備援對每支測試檔用各平台的測試方法寫法抽名字」
- file: `scripts/lumos:87445` 起的 `_lens_fallback`:測試檔來自 `[p for p in base_tree if _testmap_is_test(p)]`,這是只看路徑的判法,跟任何 profile 無關。`method_re` 目前只有一個。
- 問題:
  - 輸入一:platforms 有 `kotlin`(root `android`)與 `python`(root `tools`)。一個 `.py` 檔歸誰、`.kt` 檔歸誰,spec 沒說。照字面「各平台寫法」把每個平台的正規式都套到每個檔,會把 Kotlin 檔用 Python 的 `def test_` 抽出假名字。
  - 輸入二:兩個平台根重疊(一個 `.`、一個 `android`)。要最長前綴、第一個符合,還是全部算?
  - 輸入三:測試檔不在任何平台根底下。要丟掉,還是退回預設平台?
  - 輸入四:平台根在 repo 外(`../x`)或在 base 提交裡有、工作樹已改名或不存在。路徑歸屬必須用純字串對 `base_tree` 路徑算,不能靠 `exists()`。`load_platforms` 的 `root` 是用工作樹 `resolve()` 出來的。
- 怎麼重現:用 `load_platforms` 載入 `{"default_platform":"kotlin","platforms":{"kotlin":{"profile":"kotlin-junit","root":"android"},"out":{"profile":"python","root":"../elsewhere"}}}`,`out.root` 指到 repo 外,語意不明。

**2. 修正關卡:一個平台根在樹外,整批測試檔判成空(範圍 1、〈實務隱患〉第二條)**
severity: minor
blocking: 否——只影響一句提示,而且極少見的設定才會碰到。
- 引句:「原本「設定讀不懂就當沒有」的包法要保留(平台資料遇到設定錯會丟例外)」
- file: `scripts/lumos:29135` 的 `_fix_changed_tests` 整段包在一個 `try/except Exception` 裡,失敗就 `cache["tests"] = set()`。spec 要求「取各平台聯集、換成相對樹」,同一個 `try` 下,任何一個平台的 `relative_to(tree)` 失敗,所有平台的結果一起被清空。
- 怎麼重現:platforms 有 `kotlin`(root `android`)與 `out`(root `../elsewhere`)。實測 `Path('…/elsewhere').relative_to(tree)` 丟 `ValueError`。
- 補充:呼叫端 `scripts/lumos:29428` 附近已經把這種平台標成「平台根在樹外」(unpinned),所以是可預期的輸入。Kotlin 那格會連帶不出聲,正是這份 spec 要修的症狀。要逐平台各自 try。

**3. 〈實務隱患〉對壞設定的說法在程式裡走不到(〈實務隱患〉第二條)**
severity: minor
blocking: 否——只是文字與實作不符,不影響行為。
- 引句:「設定檔壞掉時平台資料與單平台讀法會各印一次「讀不了」提醒,修正關卡那處只在需要時算一次,接受」
- file: `scripts/lumos:29413-29418`:`cmd_loop fix-check` 在呼叫 `_fix_item_record` 之前,已經對樹做過 `load_platforms(tree)`,壞設定就印「擋下:樹裡的設定讀不懂」並回 2。所以 `_fix_changed_tests` 永遠不會碰到壞設定,「保留包法」與「印兩次」都是死路。
- 同一處的 `pdata`、`plats` 已在手上,spec 沒提可以直接傳進來,而是叫它重新載入一次。

**4. S1 的檢驗分不出測試檔與正式碼(S1、預期值表)**
severity: minor
blocking: 否——測試設計缺口,判準本身沒被推翻。
- 引句:「系統應在多平台寫法、最上層沒有 test_profile 的 Kotlin 專案上,讓修正關卡認得改到的 Kotlin 測試檔;單平台寫法照舊」
- file: `scripts/lumos:7818` 的 `_walk_test_files` 只看副檔名、檔名錨與內容標記。`kotlin-junit` 沒有 `file_name_match`,也不看 `src/test`。實測 `android/app/src/main/kotlin/Prod.kt` 和 `src/test/.../FooTest.kt` 都被吐出來當測試檔。
- 影響:
  - 只改 `Prod.kt` 時,多平台版也會誤接「只改測試時…」那句提示。C# 現況本來就這樣,但 spec 沒標成已知限制。
  - 預期值表沒有「只改 src/main 的 .kt」這列反例,`t_fix_changed_tests_multiplatform` 沒法證明它認的是「測試」。

**5. 鏡頭備援:起點設定不是 dict 時會讀工作樹(範圍 1、S2 第二列)**
severity: minor
blocking: 否——前提是起點的 config.json 本身壞成非物件,而且最後只是那一格多讀一份設定。
- 引句:「鏡頭那處照舊只讀起點版本的設定」
- file: `scripts/lumos:7422` 的 `load_platforms`。單平台分支寫成 `load_test_profile(repo_root, cfg=_given if isinstance(_given, dict) else None)`。
- 怎麼重現:起點版 `config.json` 是 `[1]` 這類非空非物件時,`_lens_fallback` 的 `cfg_json = _json_at_ref(...) or {}` 傳給 `load_platforms` 的是 list。實測結果 `exts == {'.py'}`,讀到的是工作樹的 `test_profile: python`,不是起點版預設。原本的 `load_test_profile(cfg=list)` 是回 C# 預設。
- 另一點:起點設定寫了錯的平台(未知 profile、缺 default)時,`load_platforms` 丟 `ValueError`,整格變「略(算不出)」。原本這種設定能照最上層算,spec 沒提這個行為變化。

**6. macrobench 擋下的訊息是實機驗收專用句,而且有條款沒覆蓋的行(範圍 2、S4)**
severity: minor
blocking: 否——訊息措辭與測試缺列,擋下的行為本身是對的。
- 引句:「直接叫 `_e2e_wrong_root_blocked`,跟實機驗收同一句」
- file: `scripts/lumos:59523`。訊息寫死「實機驗收的設定、素材(.maestro)與紀錄都以 git 根為準」。`macrobench --update-baseline` 或 `--stability` 被擋時,看到的是講 `.maestro` 的訊息,對不上使用者在做的事。
- 範圍 2 另外說了「子資料夾只有門檻檔、git 根有設定檔時也擋」,但預期值表與 S4 沒有這一列。
- 還有一個小差異:`_e2e_wrong_root` 用 `is_file()`,`_macrobench_config` 用 `exists()`。子資料夾的 `macrobench.json` 若是目錄,git 根又有設定時,原本報「讀不了」的情況會改成「站錯資料夾」。

**7. code-loop 擋下涵蓋哪些子指令沒說,測試只驗 check(範圍 2、S3)**
severity: minor
blocking: 否——判法本身(`_git_toplevel`)實測正確,缺的是涵蓋範圍的寫明。
- 引句:「`lumos code-loop` 帶 `--repo` 而那個資料夾不是它所在 git 工作樹的最上層時,擋下(rc 2)並講最上層在哪」
- file: `scripts/lumos:106240` 的 `cmd_code_loop`。`pass`、`skip`、`dispositions`、`recall-miss`、`blind-judge`、`check` 共用前面解析 `--repo` 的那段。spec 沒說擋下放在 `is_dir` 檢查前還是後、是否涵蓋全部子指令。
- 對 `pass` 很重要:`--repo android` 會把留痕寫到 `android/governance/code-loop/`。但 `t_code_loop_repo_not_toplevel` 只驗 `check`。
- 我實測 `_git_toplevel` 的邊界,結果都能用:
  - 符號連結寫法:`rlink` 回自己,`rlink/android` 回真根。
  - git 工作樹、`--repo r/android/app/..`、相對路徑 `.` 與 `android` 都對。
  - 裸倉庫與 `.git` 目錄回 `None`,等於放行。
  - 設了 `GIT_DIR` 回目前資料夾(放行)。
- 另一個邊界:`GIT_DIR` 搭 `GIT_WORK_TREE` 同設時,macrobench 的 `_e2e_wrong_root` 與 `_git_toplevel` 都回真根,會擋。spec 的「`GIT_DIR` 設了就放行」只說對一半。

**8. S5 只驗 `/private/tmp` 那一半(範圍 3、S5)**
severity: minor
blocking: 否——只是驗收範圍偏窄。
- 引句:「系統應讓 t_kill_log_fail_excerpt 在暫存資料夾放 /private/tmp 底下時全綠」
- file: `scripts/test_lumos.py:150780` 的 `_SRA_GRADLE_RUNNER`、`scripts/test_lumos.py:54908` 的 `_isolate_environment`。後者把 `tempfile.tempdir` 與 `TMPDIR` 換成 `gctl-run-*` 根,literal 前綴就是它。
- 問題:
  - `/private/tmp` 底下時 literal 與 realpath 本來就相同,所以這一格「綠」本來就容易。
  - 原本要擋的 `/var/folders` 對 `/private/var/folders` 兩種寫法,沒有條款或手動步驟確認改完後仍然綠。
  - `gettempdir()` 在哪裡取(模組載入時還是腳本內)沒寫。我讀程式判斷兩種取法目前都成立,因為前綴同祖先,但沒寫明。
- 補一列:預設 TMPDIR(`/var/folders/…`)下也要 0 failed。

**逐節結果**
- 〈為什麼〉、〈需求原話〉、〈不做〉、〈回退〉:已讀,無 finding。
- PRIOR-ART:git 掛鉤在工作樹最上層執行,這個前提成立。`scripts/hooks/pre-push:38` 與 `:732` 都用 `--show-toplevel` 的結果當 `--repo`,所以「推送前掛鉤不受影響」成立。
- 預期值表:S1、S2 的缺口見 1、4、5;S3、S4 的缺口見 6、7;S5 見 8。其餘已讀,無 finding。
- 〈依據來源〉:已讀,無 finding。

**實務隱患鏡頭**
- 設定:`platforms: {}` 會走單平台那條路,實測 `multiplatform=False`,與 spec 的「走 `load_platforms` 一條規則」一致,無洞。壞設定與根不存在見 3、2。
- 路徑與 git:符號連結、`/private` 與 `/tmp`、相對路徑、工作樹、子模組、裸倉庫、`GIT_DIR` 都實測過,見 7。
- 並行、金流、對外送出、不可逆:無,因為只回 2 或印訊息,不寫帳、不外送。
- 守衛面:擋下只會多不會少,但 `pass` 在子資料夾被擋之前的行為變化見 7。

**固定席**:`Systems/代碼審修正關卡`、`派工鏡頭`、`pitfalls-code-loop`、`macrobenchmark-adapter`。本設計只在入口多一道 rc 2 擋下、並把兩處讀設定改走平台資料,不改這四篇宣稱的合約。判「不影響」,但 `Systems/派工鏡頭` 的「只讀起點版本設定」那條,要靠 5 的修補才守得住。

總結:最嚴重等級 major,blocking 共 1 條(第 1 條);其餘 7 條 minor、blocking 否。
