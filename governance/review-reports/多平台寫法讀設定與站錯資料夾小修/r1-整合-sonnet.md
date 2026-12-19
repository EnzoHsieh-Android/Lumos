severity: major

審查依據:逐節讀完凍結 spec,對照 `/Users/enzo/harness/lumos-toolchain-mmfix` 的程式與筆記。所有交叉引用的目標都存在:三篇問題單、`Systems/test-profile-multiplatform`、`Projects/子資料夾裡的Gradle根_計劃`。每個引用的〈什麼條件算修好〉點次也都對得上。S5 的診斷我實跑確認過。把 TMPDIR 設到 `/private/tmp` 底下跑 `-k t_kill_log_fail_excerpt`,結果是 2 條斷言紅。那一輪的暫存現場已用字面路徑刪掉。

## Findings

1. 〈範圍〉1 的鏡頭備援段沒定義「測試檔屬於哪個平台」,照做沒有確定做法。
severity: major
   blocking: 是 判準:實作者必須自行發明歸屬規則,不同選擇會得到不同的測試名清單,屬可執行性缺口。
   引句:「鏡頭備援對每支測試檔用各平台的測試方法寫法抽名字」
   - file: `scripts/lumos:87445-87500`。`_lens_fallback` 的測試檔集合來自平台無關的 `_testmap_is_test`,拿的是 base 樹的 git 相對路徑。
   - file: `scripts/lumos:7422-7500`。`load_platforms` 回的平台根是 `(repo_root/root).resolve()` 的絕對路徑(已解連結)。鏡頭的 `root` 沒解連結,macOS 的 `/var` 對 `/private/var` 會讓前綴比對失敗。修正關卡那處的 `scripts/lumos:29415-29445` 都特地用 `realpath`。
   - 以下情況 spec 都沒說:
     - 兩個平台的 `exts` 重疊(`playwright` 與 `node-jest` 都含 `.ts`),該取哪個、還是都抽?
     - 平台根重疊(一個 `.`、一個 `android`)時用哪個?
     - 檔案不在任何平台根下時怎麼辦?
     - 平台根在工作樹不存在、但在 base 樹存在時怎麼辦?`load_platforms` 是用工作樹檢查根存不存在。

2. 〈驗收條款〉與〈預期值表〉的測試證不出「聯集」和「各平台」。
severity: minor
   blocking: 否 判準:只是測試覆蓋偏薄,不改設計。
   引句:「修正關卡取各平台測試檔的聯集」
   - S1、S2 的每一列都只有一個平台。把實作改成只看 `default_platform` 的壞法,這幾列照樣綠。
   - 範圍 2 說「子資料夾只有門檻檔、git 根有設定檔時也擋」,但 S4 沒有這一列。
   - `_e2e_wrong_root` 只認 `macrobench.json`,所以門檻檔那條規則靠的是它的既有行為,沒有新測試守。

3. 〈範圍〉2 重用 `_e2e_wrong_root_blocked` 的同一句訊息,對 macrobench 的用途不貼切。同時,相關說明沒列進落點,三個月後會跟現實不符。
severity: minor
   blocking: 否 判準:只是說明字串與筆記會舊,沒有行為錯。
   引句:「直接叫 `_e2e_wrong_root_blocked`,跟實機驗收同一句」
   - file: `scripts/lumos:59523-59530`。訊息寫死「實機驗收的設定、素材(.maestro)與紀錄都以 git 根為準」。`lumos macrobench` 在比對基準、判門檻時,使用者看到的是 `.maestro` 與紀錄,但它沒碰這些。
   - 同檔的 `_e2e_wrong_root_blocked` docstring 寫「實機驗收六個子指令開頭各問一次」,加了 macrobench 這個呼叫端後就不準了。
   - file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:102` 與 `:124`,都把這個擋法限定在 `lumos android-e2e` 六個子指令。這篇不在 `lands_in`,spec 也沒說要改。
   - file: `docs/lumos-toolchain-knowledge/Projects/子資料夾裡的Gradle根_計劃.md:135-136`,寫的是「不處理 `macrobench --check-config`」。這份是歷史計劃,可不改。

4. `_git_toplevel` 多一個呼叫端,但所在節點的呼叫端清單會變舊。
severity: minor
   blocking: 否 判準:只是筆記清單過期,不影響行為。
   引句:「判法用既有取 repo 根的唯一一支 `_git_toplevel`」
   - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:111`。它的 WHY 逐一列出呼叫端:lint-new、`_impact_wt_nofilter`、`cmd_impact_diff`。
   - `lands_in` 有這篇,但 spec 只說「說明寫進」,沒說要更新這個清單。
   - 該節點管 `scripts/lumos`,卻沒寫負責範圍,是既有缺口。

5. `code-loop --repo` 的擋下沒說覆蓋哪些子指令。
severity: minor
   blocking: 否 判準:行為方向清楚,只是邊界沒寫,測試也只守 check。
   引句:「`lumos code-loop` 帶 `--repo` 而那個資料夾不是它所在 git 工作樹的最上層時,擋下(rc 2)並講最上層在哪」
   - file: `scripts/lumos:106240-106270`。`--repo` 的解析是 pass、skip、dispositions、blind-judge、recall-miss、check 共用的。
   - 擋在共用入口,等於這幾個子指令全擋。擋在 check 分支內,則 pass 與 skip 仍會寫到子資料夾。
   - S3 只測 check。
   - 另外,`_git_toplevel` 問不出來回 None 時放行,所以「不是 git 專案照舊」成立。但資料夾若在別人的 git 工作樹底下卻沒有自己的 `.git`,就會被擋。這是預期方向,spec 沒寫。

6. 修正關卡:單一平台出錯會抹掉全部平台的結果,抵觸〈實務隱患〉「相對被核對的樹」的規則。
severity: minor
   blocking: 否 判準:邊角情況,結果是少一句提示而不是錯誤放行。
   引句:「原本「設定讀不懂就當沒有」的包法要保留」
   - file: `scripts/lumos:29135-29148`。現行的 `relative_to` 與 `except Exception` 整段包住,出例外就 `cache["tests"] = set()`。
   - `load_platforms` 允許 `root` 寫成 `../x`(`resolve()` 後在樹外),此時 `relative_to(tree)` 會丟 `ValueError`,整份聯集變空。
   - 這正是這次要修的「少一句提示、不出聲」。
   - 同檔 `scripts/lumos:29415-29445` 已有處理平台根在樹外的先例(`unpinned`),spec 沒說沿用。

7. 鏡頭改走 `load_platforms` 會多出 stderr 警告與重複提醒,spec 的〈實務隱患〉只講了修正關卡那邊。
severity: minor
   blocking: 否 判準:只是多印提醒,不影響判定結果。
   引句:「設定檔壞掉時平台資料與單平台讀法會各印一次「讀不了」提醒」
   - `load_platforms` 會檢查平台根在工作樹存不存在,並印警告。鏡頭用的是 base 版設定,分支若刪了那個資料夾就會誤警告。
   - file: `scripts/lumos:105140-105175`(`_unseen_decl`)與 `scripts/lumos:32715-32760`(`_kill_cfg_load`)。這兩處有現成寫法:收起 stderr,並還原 `_PLATFORM_ROOT_WARNED` 記號。
   - 鏡頭是在派工掛鉤裡跑,spec 沒說要不要沿用。
   - 此外,base 設定若寫了未知 profile,舊路徑(`load_test_profile`)會默默退回 C#,新路徑會丟 `ValueError` 變成「略(算不出)」。這是行為變化,spec 沒提。

8. S5 只有 manual 驗證,而且 `/private/tmp` 環境下「兩種路徑寫法」的覆蓋會失效。
severity: minor
   blocking: 否 判準:修的是測試本身,覆蓋弱化不影響功能。
   引句:「暫存放 `/private/tmp` 底下也綠」
   - file: `scripts/test_lumos.py:150780-150790`。`_SRA_GRADLE_RUNNER` 目前刻意印兩種寫法(真實路徑與字面路徑),用來證明 `_kill_mask_paths` 兩種都遮。
   - file: `scripts/test_lumos.py:54908-54945`。執行器把 `tempfile.tempdir` 與 `TMPDIR` 都換成 `gctl-run-*` 根。
   - TMPDIR 在 `/private/tmp` 底下時,新做法算出的字面等於真實路徑,兩行變成同一種寫法,「兩種都遮」在這個環境下沒被驗到,只剩預設的 `/var/folders` 環境有。
   - 子行程取暫存字面靠的是環境變數繼承。`_kill_run` 只在 dotnet 指令才改 TMPDIR(`scripts/lumos:34423-34430`),所以這次沒問題。
   - 這個修法只有 manual 條款、沒有自動測試能抓回歸。

## 逐節結論

- 〈為什麼〉〈需求原話〉〈不做〉〈依據來源〉〈回退〉:已讀,無 finding。第三件的診斷我跑出同樣的 2 條紅,成立。
- 〈實務隱患〉:有 finding,見 6、7。「推送前掛鉤帶的是 git 根,不受影響」我查證屬實:`scripts/hooks/pre-push:38` 取的是 `--show-toplevel`,`.github/workflows/ci.yml:42` 與 `:426` 都帶 `--repo .`,且 CI 跑在根目錄。
- 〈範圍〉3 與 4:已讀。範圍 3 見 finding 8。範圍 4 的狀態更新沒問題。

## 固定席逐條判

- `Systems/代碼審修正關卡`、`Systems/派工鏡頭`:不影響。兩篇都沒有寫 `test_profile` 的合約或宣稱,只有 finding 3、4 與 7 提到的說明要補。
- `Systems/pitfalls-code-loop`:不影響合約,但 `_git_toplevel` 的呼叫端清單會舊,見 4。
- `Systems/macrobenchmark-adapter`:不影響。它宣稱的只有 e2e 段格式的驗證入口,擋下是在讀設定之前,不改格式驗證。
- `Systems/test-profile-multiplatform`:不影響。`load_platforms` 的回傳形狀不變,只多了呼叫端。「平台根警告同一次只印一次」這條規則仍有效,見 7。

## 實務隱患鏡頭

- 金流:無。不碰付款或點數。
- 對外送出:無。只印訊息。
- 不可逆:無。擋下只回 2,不寫帳、不刪檔。
- 守衛面:只會多擋、不會少擋,這點成立。
- 併發與資源:無新增。多一次 `git rev-parse` 與一次 `load_platforms`,成本小。

總結:最嚴重等級 major,blocking 是 1 條(finding 1),其餘 7 條 minor、blocking 否。
