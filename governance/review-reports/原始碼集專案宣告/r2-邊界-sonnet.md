severity: minor

整份讀完,沒有找到會讓實作者做出壞系統的洞,但有 8 條 minor 的精度與缺列問題。以下是查證結果。

查證方式:
- 用 `python3.14 -B` 把 `scripts/lumos` 當模組載入,純函式實測。
- 預期值表 S1 最後一列的十二個輸入,現有的 `_choice_skip_dir_ok` 答案全部吻合。
- `<dir>/**` 的比對語意與「路徑剛好等於 dir 不算命中」也吻合:`benchmark` 對 `benchmark/**` 回 None。

---

### b1
severity: minor
blocking: 否。實作者會在接線時卡住,但現有測試會當場紅,不會出壞系統。

- 段落:〈逐個入口〉表的 `cmd_home_check`(提交前)與 `_unseen_prep` 兩列。
- 問題一:`_unseen_prep` 的簽名寫成 `(rr, rng)`,現況是 `_unseen_prep(rr, rng, deadline, decl)`。
  - 現有的 `decl` 參數是「測試平台宣告的副檔名」,第一行就是 `exts = decl`。
  - 回傳字典裡已有 `"decl"` 鍵,`memo["decl"]` 也存在,都是另一種意思。
  - spec 沒說 `source_sets` 的宣告用什麼參數名與鍵名,只能撞名或自己猜。
- 問題二:`_nodehome_staged_route_tests(repo_root, B, N, changed_paths, tree, vault_rel)` 沒有 `cfg` 參數。
  - 它在裡面自己用 `_nodehome_config` 算 `cfg` 與 `old_cfg`。
  - spec 說「放進既有 cfg」和「兩份版面也帶」,但沒說宣告怎麼進到這支函式,也沒說 `old_cfg` 那邊怎麼辦。
- 問題三:`_nodehome_required` 的其他呼叫端傳的 `cfg` 沒有 `source_sets` 鍵。
  - 例如傳 `{"ignore": []}`,以及 `_nodehome_ledger` 自己算的 `cfg`。
  - spec 只寫「從 `cfg` 取」,沒寫缺鍵時當空。照字面用 `cfg["source_sets"]` 會 KeyError。
- 佐證:
  - `scripts/lumos:103673` `_unseen_prep(rr, rng, deadline, decl)`,`exts = decl` 在 103687 附近。
  - `scripts/lumos:61259` `_nodehome_staged_route_tests` 與 61290–61302 自算 `cfg`、`old_cfg`。
  - `scripts/lumos:71757` 傳 `{"ignore": []}`。
  - `scripts/lumos:61783` `_nodehome_ledger`。
- 引句:「`_unseen_prep(rr, rng)` | 範圍起點 | 版面第四格(`_unseen_files` 把沒被看的檔分成測試與正式碼)」

### b2
severity: minor
blocking: 否。缺列的是實作者要猜的邊角,不會讓規則答錯。

- 段落:〈讀哪一版〉「各種讀不到怎麼辦」、預期值表 S2。
- 問題:已經算出可信版本、但接下來讀設定檔失敗的情況沒寫。
  - `_lumos_config_at_ref` 回 `git-failed`。
  - 時間預算用完時,`_json_at_ref` 在剩餘 ≤0 時回 None,也會落到這一格。
- spec 的警告句只有 `_TRUSTED_REF_WHY_SRCSET` 的三句,管的是算不出可信版本。第 115 行的「git 失敗或逾時」讀起來管的也是那一段。
- 既有的 `_choice_skip_dirs_at` 對這格是無條件回固定警告 `_CHOICE_SKIP_GIT_FAIL`,不看工作目錄。spec 沒說這裡學誰。
- 後果:`main` 型宣告(往嚴的那種)在逾時下靜默掉成照名字規則,等於少檢查,而且沒有警告可寫。
- 逾時的傳法也含糊:表裡沒說哪幾個入口有 `deadline`,第 117 行只說「有的把它傳進來」。
- S2 的預期值表沒有任何「git 失敗」或「逾時」的列,第 197 行的條款文字也沒列。
- 同類遺漏:「原文有 `source_sets` 這個字」若照既有寫法用位元組子字串判斷,UTF-16 編碼的設定檔(PowerShell 的 `>` 重導會產生)不含 ASCII 的 `source_sets`。這種檔讀不懂,又沒有警告。
- 佐證:
  - `scripts/lumos:79270` 附近 `_lumos_config_at_ref` 的 `git-failed`。
  - `scripts/lumos:95387` `_choice_skip_dirs_at`,以及 `b"skip_dirs" not in raw.stdout` 的位元組判斷。
- 引句:「找不到主線、沒有共同祖先、git 失敗或逾時 → 工作目錄那份設定檔的原文有 `source_sets` 才回一行警告」

### b3
severity: minor
blocking: 否。實作者會做出對的規則,但驗收表漏列崩潰型輸入。

- 段落:〈設定鍵〉`kind` 規則、預期值表 S1 第 3、5 列。
- 問題:`kind` 只列了 `device-test`、`Test`、空字串、數字。
  - 沒有 `["test"]`、`{}`、`null`。
  - 實作若寫成 `kind not in {"main","test"}`(集合成員判斷),放進清單或物件會丟 `TypeError: unhashable type`,推送閘當掉,不是警告。
- `source_sets` 本身的列「字串或物件」也沒分清空值:`""`、`{}`、`false`、`0`。
  - 這些在布林判斷裡都是假,實作若寫 `if not v: return` 會靜默當沒寫,與第 212 列的「警告」矛盾。
  - 既有函式用的是 `is None`。
- 沒列的 `dir` 輸入:`app/src/abTest//`(先去一個斜線後剩 `app/src/abTest/`,切段出現空段,應壞)。表只有 `a//b`。
- 引句:「`kind` 是 `device-test`、`Test`、空字串、數字 | 空的宣告、一行警告 | 〈設定鍵〉:只收 `main` 與 `test`」

### b4
severity: minor
blocking: 否。「空白」沒定義,各實作答案不同。

- 段落:〈設定鍵〉「任何一段的頭尾有空白算寫壞」、預期值表 S1 第 5 列。
- 問題:表只列了半形空白。
  - 實測 `_config_glob_error("a/b\u3000")` 與 `("a/b\u00a0")` 都回 False,`_path_special_chars` 也不擋(Zs 類不在 `_PATH_SPECIAL_CATS`)。
  - 若實作用 `seg != seg.strip()`,全形空白與不換行空白會被擋;若用 `startswith(" ")` 就放行。
- 放行的後果:`benchmark\u3000` 成為合法宣告,永遠對不到任何檔,而且沒有警告。這正是 spec 自己想用這條規則避免的靜默失效。
- 引句:「這個鍵另外加兩條:任何一段的頭尾有空白算寫壞」

### b5
severity: minor
blocking: 否。只有極端輸入才會踩到,而且只是慢和吃記憶體。

- 段落:〈設定鍵〉`why` 規則、〈效能〉、〈實務隱患〉「資源」。
- 問題:`why` 長度與設定檔大小都沒有上限。
- 實測 `_real_chars("字"*5_000_000)`:2.3 秒、尖峰記憶體約 354MB。它內部是 `re.findall` 建整個清單。
  - 每個入口各讀一次,一次推送經過 5–6 個入口,每次都重算。
  - 50 項各有數 MB 的 `why` 時,一次推送前檢查可能要幾分鐘和數 GB。
  - `_json_at_ref` 讀 git 內容也沒有大小上限。
- 效能量測只做了「兩萬條路徑」。我量了 30 萬條路徑 × 50 項、每條路徑重組樣式清單的版本:整趟 8.7 秒。
  - 每支檔有家對 B 與 N 兩側各掃一次,再加上其他入口,大型單一儲存庫會累加到數十秒。
  - spec 的「合計不到半秒」只對兩萬條路徑成立。
  - `_srcset_declared` 必須掃完全部項目(取段數最多),不能像 `_choice_skip_hit` 那樣第一個命中就停。
- 引句:「2026-12-17 設計審邊界席實測 200 項對兩萬條路徑約 1.9 秒(每條約 95 微秒),所以上限定 50 項」

### b6
severity: minor
blocking: 否。定義與正規式不一致,表裡沒有分界列。

- 段落:〈名詞〉「有官方保證的前綴」、〈設定鍵〉`main` 規則。
- 問題:名詞寫「原始碼集名以 `test`、`androidTest` 開頭」,但實作依據 `_SRCSET_SURE_TEST_NAME_RE` 是 fullmatch `(?:test|androidTest)(?:[A-Z]\w*)?`。
  - 實測 `testing`、`tests`、`testdata`、`test_x`、`androidTests` 都不是「有保證」(`.match` 會認、`.fullmatch` 不認)。
  - `{"dir":"app/src/testing","kind":"main"}` 按名詞是違規,按正規式合法。表 S1 第 219 列沒有這個分界列。
- 同類:`main` 的祖先宣告(例如 `shared`=main)會把非「有保證」的測試資料夾翻成正式碼。
  - 包括官方的 `androidInstrumentedTest`、`androidDeviceTest`,以及 `app/test/X.kt`、`app/tests/a.py` 這種不在 `src` 底下的測試資料夾。
  - 實測 `app/tests/a.py` 現在 `_scan_test_path` 為真,按 spec 宣告 `app`=main 後會變假。
  - 第 237 列只明寫 `commonTest` 的結果。
  - 方向是「多看」,不危險,但「官方保證」的保護範圍只涵蓋 `src` 底下的 `test*` 與 `androidTest*`。
- 佐證:`scripts/lumos:94823` `_SRCSET_SURE_TEST_PAT` 與 `_SRCSET_SURE_TEST_NAME_RE`;`scripts/lumos:94857` `_srcset_sure_test`。
- 引句:「建置外掛保證那不是正式碼,寫了就是寫錯。」

### b7
severity: minor
blocking: 否。需要特定的怪異巢狀宣告才會出現。

- 段落:〈設定鍵〉第 105 行「`main` 的宣告對有官方保證的測試原始碼集無效」。
- 輸入:宣告 `bench`=test 與 `bench/src`=main(S1 第 220 列容許 `app` 這種上層與 `src` 結尾的 `main`),路徑 `bench/src/androidTestDemo/res/layout/x.xml`。
- 問題:規則是「命中的 `main` 當沒命中,往上找 `test` 項也不用找,直接回 None」。
  - 回 None 之後走名字規則。這支非 Kotlin 或 Java 檔不符 `_srcset_is_test_code`,字面樣式也不命中,實測 `app/src/androidTest/res/x.xml` 為假。
  - 結果是作者明明宣告了整個 `bench` 是測試,這支檔卻被當正式碼。
- 這是第 105 行「也不用找」那句造成的:較不具體的 `test` 項被丟掉,而名字規則對這種檔答非測試。
- 預期值表第 237、238 列只涵蓋 `app`=main 與 `app/src`=test,沒有這個三層組合。
- 引句:「往上找下一個段數較少的 `test` 項也不用找,直接回 None、照名字規則」

### b8
severity: minor
blocking: 否。文件精度問題。

- 段落:〈實務隱患〉「資料狀態五問」的「時間——…同一個範圍重跑答案相同」。
- 問題一:這句不成立。
  - `_lens_trusted_ref` 在「起點在主線上」時直接用起點本身。
  - 範圍 `A..B` 的 A 是分支上的提交時,取 `merge-base(A, 主線)`。
  - 分支合進主線之後,A 變成主線的祖先,可信版本變成 A 自己,A 那一版的設定檔(含分支上新寫的宣告)就此生效。同一個範圍重跑,答案相反。
  - 這個行為本身合乎「合進主線才生效」,但「答案相同」不是真的。
- 問題二:淺層複製(CI 常見的 `fetch-depth: 1`)下 `merge-base` 找不到共同祖先,回「沒有共同祖先」。
  - 於是本機推送前宣告生效,CI 這邊宣告不生效,只留一行警告,兩邊答案不一致。
  - 〈實務隱患〉和〈回退〉都沒列這一項,只講了版本不同步。
- 佐證:`scripts/lumos:79270` 附近 `_lens_trusted_ref` 的文件字串(「起點在主線上就是起點本身」)與 merge-base 回 1 的處理。
- 引句:「時間——宣告跟著範圍起點那一版走,同一個範圍重跑答案相同」

---

### 已讀、無 finding 的節與判斷
- 〈名詞〉〈為什麼〉〈需求原話〉〈現況〉〈範圍〉:已讀,無 finding。
- 〈設定鍵〉其餘規則:已讀,以下輸入實測符合 spec。
  - 結尾兩個斜線、單一斜線、開頭 `./`、絕對路徑,都被 `_config_glob_error` 或空段擋掉。
  - 同一 `dir` 的 NFC 與 NFD 寫法,各段轉 NFC 後視為重複。
  - 大小寫不同的 `dir`:路徑比對區分大小寫,不算重複,spec 已寫明。
  - `dir` 不是字串:被 `_config_glob_error` 的 `isinstance` 擋掉。
  - 「段數相同的兩項不可能同時命中」成立:`dir` 不含萬用字元,兩個同段數的前綴必為同一個 `dir`,而重複已被擋。
  - `dir` 指到檔案或不存在的路徑,只是永遠不命中,spec 已寫明。
  - 路徑的檔案側:
    - 反斜線和絕對路徑本來就不會出現在 git 路徑。
    - 路徑等於 `dir` 不算命中。
    - 刪除的檔與改名的檔都用新路徑問,與既有略過資料夾一致。
- 〈宣告怎麼答〉〈逐個入口〉:
  - 對照 `_choice_is_test`、`_nodehome_is_test`、`_scan_test_path` 的所有呼叫點,spec 列的接入或不接清單完整,沒有漏列的呼叫端。
  - 版面第四格、舊版面靠 `len(layout) > 3` 相容,成立。
  - `_is_code_file`、`_choice_skip_dir_ok` 傳預設或寫死的空版面,不受影響,屬實。
- 〈不變的幾處〉〈不做〉〈回退〉〈依據來源〉:已讀,無 finding。
- 預期值表:
  - 預期值本身具體、可寫成斷言。
  - S1 第 223 列(十二個輸入)全數對得上。
  - 缺列的部分見 b2、b3、b4、b6、b7。
- 實務隱患鏡頭:
  - 併發:無。只讀 git 與設定檔,沒有共用寫入。
  - 資源:見 b5。
  - 回滾:spec 寫的是整個提交 revert,舊版會忽略這個鍵。我在 `_nodehome_config` 與 `_lumos_config_at_ref` 看到的是只取自己要的鍵,沒找到會因未知頂層鍵而報錯的檢查,這個說法可採信。
  - 金流、對外送出、不可逆:spec 的「已排除」成立。

### 固定席節點判斷
- `Systems/gradle模組認法`:不影響。共用分類四支不改、不讀宣告,「只做字串運算」那句仍成立。
- `Systems/pitfalls-code-loop`:不影響。風險型樣與分級不讀宣告,只有提問類加選填參數,預設空時走原路徑。
- `Systems/棧別提問表態閘`:不影響。只在 `_stack_platform_excluded` 與 `_kt_sit_path_ok` 加選填參數,沒宣告時答案不變。
- `Systems/每支檔有家`:不影響。宣告成 `test` 只放掉要家的要求,宣告成 `main` 只會多看。回頭重讀、漂移與舊帳不接,方向是多看。
- `Systems/test-guard`:不影響。測試防竄改與 Room 守衛不讀宣告。
- `Systems/規格閘`:不影響。`_is_code_file` 簽名不動,仍算程式檔。
- `Systems/android-e2e-acceptance`:不影響。`_e2e_default_excluded` 不讀宣告,指紋仍用被推送那一版的設定。

涉及的程式檔:`/Users/enzo/harness/lumos-toolchain-srcset2/scripts/lumos`(行號見各條)。

最嚴重 severity 是 minor,blocking 共 0 條。
