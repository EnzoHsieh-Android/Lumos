severity: minor

## 查到的世界做法

**1. 〈依據來源〉表逐列核對**
- 查了 `failOnNoMatchingTests` 的 Javadoc、Gradle 論壇串 4171、Lucene 的 fail-on-no-tests.gradle、Bazel 的 build-ref、Gradle 的 build_cache、PIT 的 commandline、Android 的 command-line、pytest 文件。
- Gradle Javadoc 確認 `failOnNoMatchingTests` 是 Test 任務過濾器上的屬性,預設 true。來源:https://docs.gradle.org/current/javadoc/org/gradle/api/tasks/testing/TestFilter.html 。所以「在建置腳本層」成立。
- Lucene 那支腳本做兩件事。它把每個 Test 任務的 `failOnNoMatchingTests` 設成 false。接著在任務圖就緒時數全域執行的測試數,有過濾卻 0 支就丟 GradleException。來源:https://apache.googlesource.com/lucene-solr/+/refs/heads/LUCENE-9670/gradle/testing/fail-on-no-tests.gradle 。表裡說「關掉之後全部沒命中也回成功,採用的專案要另外檢查」,這個說法有支持。但腳本是靠在 `startParameter.taskNames` 找字串 `--tests`,而 `--tests` 通常被解析成選項,所以那支腳本自己可能就不觸發(我未實跑驗證)。
- 表裡引的論壇串 4171,我打開看到的內容是:唯一回覆說「不知道有解法」,貼文沒出現 `failOnNoMatchingTests`。它只能支持「廣播篩選會讓沒有那支測試的模組失敗」(錯誤為 `No tests found for given includes`)。〈PRIOR-ART〉說論壇串 25835「給的解法是在建置腳本把篩不到就失敗關掉」,我沒打開 25835,未驗證。
- Bazel:https://bazel.build/concepts/build-ref 現行可開,原文是套件包含子資料夾「除了自己有 BUILD 檔的那些」。支持表裡那句。
- PIT:`targetTests` 是帶套件的萬用字元清單,範例是 `com.your.package.*`。來源:https://pitest.org/quickstart/commandline/ 。支持。
- Android 文件:模組用「模組名加冒號」前綴指名任務。但它自己的 Gradle 範例是 `--tests '*.sampleTestMethod'`,只帶方法名。只有 adb 路徑才用「類別全名#方法」。來源:https://developer.android.com/studio/test/command-line 。所以「外面的工具定位測試都比方法名多帶一層」對 Gradle 路徑不完全成立。
- pytest:所引頁面只有 `norecursedirs` 的範例,沒列預設清單,也完全沒提 gitignore。來源:https://docs.pytest.org/en/9.0.x/example/pythoncollection.html 。預設清單在 reference 頁,我兩次都沒讀到。
- Gradle 建置快取:頁面只列 Test 為內建可快取任務,沒有示範測試任務 FROM-CACHE。來源:https://docs.gradle.org/current/userguide/build_cache.html 。論壇上也有人回報測試任務從不命中快取(例如 JaCoCo `append=true`)。這一列結論可成立,但來源只是間接支持。
- 〈表有錯記在平台資料〉那列引的兩個網址:
  - shadowaudit 那個是 404,打不開。
  - oneuptime 是個人部落格。它只說 Gatekeeper 的 webhook 預設是失敗時放行(Ignore),改成 Fail 就會變成依賴 Gatekeeper 的可用性,並附死鎖風險。它沒有直接說「守衛設定壞了就該擋」。
  - 較權威的出處是 Kubernetes 准入 webhook 文件的 failurePolicy 一節:https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#failure-policy 。我抓到的頁面在這一節前被截斷,沒能逐字核對。
  - 該文件講的是「webhook 呼叫失敗」,不是「設定檔無效」,類比只到一半。

**2. `git ls-files --cached --others --exclude-standard`**
- 來源:https://git-scm.com/docs/git-ls-files 。
- `-z` 讓檔名不加引號、以 NUL 結尾,所以不受 `core.quotePath` 影響。設計用 `-z` 是對的。
- 在子資料夾執行時,輸出相對於目前目錄;要相對專案頂層要加 `--full-name`。設計第 3 步「對平台根叫一次」若是以平台根為工作目錄執行,輸出就相對平台根,吻合。但設計沒寫是靠工作目錄還是別的方式取得這一點。
- 子模組:`--cached` 只列 gitlink(子模組那一格),子模組裡的檔不會列;`--recurse-submodules` 目前只支援 `--cached` 與 `--stage`。設計沒講。
- 巢狀的未追蹤 git repo:Git 自己的測試(t3000)顯示它只出現成一筆帶斜線的資料夾,裡面的檔不展開。這剛好符合設計想要的結果,但設計也沒講。
- 被忽略的檔:gitignore 不影響已追蹤的檔(https://git-scm.com/docs/gitignore),所以已追蹤但被忽略的檔仍會列出。未追蹤且被忽略、但需要的檔(例如本機才有的測試檔)會被丟掉。
- 稀疏簽出:`--cached` 仍會列出 skip-worktree 的檔(用 `-t` 才標得出),檔不一定在磁碟上。設計的索引是從檔案系統讀,再拿這份清單過濾,所以不會受影響。
- 「有沒有測試工具預設照版控忽略清單走」:我沒查到。pytest 和 ESLint 的頁面都沒這樣說;ripgrep 預設照 .gitignore 走但不是測試工具,我沒打開它的文件,不當來源。這一小項 ⚠ 判不準。

**3. 設定部分無效時的做法**
- 查了 CODEOWNERS、ESLint flat config、Kubernetes failurePolicy。
- GitHub CODEOWNERS:語法無效的那一行被略過,其餘照常生效,同時在檔案頁與 REST API 列出錯誤。來源:https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners 。形狀是「壞的那一塊不生效,別塊照常」,但它是放行方向。
- ESLint:沒有任何設定物件適用的檔會報錯。我沒查到「files 樣式對不到任何檔」時報錯的說法。
- 設計是「壞的那個平台判紅、別的平台照常」,是比 CODEOWNERS 更嚴的 fail-closed 版本,在守衛類工具裡合理。「設定寫錯導致檢查安靜不跑」的公開事故,我沒搜到;Gatekeeper 預設 Ignore 是同一類風險的公開說明。

**4. 依路徑覆寫的設定,鍵對不到東西時**
- 查了 CODEOWNERS(上面已記)與 ESLint。官方文件沒說「對不到任何東西」該怎麼辦,兩者我都沒查到明文。
- 這項沒有找到足夠來源。設計選擇的是「報錯」,是這類機制裡較嚴格的一種。

**5. 分批上線的空窗**
- 這一項我沒有另外搜尋。功能旗標與「擋住不一致組合」的做法、以及「只靠提示會出事」的來源,都沒查證。⚠ 交編排者。

**6. 〈不做〉與〈回退〉**
- 這一項我沒有另外搜尋。只就前面查到的內容回看:沒發現哪一項被世界經驗否定。「不開建置快取」見 F5。

方向:對 — 兩個來源都支持「每個模組用模組路徑指名自己的任務」:Android 文件(https://developer.android.com/studio/test/command-line)的模組前綴寫法,以及 Gradle 論壇串 4171(https://discuss.gradle.org/t/how-can-i-make-the-test-task-run-a-given-test-that-exists-in-only-one-subproject-without-failing-in-all-others/4171)裡廣播篩選會讓沒有該測試的子專案失敗。

## Findings

F1
severity: minor
blocking: 否 — 來源對不上,但「failOnNoMatchingTests 在建置腳本層、關掉會讓全部沒命中也成功」這個結論有 Javadoc 與 Lucene 腳本支持。
引句:「這個開關(`failOnNoMatchingTests`)在建置腳本層」
來源:https://discuss.gradle.org/t/how-can-i-make-the-test-task-run-a-given-test-that-exists-in-only-one-subproject-without-failing-in-all-others/4171 。這串只有「不知道有解法」一句回覆,沒提到這個開關。該列應改引 Javadoc 作為開關的出處,論壇串只保留「廣播失敗」那部分。Lucene 那支腳本的 `--tests` 偵測方式也不可靠,不宜當成已驗證的做法。

F2
severity: minor
blocking: 否 — 來源不夠權威,結論(守衛設定壞了要擋並讓人看得到)仍成立。
引句:「守衛的設定壞掉時該擋而不是放行,並且要讓人看得到」
來源:shadowaudit 網址是 404;oneuptime 是部落格,內容是 Gatekeeper 失敗時放行或擋下的取捨,並不是在講設定無效。較權威的出處是 Kubernetes 准入 webhook 文件的 failurePolicy 一節:https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#failure-policy 。應換掉這兩個網址,並註明那一節講的是 webhook 呼叫失敗而不是設定無效,類比只到一半。

F3
severity: minor
blocking: 否 — 來源只支持一半,「濾成版控看得到的檔」的結論有本專案自己的實跑支撐。
引句:「pytest 預設不遞迴進點開頭的資料夾、build、dist、node_modules、venv」
來源:https://docs.pytest.org/en/9.0.x/example/pythoncollection.html 只有 `norecursedirs` 的範例,沒列預設清單,也沒說跟隨版控忽略清單。這一句應改引 reference 頁的預設清單,並刪掉「測試工具的慣例」暗示它們依 gitignore 走的讀法。

F4
severity: minor
blocking: 否 — 設計沒寫、文件有寫的行為,目前只影響少見的專案長相。
引句:「平台根不是 git 專案或 git 失敗時不濾」
來源:https://git-scm.com/docs/git-ls-files 。三個設計沒講的行為:(a) 子模組只列一格 gitlink,子模組裡的測試檔不在清單內,會被當成「索引裡沒這支測試」而落回 `run_cmd`,在沒有模組指令的子模組上直接判紅;(b) 被忽略且未追蹤、但需要的檔也會被丟掉,走到同一條落回路徑,安靜用錯指令;(c) 輸出路徑相對工作目錄,設計沒寫明是以平台根為工作目錄執行。巢狀未追蹤 repo 只顯示成一筆資料夾,符合設計預期。這幾項屬於 ⚠ 要編排者確認專案是否會有子模組式的模組。

F5
severity: minor
blocking: 否 — 措辭問題,結論未被來源否定。
引句:「外面的工具定位測試都比方法名多帶一層」
來源:https://developer.android.com/studio/test/command-line 的 Gradle 範例是 `--tests '*.sampleTestMethod'`,只帶方法名;帶類別全名的是 adb 的 `class` 參數。PIT 的 `targetTests` 才是帶套件的樣式(https://pitest.org/quickstart/commandline/)。這句應限定成「PIT 與 adb 路徑」。

F6
severity: minor
blocking: 否 — 來源只間接支持,結論與使用者可自選快取並不衝突。
引句:「開快取時輸入沒變的測試任務會直接取快取而不執行」
來源:https://docs.gradle.org/current/userguide/build_cache.html 只寫 Test 是內建可快取的任務,沒示範測試任務被快取命中。論壇串顯示測試任務常因 JaCoCo `append=true` 等原因不命中快取(https://discuss.gradle.org/t/build-cache-does-not-cache-test-runs/25600)。這句只在「輸入沒變」時為真;殺傷力驗證改壞正式碼後輸入已變,快取通常不會命中。理由本身仍成立,但應補這一句限定。

最嚴重等級:minor,blocking 共 0 條。
