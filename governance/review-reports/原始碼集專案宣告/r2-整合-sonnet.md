severity: major

## 整體

我逐節讀完 spec,並對 `scripts/lumos`、`scripts/test_lumos.py` 與各筆記查證過。

函式存在性和簽名這類基本假設大多成立:
- `_nodehome_in_stack_test_dir` 確實是唯一拆版面的地方,而且已相容短版面。
- `_choice_skip_dir_ok` 的檢查順序與 spec 描述一致。
- `_trusted_decl_ref`、`_lumos_config_at_ref` 等函式都在。

`rejections` 裡相關的否決有三條,都沒被撞到:
- 「讀工作目錄或範圍起點」。
- 「兩邊都用主線版」。
- 「工具自己看資料夾名猜」。

我沒動 repo,也沒建臨時目錄。

下面 2 條是 major,其餘是同步清單漏列與措辭精度。

## 發現

### g1 `main` 宣告「連字面樣式也蓋掉」在風險掃描主路徑上做不到
severity: major
blocking: 是。照字面實作,單元測試會過,但端到端的行為和 spec 承諾不符。

- spec 位置:〈宣告怎麼答〉表的 `_scan_test_path` 一列「假,連字面樣式命中也蓋掉」、預期值表 S3 第三列(`app/src/main/java/com/x/test/Foo.kt`)、〈不變的幾處〉。
- 問題:
  - `_pitfall_diff_collect` 收進 `changed_lines`、`added_lines` 的條件是 `_stack_changed_ok`,而它用的是字面樣式,spec 又明訂不改它。字面命中的檔根本進不了這兩個表。
  - 所以對字面樣式命中的檔宣告 `main`,情境題、棧別適用清單、行數門檻都不會變。
  - 但 `for f in added` 那一圈的 `stack_qs` 並不經過 `_stack_changed_ok`。`_scan_test_path` 一放行,`stack_questions` 就多出整組 kt 題,`_by_stack` 與 applicable 卻是空的。這是一個對不上的半套結果。
  - 〈不做〉第三條自己寫「正式碼的套件資料夾剛好叫 `test` … 不在這份修」,跟 S3 第三列互相矛盾。
  - S5、S7 只驗宣告成 `test` 與 `abTest` 這類字面不命中的路徑,漏不出這個洞。
- 佐證:
  - `scripts/lumos:80751` `_stack_changed_ok` 含 `not _PITFALL_DIFF_TEST_PAT.search(cur_file)`。
  - `scripts/lumos:81384-81399` 增行與刪行都先過 `_stack_changed_ok` 才進 `changed_lines`、`added_lines`。
  - `scripts/lumos:81417-81421` `for f in added: if _scan_test_path(f): continue`,這裡的 `added` 沒過濾。
  - 我實跑確認:`app/src/main/java/com/x/test/Foo.kt` 的 `_stack_changed_ok` 為 False,`_scan_test_path` 為 True。
- 修法:二選一。
  - 把 `main` 的覆蓋範圍縮成「只蓋名字規則」,不蓋字面樣式。
  - 或明寫「字面樣式命中的檔,`main` 宣告無效」,並把 S3 第三列改成這個預期。

### g2 `Systems/android-e2e-acceptance` 在 lands_in,同步清單卻沒列,而它的決策行會被這份弄成錯的
severity: major
blocking: 是。漏列的是決策行,而且會讓人照舊說法做錯決定。

- spec 位置:front matter 的 `lands_in`、〈依據來源〉「實機驗收不讀宣告」、〈同步清單〉(沒有這一篇)。
- 問題:那篇有一行結構化的 WHY,`[代價:跨平台的 commonTest、androidUnitTest 這類測試資料夾照舊在驗收範圍,改測試也要重跑實機;等後一半計劃的專案宣告]`。
  - 這份〈不做〉第一條明訂實機驗收不讀宣告,只能用它自己的 `exclude`。
  - 所以那句「等專案宣告」變成指向一條不存在的出路。照它做的人會寫 `source_sets`,卻擋不住重跑實機。
  - 這份的 S6 又規定同步清單每一處都要改到,漏列這篇就改不到。
- 佐證:
  - `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:94`,逐字見上。
  - 前一半計劃 `Projects/原始碼集分類統一判測試_計劃.md:299` 有同樣的括號「等後一半的專案宣告」。spec 只點了「等後一半的專案宣告」一句要改寫,沒說 e2e 那篇也要同步。
- 修法:同步清單加一條,把 e2e 筆記那行 `[代價:…]` 改成「宣告也不涵蓋;要少重跑實機用 `e2e.exclude`」。

### g3 前一半留下的「後一半」指標,同步清單只接住一部分,gradle 那條還明說「不用改」
severity: minor
blocking: 否。只是舊指標沒收尾,不會做出錯的程式行為。

- spec 位置:〈同步清單〉的 `Systems/gradle模組認法`(「刻意不問這支分類的…不用改」)、`Systems/pitfalls-code-loop`(只列「規則包樣式…後一半改樣式時一起收」那一句)、前一半計劃那一條。
- 沒接住的現存指標:
  - `Systems/gradle模組認法.md:63` 寫「這些歸總路線第二批的後一半」。這份把那些項目都裁成不做,指標該改成指到這份〈不做〉。
  - `Systems/pitfalls-code-loop.md:367` 寫「留給總路線第二批的後一半一起裁」(架構對齊與舊檔清單),spec 只列了 368 那條。
  - `scripts/lumos:50060`、`scripts/lumos:50067` 的 `_scan_test_path` 說明寫「留給總路線的後一半」、「同樣留給後一半」。〈同步清單〉只說「準則段補上宣告」,沒說這兩句要改。
  - 前一半計劃有幾處指到「後一半」,spec 只點了四種(回頭條件、「沒有讓專案宣告例外」、「等後一半」、新增告警閘)。下列行號也要改:
    - `:25`
    - `:43`
    - `:149`
    - `:151`
    - `:156`
    - `:200`
    - `:373`
    - `:378`
    - `:395`
    - `:292`(退版條件寫「把後一半計劃的專案宣告提前」)
  - `Projects/Android多模組版型語料與基線_計劃.md:27` 的 RETIRE-IF 寫「要等後一半」,spec 沒列。
- 修法:同步清單補上述各處,或寫一句通則「全 repo 的『後一半』指標逐處改成指向這份」。

### g4 英文版指令參考漏列,06 手冊「三列放一起」也對不上
severity: minor
blocking: 否。只是文件精度。

- spec 位置:〈同步清單〉「說明文件」那一條。
- 問題:
  - 專案開關表有中英兩份,目前同為 16 列。`docs/指令參考.md:162` 與 `docs/command-reference.md:164` 的表頭說明一致。spec 只列中文那份,英文那份會漂移。
  - 「跟略過資料夾、角色鏡頭、目標架構那三列放一起」不精確。這三者在 06 手冊裡不相鄰:
    - `choice.skip_dirs` 寫在選擇點兩列(22、23 行)。
    - `review_roles` 在 54 行。
    - `arch_targets` 在 55 行。
  - `docs/指令參考.md` 的專案開關表目前沒有 `choice.skip_dirs`、`arch_targets`、`review_roles` 任何一個。表頭說「多數檢查讀的是被推那個提交裡的版本」。新加的 `source_sets` 讀主線可信版本,這行要明寫例外,否則照表頭字面會被讀反。
- 佐證:
  - `skills/lumos-project-notes/commands/06-代碼審與推送.md:22,23,54,55`。
  - `docs/指令參考.md:162-163`。
  - `docs/command-reference.md:164`。
- 修法:同步清單加 `docs/command-reference.md`,並把「三列放一起」改成實際位置。

### g5 `_unseen_prep` 的簽名寫錯,而且它同時供應測試防竄改與新增告警閘的「沒看提醒」
severity: minor
blocking: 否。後果只是提醒文字的分類數,但 spec 對「不接」的描述會失準。

- spec 位置:〈逐個入口〉表的 `_unseen_prep(rr, rng)`、〈不變的幾處〉、〈同步清單〉的 test-guard 一行。
- 問題:
  - 實際簽名是 `_unseen_prep(rr, rng, deadline, decl)`。第四個參數 `decl` 已經被「測試平台宣告」佔用,回傳字典也有 `"decl"` 鍵。新加的 source_sets 宣告會撞名,spec 沒處理。
  - `_unseen_files` 有三個消費者:選擇點(`choice`)、測試防竄改(`guard`)、新增告警閘(`lint`)。見 `scripts/lumos:103843-103846`,另有 `:50833`、`:69548` 兩處直接呼叫。
  - 版面第四格一接進去,測試防竄改與新增告警閘的「改到 N 支測試檔、M 支正式碼」分類也跟著宣告變。這和同步清單寫的「測試防竄改照舊不當測試」、〈不變的幾處〉寫的「新增告警閘…不讀宣告」不一致。
- 佐證:
  - `scripts/lumos:103673`(簽名)。
  - `scripts/lumos:103703`(回傳的 `"decl"` 與 `"layout"`)。
  - `scripts/lumos:103735`(`_choice_is_test(path, pr["layout"])`)。
  - `Systems/test-guard.md:49`(「沒看提醒」那條)。
- 修法:
  - 新參數另取名,例如 `srcset_decl`。
  - 二選一:要嘛 spec 明寫 guard、lint 兩個消費者的提醒分類隨宣告,要嘛 `_unseen_prep` 只給選擇點用的那份版面接宣告。

### g6 宣告怎麼進到手工組的 `cfg` 沒交代,提交前的測試路由會讀分支自己那版
severity: minor
blocking: 否。只影響額外測試路由證據,而且是只多不少的方向。

- spec 位置:〈逐個入口〉`cmd_home_check`(提交前)那一列「`_nodehome_staged_route_tests` 的兩份版面也帶」。
- 問題:
  - `_nodehome_staged_route_tests(repo_root, B, N, changed_paths, tree, vault_rel)` 簽名裡沒有 `cfg` 或宣告。
  - 它在函式內自己用 `_nodehome_config(repo_root, config, from_snapshot=True)` 從 `tree` 與 `B.where` 讀設定,這是被檢查那一版,不是可信版本。
  - 實作者最順手的做法是把 `source_sets` 加進 `_nodehome_config`,那就會讀到分支自己的宣告,違反 spec 的主論點。
  - 其他手工組的 `cfg` 也沒有 `source_sets` 鍵:`scripts/lumos:71757` 的 `{"ignore": []}`,以及 `scripts/lumos:61778` 健檢用的 `cfg`。spec 寫「從 `cfg` 取」,必須用 `.get`。
- 佐證:
  - `scripts/lumos:61259-61304`(`_nodehome_staged_route_tests` 內部自建 `cfg` 與 `old_cfg`)。
  - `scripts/lumos:71757`。
- 修法:spec 明寫這個函式多收一個宣告參數、由 `cmd_home_check` 傳入;或寫明這個函式不接,並列入「不接」清單。

### g7 實務隱患只提 `test` 寫太寬,沒提 `main` 寫在上層資料夾的後果
severity: minor
blocking: 否。方向是多擋不是少查,但隱患節沒記這個失敗模式。

- spec 位置:〈實務隱患〉第一條、預期值表 S3 的 `app`=`main` 那一列。
- 問題:把 `app` 整個宣告成 `main`,依 spec 自己的 S3 表:
  - `app/src/commonTest/…` 會變成 `main`。
  - 排在測試地圖前面,所以 `app/src/main/…/FooTest.kt` 這類檔名測試、`app/tests/…` 也會被當正式碼。每支檔有家要求有家,選擇點開始挑測試檔的行。
  - 防線只擋了 `test`、`androidTest` 開頭的原始碼集,沒擋這些。
  - 〈實務隱患〉只寫了「太寬會安靜少查」,沒寫「太寬的 `main` 會安靜多擋」。
- 佐證:spec 本身的預期值表 S3 第 237 列(`app`=main 下 `app/src/commonTest/kotlin/a/T.kt` 預期為 main),以及 `_nodehome_is_test` 的宣告排在測試地圖前面的設計。
- 修法:實務隱患補一條,並加 REVISIT。

## 檢查項逐條結論

- **既有合約行、RULE、決策衝突**:沒找到會被這份直接破壞的 ★INVARIANT★ 或合約行。這幾篇 Systems 筆記都沒有這類行。以下幾條決策仍然成立:
  - `Issues/各棧測試資料夾被當成要家`:「不動測試地圖的判定」。
  - 前一半計劃:風險分級不受設定影響。
  - 各篇已有的 e2e 決定:指紋用被推那一版選檔。
- **守衛測試會不會被打紅**:`t_srcset_single_source` 列名的四支函式不變,`t_srcset_callers`、`t_android_layout_corpus` 都用 1 到 2 個位置參數呼叫,加選填參數與第四格不會紅。測試裡沒有檢查版面長度或函式簽名的斷言。S4 的簽名比對是新測試,不是舊測試被打紅。
- **總路線後一半逐項去向**:八項都有交代。分別是測試地圖、架構對齊、風險型樣、三支寬判法、規則包樣式、新增告警閘、專案宣告四種、版型語料的兩類,以及實機驗收預設排除。實機驗收預設排除是靠〈不做〉第一條間接交代,沒明講「`commonTest` 照舊不排除」,但可接受。
- **前一半 REVISIT 與實務隱患指向後一半的**:同步清單接住了 2027-01-31 那條 REVISIT 和另外三句,其餘見 g2、g3。
- **設定鍵文件位置**:見 g4。消費專案目前只有 06 手冊知道 `arch_targets` 等鍵,這份加在 06 與專案開關表是對的,只缺英文那份。
- **舊否決**:沒撞到。三條都對得上:
  - 「讀工作目錄或範圍起點」。
  - 「兩邊都用主線版」。
  - 「工具自己看資料夾名猜」。

## 實務隱患鏡頭

- **回滾**:退版後設定檔留著 `source_sets` 無害。頂層未知鍵沒有任何載入檢查會報錯(我 grep 過 `scripts/lumos`)。選擇點帳與實機驗收指紋都不受宣告影響,這點成立。
- **升級順序**:新舊工具混用的後果,spec 〈回退〉已寫。
- **併發、資源、金流、對外送出、不可逆**:同意 spec 的「無」,因為只讀 git 與設定。
- **效能**:每個入口固定多三次 git,沒用這功能的專案也付這個成本,因為不能先看工作目錄決定要不要讀。這是 spec 刻意取捨,可接受。

## 固定席節點逐條判

- **`Systems/gradle模組認法`**:不破壞。「分類函式只做字串運算」那句成立,因為宣告是當參數傳進來。要改的是第 63 行與「會認錯」清單,見 g3。
- **`Systems/pitfalls-code-loop`**:不破壞合約,但 `_scan_test_path` 的 `main` 蓋字面樣式那個行為有 g1 的洞,第 367 行漏列(g3)。
- **`Systems/每支檔有家`**:不影響。版面加第四格相容舊形狀;「不動測試地圖的判定」維持;這篇沒有 ★ 合約行。
- **`Systems/android-e2e-acceptance`**:行為不被破壞,因為實機驗收不讀宣告。但那篇的 WHY 代價句會失真,見 g2。
- **`Systems/棧別提問表態閘`**:不破壞。補「與主線宣告成測試的資料夾」那句屬實;`main` 宣告的半套效果見 g1。
- **`Systems/test-guard`**:測試防竄改本身不讀宣告,不影響。但同一支 `_unseen_prep` 供它的沒看提醒用,見 g5。
- **`Systems/規格閘`**:不破壞。`_is_code_file` 不傳版面,小改動閘的擴散判定不變,同步清單那句補例外即可。
- **`Issues/各棧測試資料夾被當成要家`**:不影響。「不動測試地圖」的決定被這份尊重,不改測試地圖。

## 各節

- 〈名詞〉、〈為什麼〉、〈需求原話〉、〈現況〉:已讀,無 finding。
- 〈範圍〉:已讀,無 finding。
- 〈做法〉設定鍵與讀哪一版:已讀,無 finding(跟 `_choice_skip_dir_ok` 與 `_trusted_decl_ref` 對得上)。
- 〈宣告怎麼答〉:g1、g7。
- 〈逐個入口〉:g5、g6。
- 〈不變的幾處〉、〈效能〉:已讀,無 finding。
- 〈同步清單〉:g2、g3、g4。
- 〈不做〉、〈驗收條款〉、〈預期值表〉、〈依據來源〉、〈回退〉、〈實務隱患〉:已讀;g1、g7 與上面各條相關,其餘無 finding。
- 〈審計修正紀錄〉、〈實作紀錄〉:已讀,無 finding。

## 檔案路徑

- `/Users/enzo/harness/lumos-toolchain-srcset2/governance/review-reports/原始碼集專案宣告/r2-snapshot.md`
- `/Users/enzo/harness/lumos-toolchain-srcset2/scripts/lumos`
- `/Users/enzo/harness/lumos-toolchain-srcset2/scripts/test_lumos.py`
- `/Users/enzo/harness/lumos-toolchain-srcset2/docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md`
- `/Users/enzo/harness/lumos-toolchain-srcset2/docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md`
- `/Users/enzo/harness/lumos-toolchain-srcset2/docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md`
- `/Users/enzo/harness/lumos-toolchain-srcset2/docs/command-reference.md`

最嚴重 severity 是 major,blocking 共 2 條(g1、g2)。
