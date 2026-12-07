severity: minor

我在臨時複本上做了約 40 處作者沒列的改壞實驗,抓到兩類測試照綠的缺口,但都是技能文件散文或樣板字串,沒有讓測試守的必要行為出錯,所以都標 minor。

已驗主張:
- 新增四支測試都被執行器選到,案例數不是 0:`-k t_csharp_rulepack_catalog_table_checks` 24 條、`t_csharp_idioms_skill_covers_all_rules` 13 條、`t_kotlin_rulepack_sample_owner_root` 14 條、`t_csharp_rulepack_ignores_filename_only` 25 條。
- 沒裝 ast-grep 時,這幾支都會印一行說明再提前結束,不是靜默跳過。
- 規則檔 glob 改壞(`*.g.cs` 改成 `*g.cs`、`AssemblyInfo` 的 glob 只改其中一條規則、多塞 `**/bin/**` 或 `**/*.cs`)都紅。
- `ALERT_LEVEL_NAMES` 兩個值對調紅。
- 型錄兩條規則的級別欄對調紅。
- `section_table` 的 label 或必備欄位改錯都紅。
- `_alert_read` 改成不接 `UnicodeDecodeError` 紅。
- `skill_problems` 拿掉涵蓋迴圈紅。
- `compared["catalog"]` 恆為 True,由 `t_csharp_rulepack_messages_cite_catalog` 抓到;只跑 catalog_table 那支會漏,但整體有守。
- `_sample_owner` 給根卻仍用 `HERE` 紅。
- Kotlin 預設路徑 10 處輸出改壞全紅:多一行空行、兩行對調、規則數加一、stderr 多印、`--json` 型別或問題項形狀改變、問題行格式、離開碼。S21 的 Kotlin 複本改壞對照確實走預設路徑(只帶 `--sg`)。
- 舊斷言的改動是跟著行為改,沒有為了過而放寬。「沒比對」改為算問題、短列與多一格改為報欄位數,都是收緊;短字比對改成整句比對也是收緊。

未驗範圍:
- 沒跑不帶 `-k` 的全套。
- 作者聲稱的「90 處改壞」「300 條規則假包 39 秒」沒有重做。
- `r2-repair-C.patch` 只讀了測試要對照的部分。
- 沒有端到端驗證 `--format json` 在真實回合結束檢查中的實際後果。

## t1 技能文件〈回合結束檢查〉的範本其他片段沒被釘
severity: minor
blocking: 否
引句:「    check("S12 範本只指到 C# 包的接閘設定 sgconfig.yml", "/configs/ast-grep/csharp/sgconfig.yml " in cmd and "sgconfig-" not in cmd, cmd)」
file: `scripts/test_lumos.py:143438`(`t_csharp_idioms_stop_recipe_allowed`)
具體失敗場景:把 SKILL.md 範本的 `--format sarif {LINT_FILES}` 改成 `--format json {LINT_FILES}`,`t_csharp_idioms_stop_recipe_allowed` 38 passed, 0 failed。範本只釘了 `sgconfig.yml` 路徑、`{LINT_FILES}` 佔位符和 `_lint_wt_allow` 判可執行。ast-grep 會寫出 JSON 而不是 SARIF。我沒驗證實際後果,推測是回合結束檢查解析失敗而被判環境不可用、自動放行。若成立,閘會靜默失效。
重現:在複本的 `skills/csharp-idioms/SKILL.md` 把 `--format sarif` 換成 `--format json`,再跑 `python3.14 scripts/test_lumos.py -k t_csharp_idioms_stop_recipe_allowed`。
歸因:有證據的原有漏查。範本斷言不在這次差異裡,這次新增的整句比對也沒覆蓋範本。查證命令就是上面的重現,結果全綠。

## t2 整句比對只釘片語,同節的相反說法照綠
severity: minor
blocking: 否
引句:「        ("先決條件:要有排除 obj/、bin/ 的 .gitignore", "專案要有 `.gitignore` 排除 `obj/`、`bin/`"),」
file: `scripts/test_lumos.py:143438`(`phrases` 清單,同函式)
具體失敗場景:片語本身保留、後面接上矛盾的話,測試照綠。三處實測都是 38 passed, 0 failed:
- 改成「專案要有 `.gitignore` 排除 `obj/`、`bin/`(其實不需要,規則會擋掉 obj 與 bin)。」
- 把「不看資料夾名——照資料夾名略過的話」改成「也看資料夾名(obj、bin)——照資料夾名略過的話」,「規則只略過產生碼的檔名」仍在。
- 把停放級那條的「不接閘、回合結束與推送前都不會擋」改成「接閘、……都會擋」。這條 SGC-2/3/5 的整句沒有比對;`skill_codes`、`skill_covers`、`catalog_table`、`messages_cite` 也都照綠。

整句比對只擋「句子被刪或改字」,擋不了「句子還在、意思被反轉或加上矛盾補述」。另外,型錄〈告警型錄〉節首那段(改成「也用資料夾名」)完全沒有測試守。可更完整的做法是把這些句子的關鍵限定詞一起釘,或對「obj、bin 要靠 .gitignore」這個主張加一條不得出現矛盾說法的負向斷言。文件不一致會讓人誤以為規則會擋建置資料夾,但現行規則實際行為是對的,風險限於文字,所以標 minor。
重現:在複本 SKILL.md 套用上面任一處替換,再跑 `-k t_csharp_idioms_stop_recipe_allowed`。
歸因:未判定。整句比對是這次修補新增的,但這個缺口原本就存在,程式碼沒有出錯。

引句:「    check("a1 alert_catalog_problems 讀表走共用的 section_table(不自己切節、取表頭、切格)",」
file: `scripts/test_lumos.py:143152` 附近(`t_csharp_rulepack_catalog_table_checks`)

補一個觀察,不單獨列為 finding:a1 與 a2 兩條是用 `inspect.getsource` 和 `src.count` 做原始碼文字比對,屬於鏡像實作的斷言。行為面已有欄位數 7 和 5 的改壞、整包 rc1 的測試守住,所以這兩條只是多餘的脆弱點。

severity 已在檔頭寫過,結尾不重複。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp規則包地基/測試-sonnet` 已照派工詞的字面指令刪除。`/Users/enzo/harness/lumos-csharp-l4` 沒動,`git status` 乾淨。
