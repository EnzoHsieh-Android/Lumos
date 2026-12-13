severity: minor

整份 spec 照字面實作,觸發字、寫側與讀側判斷、預期值表都成立。我在複本裡把四題加進 `_STACK_QUESTION_SPECS["cs"]` 並重建 `_STACK_TRIGGERS`,逐列跑了預期值表。

- S1、S2 的 17 列結果全部與表中一致。400 行 `var x = 1;` 時,`cs-extcode` 不亮,其餘五題因行數門檻亮。
- 題號 `cs-dedupe`、`cs-compensate`、`cs-comprerun`、`cs-timeoutdone` 都過 `[a-z]+-[a-z0-9]+`。
- 現行 cs 是 6 題,加四題後是 10。`kt` 現行 11,效能檢核目錄第 216 行寫的是 10,spec 要訂正的方向正確。
- `Orders.Tests/OrderTests.cs` 不被 `_PITFALL_DIFF_TEST_PAT` 排除,spec 的說法成立。
- `test_only` 確實已被 `configs/ast-grep/kotlin-android/check.py` 當規則欄位用,改名理由成立。
- 寫側與讀側的程式位置都對得上:`_dispositions_validate` 迴圈已有 `spec`;`_one` 內 satisfied 與 tension 選 suggested 共用同一個 `_ev`;讀側 tension 形狀函式帶 `check_evidence=False`。
- S3、S4 的判斷點在 `_dispositions_validate` 與 `_one` 的 `_ev` 前,位置可行。

逐節結果:
- 摘要、為什麼、用詞、四題原文、不做、依據來源、驗收條款、預期值表、回退、要人裁、審計修正紀錄:已讀,無 finding。
- 範圍 1:無 finding,但見下方 F4。
- 範圍 2:F1。
- 實務隱患:F2、F3(含 F5)。

**F1 範圍 2「提示文字分題」與同一節「不改簽名」互相矛盾,且點名的改動目標有缺漏**
- spec 段:範圍 2〈寫側〉與〈提示文字分題〉。
- 引句:「**不改** `_disp_satisfied_shape` 與 `_dispositions_tension_shape` 的簽名」
- 引句:「表態樣板(`--dispositions-template`)對這四題的證據提示同樣只寫 `test:<名>`」
- 問題 1:缺 evidence 時的錯誤句在 `_disp_satisfied_shape` 內,該函式只收 `(ent, platforms, default_platform)`,拿不到題號或 spec。型別錯那句由 `_disp_type_err` 到 `_disp_value_type_err`,預設吃全域 `_DISP_EVIDENCE_FMT`,也沒有 fmt 參數可傳。要依題分句就得改簽名或加參數。
- 問題 2:`_dispositions_tension_shape` 有自己的提示句「chosen=suggested 要附 evidence(…path:line,或 test:<名>)」,spec 沒點名。寫表態被擋時印出的通用規則行也含「path:line 或 test:<名>」,spec 同樣沒點名。
- 問題 3:`_dispositions_template` 裡每題的樣板只有 `status`、`question`、`evidence: ""`、`reason`、`issue`,沒有「證據提示」欄位。這句要求沒有可改的對象。四題的 `q` 已寫「附一支測試(test:<名>)」,實質上已滿足。
- 後果:實作者要嘛偷改簽名違反 spec,要嘛漏改提示。判定行為不受影響,只影響錯誤文案。
- 佐證:`scripts/lumos:86081`、`scripts/lumos:86061`、`scripts/lumos:86412`、`scripts/lumos:97212`、`scripts/lumos:96076`。`_disp_satisfied_shape` 只有 `scripts/lumos:86116` 一個呼叫端,加可選參數不會波及別處。
- 建議:改成「可選參數 `test_only` 預設 False,只此兩函式加」,或刪去簽名那句與樣板那句。
severity: minor
blocking: 否,只影響提示文案,判定邏輯不受影響。

**F2 「工具鏈自己的 C# 範例檔」那條隱患的前提不成立**
- spec 段:實務隱患。
- 引句:「本 repo 的 ast-grep C# 範例檔(`configs/ast-grep/csharp-choice/samples/` 底下)含 `Saga`、`Compensat` 這類字樣,改它時本 repo 的推送閘也會出這幾題」
- 佐證 1:`configs/ast-grep/` 下對 `saga|compensat`(不分大小寫)grep 零命中。範例檔只有 `choice-batch2.cs` 含 `MaxRetryAttempts` 等重試字樣。
- 佐證 2:`_stack_changed_ok` 排除 `_RULEPACK_SAMPLE_RE`(`scripts/lumos:75433`、`scripts/lumos:90986`)。實測 `_stack_changed_ok("configs/ast-grep/csharp-choice/samples/choice-batch2.cs")` 回 False,範例檔改動行根本進不了棧別觸發。
- 後果:這條隱患和它預寫的 na 理由都是對不存在的情況說的,日後讀的人會被誤導。
- 建議:刪掉這條,或改寫成「範例檔被規則包樣本排除,不會觸發」。
severity: minor
blocking: 否,是失實的說明文字。

**F3 tension 候選提示會主動把人導向「證據不必是測試」的逃口**
- spec 段:實務隱患〈AI 逃題〉。
- 引句:「已排除:兩條都是所有檢核題共通的自填理由逃口,tension 在 `code-loop check` 印成 ⚠ 讓人裁」
- 問題:spec 只把 tension existing 當被動逃口。`_tension_candidates_into` 對 `_STACK_TRIGGERS` 的每一題都出候選,四題也不例外。新增消費者檔的增行含 `IConsumer<`,而同層對照檔都沒有時,樣板會自動帶 hint「status 填 tension」(`scripts/lumos:96076` 一帶)。這是新增第一支消費者的典型情況,正好在此刻被導向不需測試證據的 existing 路徑。
- 佐證:`scripts/lumos:75393` 起的迴圈只用 `applicable_ids` 篩選,不排除任何題。
- 影響:「證據只收測試」的承重目的在最常見情境被工具自己的提示稀釋。
- 建議:四題帶旗標時不產 tension hint,或把這點補進〈AI 逃題〉的已排除理由。
severity: minor
blocking: 否,spec 已承認 tension existing 是逃口。

**F4 `DisableForUnsafeHttpMethods` 列為觸發字,等於修復行本身就要附測試**
- spec 段:範圍 1 逾時題觸發字。
- 引句:「`AddStandardResilienceHandler`、`AddResilienceHandler`、`\.AddRetry\(`、`WaitAndRetry`、`RetryAsync`、`MaxRetryAttempts`、`DisableForUnsafeHttpMethods`」
- 問題:型錄 D-14 的標準修法就是 `options.Retry.DisableForUnsafeHttpMethods()`(`skills/csharp-idioms/checks-catalog.md:30`)。加上這一行(含 CS-54 規則會建議的修法)也會亮 `cs-timeoutdone`,要求附測試或答 na。這和「寧可多問」一致,但 spec 沒寫這個後果。
- 建議:二選一,把它寫進〈觸發字誤觸發〉,或把該字移出觸發字,改看冪等相關風險字。
severity: minor
blocking: 否,屬已接受的「寧可多問」取捨,只是 spec 沒明說。

**F5 〈實務隱患〉對行尾註解剝除條件描述不精確**
- spec 段:實務隱患〈觸發字誤觸發〉。
- 引句:「但 `//` 前面沒空白的行尾註解、多行區塊註解中間不以 `*` 開頭的行不會被剝」
- 實測:`_stack_norm_line` 的切分正規式要求 `//` 前後都是空白或行界。`var a = 1; //Saga later`(`//` 後沒空白)與 `var a = 1;// Saga later` 都會亮三題,`// Saga later` 不亮。spec 只提「前面沒空白」,漏了「後面沒空白」。
- 佐證:`scripts/lumos:45409`,正規式為 `(?:^|\s)(?://|#|--)(?:\s|$)`。
severity: minor
blocking: 否,只是描述不全,行為與既有比對一致。

**實務隱患鏡頭**
- 資安:無。只改題目表與形狀驗證,不寫檔、不連網;新觸發字都是字面量或單一 `\s*`,實測線性比對。
- 資料遷移與帳相容:無新增風險。新 id 在舊帳上不存在,spec 已涵蓋 `--carry`、舊寫側回「不是題目表裡的 id」、回退時刪旗標後舊 `path:line` 答案的處理。
- 效能:無。regex 皆簡單字面量,沒有巢狀量詞。
- 版本錯開:spec 已用 RULE 處理,我核對過寫側回 `不是題目表裡的 id` 的行為屬實(`scripts/lumos:86105`)。
- 不可逆操作:無。

blocking 共 0 條。
最高等級:minor
