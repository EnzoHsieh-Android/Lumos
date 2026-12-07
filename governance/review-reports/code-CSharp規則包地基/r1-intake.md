# code-CSharp規則包地基 r1 收貨(2026-12-07)

分級 standard:正確性-sonnet(pack-C)、測試-sonnet(pack-T)、架構對齊-sonnet(pack-C、pack-D)。整份 4598 行(含設計計劃與設計審卷證),拆三包審:C 1005、T 989、D 256。
裁定處標:編排者依使用者「無人值守，你幫我做最佳判斷」授權代裁,待使用者複核。

## 機械收貨

- 三份報告從逐字稿原樣存檔;`report-normalize` 三份都已是正規化格式;`quote-check` 對 r1-snapshot.patch 三份全數錨定。
- 席位臨時目錄 `/tmp/lumos-seat-work/code-CSharp規則包地基` 收齊後已刪。

## 重現表(編排者)

| id | 做了什麼 | 結果 |
|---|---|---|
| c1 | 同一支 `catch { }` 的檔放在 `…/bin/app/src/Z.cs` 與 `…/ok/app/src/Z.cs`,用 C# 包接閘設定、絕對路徑掃 | HIT 重現:bin 祖先 0 筆、一般 1 筆 |
| t1 | 複本的 SKILL.md 把「超過 50 支就不檢查」改成「超過 500 支就不檢查」,跑 `-k csharp_idioms_stop_recipe` | HIT 重現:14 passed、0 failed |
| a1 | 席位附重現(型錄 SGC-2 列多塞一格,自檢 rc0;`section_table` 會報欄位數) | 採信(席位附命令與輸出,未另跑) |
| t2 | 席位附重現(Kotlin 預設路徑多印一行、輸出寫死,S21 照綠) | 採信(席位附命令與輸出,未另跑) |

## 先查世界

- PRIOR-ART(c1,規則層 ignores 對絕對路徑):查 ast-grep 官方 Configuration Reference 與 project config(https://ast-grep.github.io/reference/yaml.html 、https://ast-grep.github.io/guide/project/project-config.html)。文件只寫 `files` 優先於 `ignores`、`ruleDirs` 相對 sgconfig.yml,沒寫 `ignores` 的 glob 對哪一段路徑比對;以席位與編排者實跑為準(絕對路徑每一層祖先都會被比)。採用:不再用目錄名 glob,改用檔名 glob。
- PRIOR-ART(c1,哪些檔名算產生碼):Roslyn 以檔名慣例認產生碼(`.designer.cs`、`.generated.cs`、`.g.cs`、`.g.i.cs` 結尾等,dotnet/roslyn issue 3705 https://github.com/dotnet/roslyn/issues/3705 談這組啟發式);ReSharper/Rider 預設清單含 `*.designer.cs`(https://www.jetbrains.com/help/resharper/Reference__Options__Code_Inspection__Generated_Code.html);開源專案的 .editorconfig 用 `[*{_AssemblyInfo.cs,.g.cs}] generated_code = true`(cloudevents/sdk-csharp)。採用:ignores 改成檔名清單(`.g.cs`、`.g.i.cs`、`.generated.cs`、`.Designer.cs`/`.designer.cs`、`.AssemblyInfo.cs`、`.AssemblyAttributes.cs`);確切清單由修補者再對 Roslyn 原始碼或官方文件核一次,核不到的照實註明。排除:目錄名 glob(`**/obj/**`、`**/bin/**`)——祖先目錄同名時整條規則靜默失效。
- PRIOR-ART(t1,文件斷言太鬆):同 repo 既有做法是整句比對或用只在那一句出現的字串(Kotlin 技能文件的同類測試);不另查外部。
- 方向:不適用(第一輪,沒有連兩輪同組根因)。

## 處置

根因分組:
- 甲、略過設定用目錄名(c1)。
- 乙、型錄與技能文件的比對另寫一套、比得不夠(a1、a2、c3、c4、c5、t3)。
- 丙、測試斷言太鬆(t1、t2)。
- 丁、規則形狀漏(c6)。
- 戊、自檢強度與規模(c2、c7)。

折:a1、c1、t1、t2(major 四條);a2、c3、c4、c5、c6、t3(minor)。
放行(帶逐條來源):
- c2:樣本命中門檻一處——設計計劃 S1 明寫「至少命中一處」,形狀回歸由各規則的 shape 測試擋(席位實測 `t_csharp_rulepack_empty_catch_shape` 會紅)。
- c7:自檢對規則數平方成長——目前 4 條 0.17 秒、300 條 39 秒,單次掃描有逾時;規則數破百前不處理,計劃加回頭條件。
架構對齊席兩處 ⚠(沒標等級,不算發現):a3 沒裝 ast-grep 離開碼 2,跟 Kotlin 整套一致,照留;a4 型錄節名打錯靜默通過,併 c3 一起修(明給的節不存在改算問題)。
