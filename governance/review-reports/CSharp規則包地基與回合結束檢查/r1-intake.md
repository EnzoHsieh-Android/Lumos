# CSharp規則包地基與回合結束檢查 r1 收貨紀錄

preflight-4: ran

## 前掃(派審前)
- 前掃員照固定四項掃(未定義詞、壞引用、範圍自相矛盾、機械宣稱驗語意),報告原文 r1-preflight.md。
- 最大發現:稿子寫在舊主線 c555d354e,C# 第 2 層(選擇點回指、型錄)合併後,一批前提已不成立:`_RULEPACK_SAMPLE_RE` 與 node_home.ignore 早已認 `.cs`、`Systems/csharp規則包` 與型錄檔已存在、`Projects/CSharp資安靜態檢查_計劃` 還不在圖譜、型錄上限是 CS-75 不是 CS-76。
- 由作者助手照現況改稿,逐處改前→改後與驗證依據見 r1-preflight-fixes.md。
- 動到決策的改動(撤除清單與回退不再還原 `.cs` 樣本排除、S14 改寫成守衛、要人裁第 8、9、10 項改寫)照規則升為交席位審的項目:派工詞明寫請席位看 r1-preflight-fixes.md 第二節。

## 機械收貨
- 六席:正確性、邊界、整合、資源、回滾、架構對齊(都 sonnet)。首次派出時全部撞到每週額度上限,19:00 重置後原席續跑完成。
- report-normalize:六份都已是正規化格式。
- quote-check:正確性、整合、資源三份第一次交回沒有任何引句,照規則退回原席只補引句(內容不改),重交後六份全數錨定。
- refcheck:錨不到的只有席位提到的暫存路徑與計劃標了將新增的檔,其餘對得上。
- reflog:六席都沒動 repo 的 git。

## 重現表
| id | 席 | 編排者重現 | 結果 |
|---|---|---|---|
| a1 | 架構對齊-sonnet | 讀 Systems/csharp規則包 的 WHY:不選「替 C# 另寫一支自檢程式」;計劃範圍 1 寫 C# 包自己的 check.py | HIT,折 |
| c1 | 正確性-sonnet | 用原型補丁的 cs-empty-catch 規則在暫存區跑 ast-grep:`catch (OperationCanceledException) { }` 與 `catch (Exception e) when (...) { }` 都命中、`{ throw; }` 不命中 | HIT,折 |
| s1 | 資源-sonnet | 讀 `_stack_changed_ok` 沒有排除 obj/bin/產生碼;`_CS_GENERATED` 只給選擇點用;席位附 dotnet new 實測 21 支 | 採信,折 |
| r1 | 回滾-sonnet | 讀第 5 層補丁:規則與三個樣本都在 configs/ast-grep/csharp/ 底下 | HIT,折 |
| r2 | 回滾-sonnet | 讀 `_lint_new_norm_snippet` 註解:指紋保留縮排是刻意取捨,整批重新縮排會產生假新增 | HIT,折(寫進代價) |
| 其餘 23 條 minor | 各席 | 讀計劃與程式對照,說法成立 | 採信;a3 放行,其餘折 |

## 先查世界
- PRIOR-ART:c1(空 catch 該不該看型別)——微軟 CA1031 只抓 catch 一般型別(Exception、SystemException),修法是改接窄型別或重拋(https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1031);取消例外的建議寫法是 catch 加 when 篩選(https://docs.particular.net/nservicebus/cancellation-and-catching-exceptions)。採用:只命中沒型別或一般型別、且沒有 when 的空 catch。
- PRIOR-ART:s1(產生碼)——ast-grep 規則層 `ignores` 用 glob 排除檔案(https://ast-grep.github.io/reference/yaml.html);ast-grep 走目錄時認 .gitignore。採用:規則帶 ignores 加技能檔要求 .gitignore;不改共用的 `_stack_changed_ok`(風險分級也用它)。
- PRIOR-ART:a1(自檢程式)——照本 repo 既有決定(Systems/csharp規則包 的 WHY 不選另寫一支自檢),改成共用 kotlin-android/check.py 加參數,不另查外部。
- r1、r2 與 minor 都是計劃寫法問題,不涉新機制,不查。

## 處置
- 折:a1、c1、s1、r1、r2 五條 major,與 minor c2–c4、e1–e5、i1–i5、s2–s4、r3–r6、a2、a4、a5。
- 放行:a3(minor;一條規則一個檔已在計劃披露理由,共用自檢以規則 id 為單位、不依檔案粒度)。
- 重現不到:無。
- 決定清單由編排者依使用者「無人值守,你代簽」授權代裁,待使用者複核。

## 編排者收貨調整(2026-12-07)

- 拿掉編寫員草擬的「跳過訊息改法檢查」參數:最小解「C# 照 Kotlin 一律查分號與改用/改成」就夠,首批四條訊息都符合;少一個新機制。編排者依使用者「無人值守，你代簽」授權代裁,待使用者複核。
- `--fp-must-hit` 保留:最小解(沿用 Kotlin 只豁免)擋不住誤報修好後豁免檔過期;理由已寫進計劃〈新增機制「不加它的最小解為什麼不夠」〉。
- c1 新形狀實跑(ast-grep 0.51.2,臨時目錄,已刪):命中 `catch { }`、`catch (Exception) { }`、`catch (System.Exception e) { /* a **/ }`;不命中 `OperationCanceledException`、帶 `when`、非空區塊、自訂型別;`obj/` 與 `*.g.cs` 被 `ignores` 略過。HIT 與預期一致。
- 編寫員回報 fold-check 新增 17 條 reverse-omission:全是新參數名對 frontmatter `summary:` 比對,本計劃沒有 `summary:` 欄,舊稿已有 64 條同類;不處理。
