severity: major

說明:這一席的鏡頭是整合與證據。主線程式讀的是 `/Users/enzo/harness/lumos-csharp-l3` 現行 HEAD。對照 c555d354e,我確認 `_unseen_*`、`_tg_*`、`_RAN_EVIDENCE`、`_run_bound_tests`、`cmd_test_guard` 這幾個函式的 hunk 沒變。選擇點那批讀的是 `/Users/enzo/harness/lumos-csharp-l2b` 的 cdd0f361d。以下 file: 一律是審材外的佐證。

## 逐節

- 〈摘要〉、〈白話〉、〈為什麼〉、PRIOR-ART、RETIRE-IF:已讀。問題併在下面編號項,不另立。
- 〈現況〉:除第 73 行(見 finding 3)外,各列與主線一致。
  - 已核對:`_TG_SRC_EXTS`、`_tg_kind`、`_tg_read`、`_TG_LIMITS`、`_lint_new_guard`、`_unseen_decl`、`_unseen_guard_lines` 等,和宣稱一致。
  - `_choice_trx_read`、`_CHOICE_LANGS`、`strict_utf8`、`_TrxStream`、`_kill_run` 的 `extra_env`、`_CS_CHOICE_CFG_REL` 只在 l2b 有。
  - 主線的 `_RULEPACK_SAMPLE_RE` 只認 `.kts?`。
- 範圍 1–12、〈只提醒的類別到期重看〉、〈不做〉、〈實務隱患〉、〈用詞與出處〉、〈對不上〉、〈要人裁〉:見下列 finding。
  - 〈要人裁〉的「代裁」項目,我只核對寫法與正文、條款是否一致,不報「沒裁」。
  - 交叉引用(範圍 N、S 條款、〈要人裁〉一到十一、〈不做〉末的 REVISIT、「本節第三行」)都指得到目標。
- 〈實務隱患〉排除理由:金流、對外送出成立。
  - 不可逆那條「不改消費專案的檔」略不精確,因為 `dotnet test` 本來就會寫 `bin/obj`;這是既有行為,不算 finding。
  - 守衛面沒排除是對的。
- 〈舊否決比對〉:漏了兩條會被這份計劃推翻的既有決定,見 finding 8。

## 編號 findings

1. 範圍 9:C# 自己產生的「沒檢查到」與 `notes` 沒有資料通道,S26 在好幾條放行路徑上做不到

severity: major
blocking: 是 — 不改,實作者要自己發明資料怎麼從比對流到放行小結,很可能做出某些放行路徑上沒有 C# 沒檢查到的系統
引句:「改成併入 C# 比對自己產生的沒檢查到的檔」

`_tg_analyze` 現在只回 `(cands, err)`,有兩個呼叫端:`cmd_test_guard` 和 `_lint_new_guard`。`_lint_new_guard` 的 `g` 只有 `cands/start/no_baseline/error`。計劃沒定義 `notes` 與帶原因代碼的 unseen 怎麼經過這兩處。具體斷點如下。

- **`_codeloop_unseen_step` 的假設被打破。**
  - 它的 `guard` 格目前純從 git 算,不依賴新增告警閘。
  - `_CodeloopKg.fin` 的 docstring 寫明,所有放行早退路徑都會算這一格。
  - C# 自己的 unseen 若從 `last_lint_new["guard"]` 取,只要新增告警閘沒跑就沒有。這包括 `lv=None`、例外 fail-open、`mech_only`,以及 65b5d7971 之後「沒有遠端時本機檢查直接放行」這類早退。
  - 若改成在 `_codeloop_unseen_step` 重跑 ast-grep,又會吃掉 `_UNSEEN_BUDGET`(20 秒),也沒寫。
- **閘設成 off 時結果被丟掉。**
  - `_lint_new_off` 雖然在背後跑比對,但沒有把 `g` 放進 `out["guard"]`,骨架值是 `None`。
  - 閘 off 時 S26 要求的「沒宣告的專案 `unseen` 照樣輸出」無從取得。
- **C# 的 unseen 項目形狀不同。** `_unseen_guard_lines`、`_cl_say_unseen`、`--json` 的 `unseen.files` 現在吃 `(路徑, 副檔名, test|main)`,原因代碼的欄位名、放哪一格,計劃都沒寫。
- **`notes` 印不出來。**
  - 計劃說「新增告警閘照印但不擋」,沒說由哪支函式印。
  - `_cl_say_lint_guard_notes` 目前只印 warn 的 `new` 和 `no_baseline`。
  - pre-push 放行路徑只轉印含「提醒|受波及合約測試|表態閘|安全證據」的行(`_cl_ok_forward_re`)。
  - 不要求每行帶「提醒:」,notes 在推送時會被吞掉,跟誠實層當年「沒檢查到那行被吞」是同一類事故。
- **放行小結寫死的字句沒列。** `_cl_say_lint_ok` 有寫死的「作弊比對看過 Kotlin/Java 的改動」,C# 進來後這句不實,範圍 9 沒列它。

file: `scripts/lumos:47816-47834`、`scripts/lumos:88402-88408`、`scripts/lumos:88348-88353`、`scripts/lumos:47763-47775`、`scripts/lumos:89607-89613`、`scripts/hooks/pre-push:36`、`scripts/hooks/pre-push:709`

2. 範圍 1、9:C# 正式碼改動從誠實層提醒消失,但從來沒被比對

severity: major
blocking: 是 — 不改,誠實層對 `.cs` 正式碼變成靜默,正是 CSharp誠實層 計劃要修的事
引句:「那是 Kotlin 的正式碼偵測」

- 現行 `_unseen_guard_lines` 會印「M 支 .cs 正式碼 沒比過」。
- `.cs` 進 `_TG_SRC_EXTS` 之後,`_unseen_files(…, _TG_SRC_EXTS, …)` 把所有 `.cs`(測試與正式碼)一律當成「已認得」扣掉。
- 範圍 1 又明說 `.cs` 不送 `_tg_main_cands`。那是 Kotlin 唯一的正式碼規則 `tq/test-env-sniff`,偵測正式碼是否在偵測自己跑在測試裡。
- 結果:AI 在 C# 正式碼加 `if (Environment.GetEnvironmentVariable("TESTING"))` 這類走捷徑的程式,既沒被比、也不再被講沒比。
- 計劃對 C# 正式碼只字未提:不在 `unseen`、不在〈不做〉、不在 REVISIT。

引句:「作弊比對只看 Kotlin/Java」(〈為什麼〉第一條現況描述)

file: `scripts/lumos:58259-58263`、`scripts/lumos:88351`、`scripts/lumos:88310-88316`

3. O6 成立:範圍 10 照「工作十三第二版補丁」,補丁不在卷證,計劃正文沒寫的行為多到實作者做不出來

severity: major
blocking: 是 — 不改,範圍 10 這一半只能靠重新發明,補丁驗過的 20 條檢查與 15 個變異全部失去依據
引句:「照工作十三第二版補丁」

- 〈現況〉第 73 行「對 c555d354e 做 `git apply --check` 結束碼 0」證的是一個卷證裡沒有的檔案。
  - evidence/ 只有 w17 的 dotnet 實測輸出,沒有補丁。
  - `scripts/lumos` 從 c555d354e 到現在已動了 379 行加 80 行減。
  - 補丁碰的 `TEST_METHOD_RE` 方法名那行,l2b 已改成 `([^\W\d]\w*)`,主線是 `([A-Za-z_]\w*)`。補丁的上下文在 l2b 之上很可能對不上。
  - 計劃沒要求在 l2b 之上重驗 `git apply --check`。
- 只寫在遺失補丁裡、正文沒寫的行為:
  1. 結果資料夾在哪建、哪刪。要在 `_run_bound_tests` 的 `_one(key)` 工作者內建,並涵蓋逾時與例外。平行跑時每個 `(root, cmd)` 各一個。
  2. 環境變數怎麼給子程序。主線 `_kill_run` 沒有 `extra_env`,l2b 才有,計劃沒說範圍 10 要靠它。
  3. 結果檔讀出的資料怎麼從 `_one` 傳回結果迴圈。`seen[key]` 現在是 `(rc, tail, secs, to)` 四元組。
  4. 「方法名整個相等」要不要用 l2b 的 `_choice_cs_bound_hit`。綁定名可能是 `Class.Method`,該函式會比類別段,計劃只說「方法名」。
  5. 「說明點名結果檔與常見原因」的內容、碰到上限的說法、閘看到 `TreatNoTestsAsError` 時那一行提醒印在哪。
  6. `_RAN_EVIDENCE["csharp-xunit"]` 這一列改完長什麼樣(見 finding 4)。
  7. 「20 條檢查、逐道改壞 15 處」的內容。
- 依據不可重驗的寫法:補丁的行為清單要逐條寫進範圍 10 與條款,或把補丁存進 evidence/。做不到,〈依據來源〉那一列要標「依據不可重驗(補丁已遺失)」,〈現況〉第 73 行改成「對 l2b 之上未驗」。

file: `scripts/lumos:29417-29446`(l2b 的 `_kill_run`,`/Users/enzo/harness/lumos-csharp-l2b` 分支 csharp-l2b-design 的 cdd0f361d)、`scripts/lumos:78727-78785`

4. 範圍 10:`_RAN_EVIDENCE` 的其他讀者沒列,照字面「主控台文字不再算數」會把所有 C# 綁定測試判成不可過濾

severity: major
blocking: 是 — 不改,最自然的做法(移除 `csharp-xunit` 的 `re`,或整列拿掉)會讓每個 C# 專案的綁定測試都被擋
引句:「主控台文字不再算數。沒有結果檔 → 沒證據」

`_RAN_EVIDENCE["csharp-xunit"]` 有三個讀者,計劃只提到修法提示。

- `_ran_evidence_check` 與 `_ran_evidence_re` 取 `spec["re"]`。後者的結果當 `keep_re` 傳給 `_kill_run`,用來保住被截斷的尾巴。拿掉 `re` 這個鍵就 `KeyError`。
- `_codeloop_guard_verdict` 用 `if _RAN_EVIDENCE.get(profile): continue` 決定要不要跳過過濾能力冒煙測試。
  - 若整列被拿掉,C# 會走 `_bound_tests_filter_probe`,拿假名字跑 `dotnet test`。
  - 計劃把尾巴拿掉了,對不到測試回 0,冒煙測試因此判「不可過濾」,所有 C# 綁定測試都變 `unfilterable` 擋推送。
- `_ran_evidence_check(profile, out)` 的簽名只收文字,結果檔的讀取要接在哪沒寫。

file: `scripts/lumos:79111-79119`、`scripts/lumos:78727`、`scripts/lumos:78469`、`scripts/lumos:78526-78528`

5. 〈依據來源〉第 256 行:「放掉真刪除 3 支」的歸因沒錯,但同一列的「71%」標錯母體

severity: minor
blocking: 否 — 不改不影響實作,但會讓審查者拿 71% 當甲乙之後的準度
引句:「甲加乙之後那一層 35 支 25 真刪(71%)」

- O3 本題不成立,見最後一段。
- 這個「35 支 25 真刪」來自第一版機器分類的「真的刪掉沒補」子層(母數 268、樣本 35)。
- 甲加乙規則實際的樣本是 43 支,其中 29 真刪,等於 67%。
- 兩個數字母體不同。第 256 行同一格先寫 43/29,再寫 35/25 並標成「甲加乙之後」,會被讀成同一批。

file: `evidence/w35/out/estimate.txt:15`(第一層母數 268 樣本 35)、`evidence/w35/out/analysis.txt` 的「甲+乙」列(`sample_n: 43`、`sample_gone: 29`)

6. 範圍 7:乙的寫法跟量過的乙原型有三處不同,「乙在樣本放掉 3 支」的數字不適用於計劃寫的規則;甲量的單位是單一提交、套用的是整個推送範圍

severity: minor
blocking: 否 — 乙現在只加註不藏,規則寫偏的代價是 `filter:"B"` 標得不準;甲才會藏,下面 (c) 才是有風險的
引句:「測試檔內容的識別字含被刪正式碼的檔名主幹」

- (a) 原型的測試檔名還原(`tested_stem`)比計劃多:
  - `unit|integration|functional` 前綴、`facts`、`testfixture`、`_tests` 尾巴、前綴 `Tests_`,以及 `.split(".")[0]`。
  - 計劃只寫 `Tests`、`Test`、`Fixture`、`Spec`、`Specs`。
  - 例:`FooIntegrationTests.cs` 在原型命中,在計劃不命中。
- (b)「識別字含主幹」在原型是整個識別字相等(`s in ids`,`ids` 是識別字集合),計劃的「含」可讀成子字串,會比量過的寬很多。
- (c)「正式碼 `.cs`」:
  - 原型的被刪正式碼要排除 `path_is_test`、也排除有測試的被刪檔。
  - 計劃寫「不是測試檔」,而測試檔又是「只看內容」。放在 `Tests/` 底下的輔助檔因此算正式碼,方向接近量過會放掉真刪的「乙寬」。
  - 甲/乙的量測單位是單一提交,套用的是整個推送範圍。大範圍裡新增方法名 `Constructor`、`ToString` 這類通用名很多,舊檔 4 支方法名裡 2 支撞名就會被甲隱藏。這個失敗場景沒量過。

file: `evidence/w35/tools/lib.py.txt:139-143`、`evidence/w35/tools/pop.py.txt:17-35`、`evidence/w35/tools/pop.py.txt:66-78`、`evidence/w35/tools/analyze.py.txt:127`

7. 〈預期值表〉與〈依據來源〉引用的 Polly 提交不在卷證指定的語料裡

severity: minor
blocking: 否 — 但 S21、S22 各有一列無法照〈預期值表〉重現
引句:「開源六專案的裸倉庫在」

- 預期值表 S21 的 `Polly 949768fbd5`、S22 的 `Polly 4db5034629` 都是九專案(工作三十五)裡的 Polly。
- `corpus-cs/` 只有 CommunityToolkit-dotnet、msal-dotnet、nodatime、npgsql、Sonarr、stryker-net 六個。
- S21 的「乙命中」正例剛好只有這一列(Polly)。其他列的提交我都用 `git cat-file -t` 查過,存在。

8. 範圍 1:`_tg_rb_entry` 改用另一個常數,正面推翻既有測試與一條已審的設計,〈舊否決比對〉沒列

severity: minor
blocking: 否 — 實作者會碰到測試變紅,但計劃沒預告要改哪幾支簽過的測試
引句:「不跟 `_TG_SRC_EXTS` 共用」

- `t_honest_tg_rb_entry_reads_src_exts` 釘的正是「紅燈版內嵌路徑的副檔名檢查讀 `_TG_SRC_EXTS`」。它把常數換成含 `.cs`,斷言 `.cs` 路徑「不再因副檔名判不合法」。這跟 S36(`.cs` 一律判不合法)正面相反。
- `t_honest_test_guard_names_unseen_cs` 的預設前置在 `.cs` 不在常數時唸「作弊比對只看 Kotlin/Java」,常數預設改了就紅。
- `Systems/test-guard` 的 WHY 行(`_tg_rb_entry` 與寫入端共用同一套;第 49 行誠實層)是被推翻的既有決定,〈舊否決比對〉沒有任何一列處理它們。
- 改 `test_lumos.py` 要先簽名,計劃應列出要改的測試。

file: `scripts/test_lumos.py:164436-164451`、`scripts/test_lumos.py:164355-164359`、`docs/lumos-toolchain-knowledge/Systems/test-guard.md:40`、`docs/lumos-toolchain-knowledge/Systems/test-guard.md:49`

9. 〈只提醒的類別到期重看〉與 RETIRE-IF:量法依賴的資料不存在

severity: minor
blocking: 否 — 回頭條件量不到,等於 CLAUDE.md 說的「純散文的回頭條件」
引句:「到期那天對接上的 C# 專案這 12 週的每個推送範圍重跑」

- 治理帳 `bound-tests` 事件只有 `gate/kind/hard/nodes/note`,沒有平台欄位。
  - `unfilterable` 的 `note` 是固定字串「證不出測試真的跑過,綠不可信」,沒有「沒讀到結果檔」這個原因。
  - REVISIT「數治理帳裡 C# 綁定測試『沒讀到結果檔』的次數」因此數不出來。
  - 範圍 10 沒有加欄位這一項。
- 新增告警閘事件只計 `fail-open/skipped/skipped-env/warned/relax-deferred/no-baseline` 六種,乾淨放行不記帳。
- 計劃沒說「這 12 週的每個推送範圍」從哪來(消費專案的推送歷史工具鏈列不出)。
- 引句:「數治理帳裡 C# 綁定測試」

file: `scripts/lumos:78232-78252`、`scripts/lumos:48291`

10. S29 預期值:綁不存在的名字不會是「沒證據」,會是「懸空」

severity: minor
blocking: 否 — 手動驗證時預期值對不上實際輸出,但兩種結果都擋推送
引句:「綁不存在的名字 應 判沒證據」

- `_run_bound_tests` 對 `status != real` 的項目直接回 `red`「綁的測試在程式碼裡找不到(懸空)」,不會走到跑測試與結果檔。
- 要得到「沒證據」,要用「存在但篩選選不到」的名字,例如被 `#if` 排除在編譯外。
- 預期值表同一格還寫「存在性檢查靠 S38 讓 NUnit、MSTest 認得」,等於自己承認這個流程。

file: `scripts/lumos:78700-78705`

11. 範圍 10 與 S38:`TEST_METHOD_RE` 擴充的幾處不一致與缺漏

severity: minor
blocking: 否 — 實作時會發現測試紅,但條款字面無法照寫成立
引句:「`[TestCaseSource(…)]` 單獨出現」

- 範圍 1 把 `TestCaseSource` 與「含 `TestMethod`」列為測試屬性,範圍 10 與 S38 卻把 `[TestCaseSource(…)]` 單獨出現、`[TestMethodExtension]` 當成不算測試。同一個屬性名兩邊判法相反。
- S38 的「字串裡」反例:
  - `csharp-xunit` profile 沒設 `comment_strip`,預設 `c-style` 只剝註解、保留字串內容。
  - 字串裡寫著 `[TestMethod] public void E()` 簽章照樣比得中。
  - Java profile 為此用 `c-style+strings`。計劃沒要求改 `TEST_PROFILES["csharp-xunit"]`。
  - 測試若直接對 regex 跑,註解反例也會失敗,因為剝註解在 `discover_test_methods` 裡不在 regex 裡。
- 受影響的其他讀者沒列:
  - 受影響測試(testmap)直接對原文跑 `method_re.finditer`,不剝註解。
  - `attr_hint` 還寫「[Fact]/[Theory]/[SkippableFact]」。

file: `scripts/lumos:6312-6320`、`scripts/lumos:7169-7180`、`scripts/lumos:7192-7207`、`scripts/lumos:75495`

12. 範圍 1、7、8:三處內部描述互相打架

severity: minor
blocking: 否 — 條款 S1、S22、S23 對檔名不是 UTF-8、整檔刪除的歸屬會有兩種讀法
引句:「檔名不是 UTF-8 的照現況成 `tq/unreadable` 候選」

- 範圍 1 說 `.cs` 在 `_tg_kinds` 之前分流,太大或讀不出「不出 Kotlin 那套 `tq/unreadable`」。
- 範圍 8 卻說檔名不是 UTF-8 的 `.cs` 照現況成 `tq/unreadable` 候選。現況的這支檢查在 `_tg_sort_changes`,位置在 `_tg_kinds` 之後,提前分流就走不到它。
- 範圍 7 引句:「接在 `_tg_test_rules`」。C# 測試檔提前分流,不會進 `test_files`,那一層看不到被刪的 C# 測試檔。
- S18 引句:「每條 C# 規則 應 恰有一列」,但範圍 6 又說 `tq/unparsable` 不在表裡。

file: `scripts/lumos:58466-58481`、`scripts/lumos:58516-58531`

13. 範圍 3:`StringAssert` 的期望值位置只寫「MSTest 的」,沒說怎麼分框架,評量腳本其實不分

severity: minor
blocking: 否 — NUnit 專案的 `StringAssert.Contains(expected, actual)` 會把位置判反
引句:「MSTest 的 `StringAssert` 是第二個」

- 量測腳本對任何 `StringAssert` 一律取第 2 個引數,不分框架。
- 語料裡 NUnit 專案(Sonarr、nodatime、npgsql)的 `StringAssert` 若存在,位置會被判反。
- 計劃沒有「怎麼判這支檔是 MSTest 還是 NUnit」的機制。⚠ NUnit 的 `StringAssert` 引數順序我憑記憶,不屬於可查的官方來源,請編排者自行核對。

file: `evidence/w51-narrow/variants.py.txt:11`

14. 範圍 4:「判法照第三版丙」的原型檔不在卷證,只能由乙版還原

severity: minor
blocking: 否 — 乙版加一行修正可還原,但計劃正文沒寫修正的內容
引句:「判法照第三版丙」

- evidence/ 有 `w35/tools/cs_tg_v3b.py.txt`,沒有 `cs_tg_v3c.py`。
- 乙版 `SKIPUNCOND` 那一行多跳脫了一層;丙版只改這一條,S3 預期值表有改壞後的字面,可還原。
- 但範圍 4 把「照原型」當規格,應把那兩條正則逐字寫進計劃。

file: `evidence/w35/tools/cs_tg_v3b.py.txt:24-26`

15. 範圍 10:綁定測試的比對語意跟同一份結果檔的另一個讀者不同,〈實務隱患〉說「接受」但沒講為什麼

severity: minor
blocking: 否 — 假綠的範圍小,但跟 l2b 的讀法分岔
引句:「任一個通過就算」

- l2b 的 `_choice_cs_no_result` 與 `_choice_cs_bound_hit` 讀同一種結果檔,但遇到同名跨類別時要求「全部被執行」,並在綁定名帶類別段時比對類別段。
- 範圍 10 對同一份結果檔只寫「方法名整個相等」「任一個通過就算」,綁 `A.M` 卻只有 `B.M` 通過時判綠。
- 計劃沒說為什麼不沿用 `_choice_cs_bound_hit`。

file: `scripts/lumos:29726-29736`、`scripts/lumos:29683-29707`(兩處都是 l2b 的 cdd0f361d 版本)

16. 〈回退〉與落地順序:兩半都依賴 l2b,「互不相依」只對回退成立,計劃沒寫前置條件

severity: minor
blocking: 否 — 〈現況〉標題有「疊在選擇點那批之上」,但沒有前置閘
引句:「兩半互不相依,可以分開退」

- 比對那半依賴 l2b 才有的 `_RULEPACK_SAMPLE_RE` 衍生(主線只認 `.kts?`,S1 的 `.cs` 樣本排除在主線過不了)與 `strict_utf8`。
- 綁定測試那半依賴 `_choice_trx_read`、`_TrxStream` 與 `_kill_run(extra_env)`。
- 計劃沒有「選擇點回指計劃 done 才開始」的前置條件、REVISIT 或 `[when-status:]`。
- 範圍 10 對 `TEST_METHOD_RE` 的改動跟 l2b 改同一個正則,合併時會衝突。
- 主線只有 `_choice_scan_each`、`_CHOICE_MERGE_*`、`_choice_shard_scrub_env`;計劃寫「照 `_choice_scan_each`」時沒標它是主線有的。

引句另附:「實作會疊在」。

17. 範圍 8:ast-grep 逾時沒有定義數值,也沒說跟新增告警閘的截止時間怎麼接

severity: minor
blocking: 否 — S24 的「逾時」場景沒有可驗的數字
引句:「ast-grep 不在、逾時或整批加逐檔都失敗」

- 選擇點的 ast-grep 呼叫有自己的逾時參數。
- `_lint_new_guard` 的截止時間來自 `lint_new.budget_sec`(預設 300 秒),比對耗時不算進檢查命令預算。
- 範圍 8 與 S31 的 120 秒上限沒有說逾時用哪個數、是整批還是每檔,也沒說跟 `deadline` 的關係。

file: `scripts/lumos:82468-82472`、`scripts/lumos:47744-47747`

18. 範圍 10:去掉尾巴後 `guard kill` 對 C# 的判定類別會變,計劃沒提

severity: minor
blocking: 否 — 只在「名字存在但篩選選不到」時影響
引句:「內建指令改成 `dotnet test --filter FullyQualifiedName~{method}`」

- `guard kill` 與 `_kill_run` 共用平台的 `run_cmd`,基準 `rc != 0` 時判 `abort`「baseline 非綠」。
- 去掉 `TreatNoTestsAsError` 後,篩選選不到的情況基準是 rc=0,壞版也 rc=0,判成 `survived`,讀起來像測試沒殺傷力而不是沒跑到。
- 這份計劃只處理綁定測試閘,沒提 kill 這個讀者。

file: `scripts/lumos:29570-29579`、`scripts/lumos:29634-29638`

## 編排者指定題

**O3 不成立:**「放掉真刪除 3 支」確實是乙單獨放掉的,不是甲乙合計,歸因沒寫錯。

- `evidence/w35/out/analysis.txt` 的規則列:
  - 甲 `sample_true_dropped: {}`(樣本 64 支,放掉 0 支真刪除)。
  - 乙 `sample_true_dropped` 是 `{看不出理由:1, 重複測試清理:1, 專案撤掉:1}`(共 3)。
  - 甲加乙同樣是這 3 支。
- 這 3 支與〈要人裁〉五寫的「無理由 1、重複 1、專案撤掉 1」一致。
- 〈要人裁〉五改成「乙照列加註、甲照舊不列」的依據成立。
- 如果歸因寫成甲乙合計,失效的會是〈要人裁〉五「甲照舊不列」那一半。
- 同一格附帶的兩個問題見 finding 5 與 6。

**O6**:成立,見 finding 3。

最嚴重 severity:major,blocking 共 4 條(finding 1、2、3、4)。
