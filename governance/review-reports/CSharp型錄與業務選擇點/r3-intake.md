# r3 收貨紀錄(CSharp型錄與業務選擇點)

## 席位收貨(六席全部交回後一次寫入)

審材:`r3-snapshot.md`(sha256 6ecf57a74e20f96109e57a29b6aafb35ad9411f32f9d8488c57b53350fd8257b,747 行)加 `r3-delta.patch`(第一輪折入之後到本輪的計劃差異)。席位沒有讀 r1、r2 卷證。

席位與報告(sonnet;外家未派,結論是「只有同一家模型審過」):正確性 3 條(全 minor)、邊界 4 條(全 minor)、整合 7 條(major 2)、資源併發 5 條(major 2)、回滾 8 條(major 2)、架構對齊 7 條(全 minor)。共 34 條,major 6。

收貨三道:六份 quote-check 全數錨定;report-normalize 六份不需搬移;refcheck 六份 missing 0;seat-check 只觀測,不影響採信。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊;數字是該席報告裡的序號。席位標 ⚠ 交編排者的(正確性 2 的 lambda 本體、回滾 1 的第二點、架構對齊的 `CS-57` 空號與 3 的前綴)在處置裡逐條裁。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現命令 | 結果 |
|---|---|---|---|
| I1 | 探針 bundle 自帶治理帳,`--only` 重跑會空跑 | 還原 biz bundle 到臨時 clone,數頂端提交的 `docs/.governance-log.jsonl` 裡 choice-kill 事件 | HIT:35 筆 killed、4 筆 survived;臨時 clone 已刪 |
| I2 | 換 `nuget.config` 不提交,choice-kill 拒跑 | 讀 `_choice_kill_base` 擋下訊息 | HIT:「工作目錄有未提交改動(簿記檔以外)…先提交再跑」,且範圍右端要等於 HEAD |
| RB2 | 放行以(檔, 行指紋)沿用、不看列號與壞法 | 讀 `_choice_disposition` | HIT:`if waived:` 直接回 waived |
| R2 | EF Core 9 模型有未決變更時 `Migrate` 丟例外 | 讀微軟 EF Core 9 破壞性變更頁 | HIT:https://learn.microsoft.com/en-us/ef/core/what-is-new/ef-core-9.0/breaking-changes(PendingModelChangesWarning);探針只用 `EnsureCreated`,沒涵蓋這條路 |
| R1 | 一趟推送成本只在玩具探針量,撤除條件沒有耗時或趟數 | 讀 `evidence/w44-out/c-biz-b.stdout.txt`、計劃 RETIRE-IF | HIT:79 行有壞法、上限 30 個一趟,至少 3 趟;RETIRE-IF 三條都只數個數 |
| RB1 | 上線日 REVISIT 綁前半合併 | 讀計劃〈用詞〉上線日與那行 REVISIT | HIT(文件內部矛盾,讀文即可確認) |
| B3、C1 | `CS-53` 收窄後唯一一句的 `(await …).EnsureSuccessStatusCode();` 沒有列挑;`(await t).Resp.` 照樣命中 | ast-grep 0.51.2 對自造樣本跑收窄前後兩版規則(另加一版同時排除 `await_expression`) | HIT:現行收窄命中 `(await t).Resp.`、`r.`、`x.Resp.`、`this.r.`;再排除 `await_expression` 後只剩後三種;唯一一句的 `(await t).` 兩版都不中 |
| C3、B2、I3、R5 | 放行事件與 choice-kill 事件欄位寫混 | 讀 `cmd_lint_waive` 寫事件與 `_gov` 投影 | HIT:放行是 `gate=lint-new`、`kind=waived`、`scope=choice-kill`,`label/row/file/fp/decl` 寫在事件頂層、統計時投影成 `ck_waive`,理由在 `note` 前 120 字;壞法事件 `gate=choice-kill`,`row`、`reason` 在頂層,`file`、`fp` 在 `ck` |
| A1 | 互指方向跟 Kotlin 相反 | grep `check.py` 讀「對應決策表」欄的地方 | HIT:Kotlin 是選擇點列指 `D-`;`check.py` 只把該欄讀進 `dt`,沒有核對,所以照 Kotlin 方向填不會被自檢擋 |

其餘條目(C2、B1、B4、I4–I7、R3、R4、RB3–RB8、A2–A7)都是讀計劃本文、或讀席位附的 file:line 就能確認的文件問題,編排者逐條讀過,全部成立,不另列命令。

### 判讀

- 觀察與判準分開:RB5 的觀察(新列殺掉的測試不一定守舊列的題)成立;判準「殺掉也要複核」超出這份範圍——殺掉以(檔, 行指紋)沿用是 `Projects/改動選擇點都要有需求守住_計劃` 的 S24 既定行為,改它要動引擎。折法:照實寫成既有限制與它的代價,不再用「有測試守過」當理由。
- RB2 的判準成立:放行帳上 `row` 等於撤掉列號的,回答的都是撤掉那一列的題,全部刪掉才一致。
- RB1 第二點(`when-status` 會在前半合併那一推擋下)⚠:改綁本計劃自己的樣本檔出現(`when-file`),兩點一起解。
- C2(lambda 本體)⚠:成立,併進已知限制清單,跟 B4 同一組。
- 架構對齊的 `CS-57` 空號 ⚠:沿用前半計劃與第二批計劃範圍 4 的撤號守衛,不改;判不出偏離。
- 重複報的同一件:C3=B2=I3=R5;C1=B3 一半;I1 與 R1 的「量不到成本」同根。照各席各記一條,折法相同。

### 先查世界

同類在上一輪也出現過、而且這一輪那組有 major 的有三組:回退(上輪組四)、成本量測(上輪組五)、證據與可重現(上輪組三)。這三組寫方向行。

- 組一(回退;RB1–RB8、I5):PRIOR-ART: Martin Fowler 談功能開關退場——拿掉開關要連設定與用到它的程式一起刪(https://martinfowler.com/bliki/FeatureFlag.html);Thoughtworks 補充拿掉時連帶清掉只為舊行為寫的測試(https://www.thoughtworks.com/insights/blog/managing-feature-toggles-teams)→ 採用:撤列時連同 `row` 等於那一列的全部放行一起清、改表要重簽。殺掉沿用屬前一份計劃 S24 的既有行為,照實寫成限制。
  方向:對 — 逐條列回退步驟的形狀沒錯(上面兩個來源都是「連帶物一起清」),這輪補的是清的範圍與重簽、上線日改綁本計劃自己的落地事件。
- 組二(成本量測;R1、R4、I1 的成本部分):PRIOR-ART: Google 差異式變異論文(https://arxiv.org/pdf/2102.11378)每檔限量挑變異、以控制每次審查的成本;Stryker.NET 的 baseline 與 since 只重跑改到的變異、其餘沿用(https://www.github.com/stryker-mutator/stryker-net/discussions/2860、https://stryker-mutator.io/blog/announcing-incremental-mode/)→ 採用:不改上限與挑法(引擎既有),補一條以真實消費專案耗時與趟數為門檻的 REVISIT,並寫明範圍 5 量測前先清帳。
  方向:對 — 限量挑、只跑改到的是世界的做法;缺的是用真實專案的數字回頭看,不是換形狀。
- 組三(證據與可重現;I1、I2):PRIOR-ART: git bundle 帶整份歷史(https://git-scm.com/docs/git-bundle);Stryker.NET 的 baseline 遇到結果檔已存在就沿用舊結果(同上 discussions/2860),要重量就得先清掉 → 採用:還原探針後在 clone 裡一次提交「換 `nuget.config` + 清空 `docs/.governance-log.jsonl`」,choice-kill 改帶 `A..<新 HEAD>`。
  方向:對 — 存 bundle 是對的;探針自帶的帳等於別人的 baseline,重量前要清,這是補步驟不是換方向。
- 組四(資料遷移;R2):PRIOR-ART: 微軟 EF Core 9 破壞性變更(https://learn.microsoft.com/en-us/ef/core/what-is-new/ef-core-9.0/breaking-changes)寫明 `Migrate` 遇到未決模型變更丟例外 → 採用:寫成已知限制與 PITFALL,範圍 5 補一支用 `Migrate` 建庫的探針實測;這批模型列在用 `Migrate` 建庫的專案上「殺掉」不代表業務測試守住。第一次出現,不寫方向行。
- 組五(讀帳寫法;C3、B2、I3、I4、R5、RB7):本 repo 程式碼就是依據(`cmd_lint_waive` 與 `_gov` 投影),沒有外部做法可比;上一輪同組全 minor,這輪也全 minor,不寫方向行。
- 組六(規則形狀與已知限制;C1、C2、B1、B3、B4、R3、R4):PRIOR-ART: ast-grep `constraints` 可用 `has` 加 `any` 限後設變數(https://ast-grep.github.io/reference/yaml.html);編排者實測再排除 `await_expression` 生效。其餘是已知限制清單的完整度,沒有外部做法可比。
- 組七(架構對齊;A1–A7):對照組是 Kotlin 型錄與 `kotlin-idioms`,沒有外部做法可比。
- 組八(其他文件精確度;I6、I7):純文件對位。

### 處置

- 折入(34 條):C1–C3、B1–B4、I1–I7、R1–R5、RB1–RB8、A1–A7。折入規格:`r3-fold-spec.md`(同目錄)。
- 放行:無。
- 重現不到而沒折沒放行:無(refuted-set none)。
- finding-kind:全部 spec(被審文件缺陷)。

### 列給對方會談(不代裁的業務層與代決的工具內部取捨)

1. 上線日改綁本計劃樣本檔出現(代決):`REVISIT:[when-file:configs/ast-grep/csharp-choice/samples/choice-batch2.cs]`,落地步驟寫明那次推送改日期。
2. 撤列時刪掉 `row` 等於撤掉列號的全部放行(代決);殺掉照沿用、寫成既有限制(要改得動引擎,另案)。
3. `CS-53` 接收者再排除 `await`(代決);唯一一句的 `(await …).EnsureSuccessStatusCode();` 照實寫成沒有列挑的洞。
4. EF Core `Migrate` 建庫的專案:模型列的「殺掉」不可信(業務層要不要因此先不收這五列,列給你裁;計劃先寫成已知限制、範圍 5 實測)。
5. 成本回頭條件門檻(代決):真實消費專案一次推送超過 3 趟或 1 小時就開計劃評估。
6. 情境決策表互指改照 Kotlin 方向(代決):選擇點列的「對應決策表」欄填 `D-`,`D-` 的「對應檢查」寫 —。
7. 消費專案名冊沒有(事實):讀帳與放行複核時由人列出、寫進驗證筆記;要不要建名冊另案,列給你裁。
