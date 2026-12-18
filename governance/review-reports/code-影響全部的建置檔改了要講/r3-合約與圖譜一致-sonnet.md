severity: minor

沒有附加段(派工詞沒附固定席節點)。你要我查的 `.warming` 鎖檔不存在,不用處理。

我在 `git clone` 複本(890e92a1d)裡做了查證:`t_gradle_buildish_name`(59 綠)、`t_e2e_gate_build_files`(66 綠)、`t_e2e_gate_say_build_files`(49 綠)、`t_e2e_gate_buildsrc`(66 綠)全綠。我另外用 `python3.14 -B` 載入 `scripts/lumos` 手算了 S1 的 21 列(五種建置類檔名、新增的相依鎖定檔兩列、反例),結果全對。S2 的相依鎖定檔列、S4 五列,以及計劃表裡 S2、S3 約 30 列舊列,都有測試逐列守著,也全綠。我沒有另外隨機挑 10 列手算。

擋下訊息我實際造了兩次。一次是 `gradle/libs.versions.toml`,一次是帶萬用字元的 `ci/x[1].gradle` 加 `ci/ok.gradle`。印出的原因句、「在意的原因」、「接下來」跟 skill 與計劃寫的辨識字樣和補法都對得上,只有下面 G2 的措辭省略。程式碼本身我沒有找到文件說會擋但實際不擋的地方。

## G1 計劃還留著「五條」「五種」的舊數字
severity: minor
blocking: 否 數字對不上,但不會讓人做錯事。
- 文件:`Projects/影響全部的建置檔改了要講_計劃.md` 的〈名詞〉建置類檔名現在列了六類(第一輪補了相依鎖定檔)。
- 還寫「五」的地方有四處:
  - 〈做法〉「照〈名詞〉那五條回真假」。
  - 〈同步清單〉「寫明建置類檔名那五條」。
  - S1 條款「五種建置類檔名回真」。
  - S1 預期值表「只認那五條」。
- 程式:`_gradle_buildish_name` 實際有六個分支。
引句:「照〈名詞〉那五條回真假,只做字串比對」

## G2 計劃引的擋下原因句沒逐字對上程式
severity: minor
blocking: 否 只是省略了設定檔路徑,語意不變。
- 計劃〈擋下訊息〉引的模組那一段寫「加進 e2e.app_dirs」。程式(`_e2e_gate_uncovered_block`)印的是「加進 .lumos/macrobench.json 的 e2e.app_dirs」。
- 全域建置檔那一段也有同樣的省略,兩處都漏了「.lumos/macrobench.json 的」。
- 系統筆記 `Systems/android-e2e-acceptance.md` 有一條 WHY 把句子引成「確定不影響 App 才免除」。程式實際印的是「確定不影響 App 才加進 non_app_dirs」。
引句:「這幾支建置檔不屬於任何模組、卻會影響整個專案怎麼建出來,驗收設定沒涵蓋」

## G3 兩份筆記對 `non_app_dirs` 一項管到哪裡的說法不一致
severity: minor
blocking: 否 程式沒問題,是筆記沒跟上。
- `Systems/android-e2e-acceptance.md` 第一條 WHY 仍寫「只管到底下的下一個建置檔資料夾為止」。
- `Projects/Android端到端驗收_計劃.md` 已改成「下一個模組資料夾(有建置檔的資料夾,或 git 根以外的建置根)」。
- 程式實際行為是後者。計劃 S3 表「`non_app_dirs` 列 `tools`,改 `tools/gen/README.md` 仍擋」就是例子,`tools/gen` 沒有建置檔。

## G4 「兩類同時擋下」那條 WHY 一行講了兩件事,綁的測試只守其中一半
severity: minor
blocking: 否 屬於筆記格式與綁定的細節。
- 那一行同時講「`gate_code` 記最前面那類、另記全部類別」和「訊息兩段都印、結尾與合主線各一次」。
- 綁的是 `t_e2e_gate_say_build_files`,它只斷言訊息那一半。
- 治理帳的 `gate_code` 與 `gate_classes` 是在 `t_e2e_gate_build_files` 守的,斷言在該測試的「S2 治理帳」兩段。
- 計劃 S5 核對表說已把訊息措辭那一半拆成獨立一行,但拆的是模組那一段措辭。這一條仍是兩件事。
- S5 表還寫「另加三條 WHY…再拆一行」。實際新增了五條,第二輪的「寫不進清單逐檔問」那條沒列進去。
引句:「代碼審第一輪再把第三條裡講訊息措辭的那一半拆成獨立一行」

## G5 skill 沒補「寫不進清單的檔」那一種出口;總路線與 Systems 列舉漏了相依鎖定檔
severity: minor
blocking: 否 訊息本身會給出口,不會讓人做錯。
- `skills/lumos-android-evidence/SKILL.md` 的建置檔那一段只講「加進 `e2e.app_dirs`」或「逐一寫進 `non_app_dirs`」。
- 遇到 `ci/x[1].gradle` 這類檔,這兩種補法都寫不進設定。實際訊息另給「改檔名、搬淺、或把上層資料夾列進 `app_dirs`」。skill 沒提,也沒提兩類同時擋下時兩段並印。
- 總路線第四批前半寫「做了」的列舉是「根建置檔、設定檔、版本目錄、包裝器設定」,漏了相依鎖定檔。`Systems/android-e2e-acceptance.md` 的全域建置檔那條 WHY 也一樣。
- `Systems/gradle模組認法.md` 與計劃有寫相依鎖定檔。
引句:「要重新驗收的把那支檔加進」

## G6 幾處說明檔 / 刪檔措辭過寬或沒補
severity: minor
blocking: 否 都是描述範圍的措辭。
- `Projects/Android端到端驗收_計劃.md` 寫「還漏的是…這次被刪掉的全域建置檔」,沒限定「直接放在 git 根」。實際放在子資料夾建置根的,刪掉後會落回模組那一擋照樣擋。計劃自己 r1 說要在四處限定,這處沒改到。
- README 兩語都只寫「被刪掉」,漏了「換成符號連結」。計劃〈不做〉和 Issue 都有寫。
- 計劃〈回退〉「什麼時候退」寫「只改說明檔的推送被擋」。計劃自己的設計(S2、S3 的 `android/README.md`、`tools/gen/README.md`)就是會擋,讀起來矛盾。
- 計劃〈現況〉兩條沒標「改之前」。一條說擋下訊息把建置邏輯歸在不用驗那邊;另一條說判定用 `_gradle_build_dirs_at`,現在已是 `_e2e_gate_tree`。

## G7 ⚠ 依據來源的一句事實我沒能確認
severity: minor
blocking: 否 屬於依據出處的核對。
- 計劃〈依據來源〉寫「6.4 以前…放 `gradle/dependency-locks`(Gradle 10 起不再讀)」,並引用 `docs.gradle.org/current/userguide/dependency_locking.html`。
- 我用 WebFetch 讀該頁。它確認 `gradle.lockfile` 和 `buildscript-gradle.lockfile`。但沒提 `settings-gradle.lockfile`、`gradle/dependency-locks`,也沒提「Gradle 10 起不再讀」。
- 頁面反而寫舊格式在新鎖定檔缺該設定時仍會被使用。WebFetch 是小模型摘要,不算定論,交編排者判斷要不要補出處。
- file: `scripts/lumos:95580` `_gradle_buildish_name` 實作了這幾種名字。

## 其餘核對無誤的重點
- 改壞統計的加減:73 − 2 = 71、65 + 4 = 69、69 − 7 + 11 = 73,合計 75 處、73 紅、2 等價,前後一致。
- 擋下類別與治理帳:`gate_code` 取最前面那類、`gate_classes` 一律帶、控制字元清除、「(共 N 支)」顯示上限,都符合計劃與測試。
- 計劃 REVISIT(2027-03-31)與 RETIRE-IF 引用的日期一致。
引句:「第一次 73 處:65 處測試翻紅,8 處沒紅」

最嚴重等級:minor;blocking 共 0 條。
