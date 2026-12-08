severity: minor

整體判斷:三問都對齊,沒有第二種做法,也沒有跨層直呼。唯一的發現是規則檔多了鄰居都沒用的 `note:` 欄位,結構是對的,只算 minor。

## 修補差異(r2-repair.patch)有沒有改對
- **取圍欄**:`_kt_fence_blocks(_ktpack(), sec, "csharp")` 是 Kotlin 測試共用的那支。C# 既有測試本來就用 `_ktpack()` 載共用自檢(`scripts/test_lumos.py:142489`),所以沒有新增做法。
- **取一節**:`_cssec_md_section(skill, "## 指標當驗收證據")` 是資安那批既有的函式(`scripts/test_lumos.py:143627`),也是 `or ""` 的寫法,跟鄰居一樣。
- **回傳內容有沒有失準**:新函式回傳的內容多了標題行,舊切法沒有。我逐條核對 S7、S8 的斷言(條款行比對 `- [S\d+]`、收費字眼掃描、`sec.replace(c, "")`、`_CSMC in sec` 等),標題行不會讓任何一條失準。
- **標題比對**:新函式要求整行等於標題。技能檔實際是 `skills/csharp-idioms/SKILL.md:200` 的 `## 指標當驗收證據`,對得上。
- **分級字典**:`cs-metriccollector-null-scope` 已併回 `_CSPACK_LEVELS` 的字面值(`scripts/test_lumos.py:142371` 起),結尾註解跟鄰居的寫法一致。
- **實跑**:`python3.14 scripts/test_lumos.py -k csharp_idioms_metric` 24 項全過。

## 三問
1. **分層與依賴方向:對齊。**
   - 規則放 `configs/ast-grep/csharp/rules-unwired/`,樣本放 `samples/bad|good/<規則 id>/`(跟 `cs-async-void`、`cs-task-result` 等同一個樣子)。
   - 型錄 SGC-4 那一列插在 SGC-3 和 SGC-5 之間,六欄,級別寫「停放」。
   - 技能檔新節在〈檢查閘接法〉(含〈資安自寫規則〉)之後、〈選擇點〉之前,是 `##` 級,跟〈選擇點〉同級。
   - 測試新增的 `t_csharp_rulepack_*`、`t_csharp_idioms_*` 放在 C# 那一帶,重用 `_cssec_need_sg`、`_cspack_lines`、`_cspack_repo`、`_ktpack`、`_cssec_md_section`、`_kt_fence_blocks`,沒有繞過去直接呼叫別層。
   - `scripts/lumos` 與共用自檢 `configs/ast-grep/kotlin-android/check.py` 都沒改。`_alert_bad_good_present` 只要求壞例資料夾裡至少一支命中,known-miss 檔放進去不會卡它。
2. **命名與錯誤處理:大致對齊,一處 minor。**
   - 規則 id 以 `cs-` 開頭,訊息開頭是 `[SGC-4]`,忽略清單那份跟 `cs-async-void` 一字不差。
   - 測試名、樣本命名(`known-miss-`、`review-fp-`)、本機沒有 ast-grep 時的處理(印一行說明後 return,或走 `_cssec_need_sg` 的 `_SrcOnly`)都跟鄰居一樣。
   - 不一致的是 a1。
3. **第二種做法:沒有。**
   - 唯一新寫的輔助函式是 `_csmc_source`(把形狀表排成一支 C# 檔並記行號)。測試檔裡沒有等價的既有函式,可以保留。
   - 取圍欄與取一節兩處的第二種寫法已在修補裡移除。
   - ⚠ 交編排者:`known-miss-` 前綴只由新測試逐支對照,共用自檢不認它。沒有鄰居可以對照,也沒有既有做法可套,我不硬判。

## a1:規則檔另開 note 欄位
severity: minor
blocking: 否
引句:「note: 工廠從測試主機拿:factory.Services.GetRequiredService<IMeterFactory>()。舊碼真的用靜態 Meter、只能傳 null 時,那批測試要設成不平行。」
file: `configs/ast-grep/csharp/rules-unwired/cs-metriccollector-null-scope.yml:18`
- **差異**:整個 `configs/ast-grep` 底下(含 Kotlin 包)只有這一條規則用 `note:`。`grep -rn "^note:" configs/ast-grep` 只有這一行,`check.py` 裡也沒有讀 `note` 的地方。
- **鄰居的寫法**:把改法併在 `message:` 裡,例如 `cs-auth-open-redirect-nonliteral` 的訊息後半就是改法。
- **後果**:改法有一半在 `message`、一半在 `note`。SARIF 或自檢只讀 `message`,消費端看不到這句。
- **性質**:結構正確、沒有壞行為,只是跟鄰居寫法不同。

## 圖譜鏡頭固定席
- `Systems/csharp規則包`(家):改動落在它管的規則包。計劃寫回的是這一篇,對齊。
- `測試假綠形態`(★INVARIANT★ 還原翻紅釘要有前置斷言證明現場成立):新測試有 `★前置★` 和 `★對照★`(同一支檔換成字面 null 就要報),不影響。
- `arch-alignment-lens`、`測試執行器`、`test-quality-handbook`:本審查的依據。重用既有函式的結論見上面三問。
- `授權與歸屬`:沒動授權檔,新檔也沒進 vendored 白名單,不影響。
- `bound-tests-gate`、`canary-audit`:沒有新增合約行,不影響。
- 其餘列名的節點(guard-kill、slim-*、lumos-cli-* 等):這份 diff 沒碰,不影響。
- 殘留與外部碼表那兩段:鏡頭自己說算不出,本席沒有新增殘留問答。

## 已驗與未驗
- 已驗:修補差異全文、新規則檔與鄰居規則檔比對、型錄一列、技能檔新節、相關測試實跑。
- 未驗:沒有跑不帶 `-k` 的全套,也沒有跑 `-k choice`。
