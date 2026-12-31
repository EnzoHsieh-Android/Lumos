# Lumos 架構圖

> **東西只在一個地方維護,裝到兩種地方生效。**
> 一種是整台機器共用一份的(給 AI 看的操作手冊);另一種是複製進每個專案的(指令與檢查程式)。這份文件講什麼住哪、用哪個指令裝、以及為什麼非得這樣分。

> 想先讀「為什麼這樣設計」而不是「長什麼樣」:[全景圖](docs/methodology/圖譜即合約-全景圖.md)最白話(一張圖看完 22 道檢查);[圖譜即合約](docs/methodology/圖譜即合約.md)是完整主張;[對外論述](docs/methodology/圖譜即合約-對外論述.md)是講給外部讀者的版本。

## 1. 全景:一個來源,兩種安裝位置

```mermaid
flowchart TB
    subgraph SRC["🟢 Lumos repo (唯一源 · 公開 EnzoHsieh-Android/Lumos · ~/harness/lumos-toolchain)"]
        direction TB
        CLI["scripts/lumos<br/>(python3 標準庫單檔 CLI)"]
        TEST["scripts/test_lumos.py"]
        GHOOKS["scripts/hooks/<br/>git: pre-commit / post-commit / pre-push"]
        CHOOKS["scripts/hooks/claude/<br/>四個時點的自動提醒:進場(程式碼為主、圖譜補脈絡,哪層防護掉了、上次 CI 結果) · 改檔時(這個檔會波及哪些節點;AI 改完那一次才看到,Codex 沒驗) · 派審查員前(把相關節點附進派工單) · 收工(改了 code 沒動節點:兩家都擋一次要補)<br/>同一批檔兩家共用;改檔後的腐化偵測 2026-08-21 撤除"]
        INST["安裝器<br/>get.sh · get.ps1 · install.sh<br/>install-hooks.sh · install-graph-toolchain.sh · merge-claude-settings.py"]
        TPL["scripts/templates/graph-discipline.md<br/>(程式碼為主、圖譜補脈絡的紀律範本)"]
        RENAME["scripts/graph-rename.sh · fetch-notesmd.sh<br/>(notesmd move 封印)"]
        SKILLS["skills/(以 ls skills/ 為準)<br/>方法論 5 支:lumos-project-notes · core-knowledge<br/>design-loop · code-loop · pitfalls-gapfill<br/>跨專案技術棧慣例 *-idioms:kotlin · vue · react · csharp · swift · node · python · java · dart"]
        GOV["governance/ + docs/.*-log.jsonl<br/>審查留下的證據:審查員報告、當時審的快照、凍結的判定(每週回放)<br/>驗證器的指紋基線 · 附給審查員的節點有沒被用到的重算<br/>帳本:每輪審查怎麼處置 · 治理事件 · CI 結果 · 被舊決定擋下的次數"]
        PROBE["scripts/scenario_probe.py<br/>(情境探針:給 AI 出題,量它會不會自己去查圖譜補脈絡;Claude / Codex 都能測)"]
    end

    subgraph USER["① 整台機器一份"]
        direction TB
        USKILL["~/.claude/skills/* 與 ~/.agents/skills/*<br/>(symlink → Lumos repo;後者給 Codex 讀)"]
        UCHOOK["~/.claude/hooks/ + settings.json<br/>~/.codex/hooks/ + hooks.json<br/>(同一批 hook 腳本,兩家各一份註冊)"]
        UBIN["~/.local/bin/lumos → ~/.local/share/lumos/entry.py<br/>(全域指令;查詢用編好的主程式,其他跑 Lumos repo 的原檔)"]
        UAGENT["$CODEX_HOME/agents/lumos_reviewer.toml<br/>(給 Codex 用的「審查員」身分設定)"]
    end

    subgraph PROJ["② 每個專案各一份"]
        direction TB
        PCLI["scripts/lumos (vendored copy)"]
        PHOOK["scripts/hooks/ + core.hooksPath"]
        PCLAUDE["CLAUDE.md + AGENTS.md<br/>(同一 sentinel 紀律段,Claude / Codex 各一份)"]
        PCFG[".lumos/config.json · lint.json<br/>(選配:告訴工具去哪看 CI 結果、專案用哪個 linter)"]
        PGRAPH["docs/&lt;slug&gt;-knowledge/<br/>(圖譜資料 · 各專案自己的)"]
    end

    CONSUMER["消費端專案<br/>(你的專案 / MyApp 等)<br/>= vendored consumer"]

    SKILLS -. "install.sh (symlink)" .-> USKILL
    CHOOKS -. "install-hooks.sh --force" .-> UCHOOK
    CLI -. "lumos install" .-> UBIN
    CLI -. "lumos install (Codex 在場才寫)" .-> UAGENT

    CLI ==> |"install-graph-toolchain<br/>/ lumos update (vendor)"| PCLI
    GHOOKS ==> |vendor| PHOOK
    TPL ==> |"sentinel 注入"| PCLAUDE
    INST ==> |"scaffold (skip-if-exists)"| PGRAPH

    PCLI --- CONSUMER
    PHOOK --- CONSUMER
    PCLAUDE --- CONSUMER
    PGRAPH --- CONSUMER
    PCFG --- CONSUMER

    classDef src fill:#1b3a2a,stroke:#3ddc84,color:#e8fff0
    classDef user fill:#2a2440,stroke:#9a7bd6,color:#f0ecff
    classDef proj fill:#3a2a1b,stroke:#dcab3d,color:#fff5e0
    class SRC,CLI,TEST,GHOOKS,CHOOKS,INST,TPL,RENAME,SKILLS,GOV,PROBE src
    class USER,USKILL,UCHOOK,UBIN,UAGENT user
    class PROJ,PCLI,PHOOK,PCLAUDE,PCFG,PGRAPH,CONSUMER proj
```

**為什麼一定要分兩種**:雲端測試只看得到你的專案資料夾,git 的檢查也是一個專案一份——所以**指令和檢查程式非複製進每個專案不可**。

給 AI 看的手冊剛好相反:它是純文字方法論,整台機器用捷徑共用一份就好。**複製反而是壞事**——各專案的副本會各自停在不同的舊版本。

## 2. 安裝 / 生命週期指令做了什麼

```mermaid
flowchart LR
    subgraph BOOT["bootstrap (一鍵上手)"]
        direction TB
        B1["clone Lumos<br/>(--pull: 既有也拉最新)"] --> B2["install.sh<br/>→ skills symlink<br/>(~/.claude/skills + ~/.agents/skills)"]
        B2 --> B3["lumos install<br/>→ 全域 lumos + 兩家 hook 註冊<br/>+ Codex lumos_reviewer 席"]
        B3 --> B4["install-hooks.sh<br/>→ repo git hooks"]
        B4 --> B5["⟳ 重啟 session (hooks 生效)<br/>Codex:開一次互動 codex 按 Trust all"]
    end

    subgraph UPD["lumos update (升級既有專案)"]
        direction TB
        U1["git pull Lumos 來源"] --> U2["re-vendor<br/>CLI/hooks/範本<br/>+ 兩家全域 hook 同步"]
        U2 --> U3["CLAUDE.md / AGENTS.md<br/>紀律區塊同步"]
        U3 --> U4["結尾 diff 自癒<br/>(逐檔比對補漏)"]
        U4 --> U5["⚠ git commit<br/>vendored copy"]
    end

    subgraph NEW["lumos init (導入新專案 · 底層 install-graph-toolchain)"]
        direction TB
        N1["vendor 工具組"] --> N2["scaffold 圖譜<br/>(skip-if-exists)"]
        N2 --> N3["注入 CLAUDE.md / AGENTS.md"]
        N3 --> N4["裝 repo git hooks<br/>(Claude / Codex 全域 hook 由 install 管)"]
    end

    classDef boot fill:#1b3a2a,stroke:#3ddc84,color:#e8fff0
    classDef upd fill:#2a2440,stroke:#9a7bd6,color:#f0ecff
    classDef new fill:#3a2a1b,stroke:#dcab3d,color:#fff5e0
    class BOOT,B1,B2,B3,B4,B5 boot
    class UPD,U1,U2,U3,U4,U5 upd
    class NEW,N1,N2,N3,N4 new
```

## 3. CLI 子命令家族 (122 個頂層命令)

```mermaid
flowchart TB
    ROOT["lumos &lt;cmd&gt;<br/>(python3 標準庫 · 零依賴 · 122 個頂層命令)"]

    ROOT --> READ["讀取 / 導航"]
    ROOT --> HEALTH["巡檢 / 治理"]
    ROOT --> WRITE["寫入"]
    ROOT --> GUARD["合約守衛 (guard*)"]
    ROOT --> LOOP["對抗審計 loop"]
    ROOT --> INTEG["完整性 / 影響"]
    ROOT --> SARIF["社群 linter 橋"]
    ROOT --> CI["CI 回流觀測"]
    ROOT --> LIFE["安裝 / 生命週期"]

    READ --> R["context · show · contracts · search · query · about-code<br/>links · backlinks · map · export<br/>decisions · decision-refs · stale · recent · stats · drift-history · events"]
    HEALTH --> H["doctor · lint · lint-watch · lint-check · prose-lint<br/>self-audit · sync-verified-by · gov · ledger · enforcement<br/>spec-trace · spec-origin · signoff · rel-cascade · test-layers · test-tools · link-candidates"]
    CI --> C["ci-wait · ci-status<br/>(觀測非強制:擋不了 push/merge)"]
    WRITE --> W["set · append · remove · new · archive<br/>decision-add · decision-supersede · decision-reindex<br/>question-add · question-set · arch-template"]
    GUARD --> G["guard {list · scaffold · bind · audit · trace}<br/>(★INVARIANT★→[test:]→[audit:] 綁定鏈)"]
    LOOP --> LP["pitfalls (--diff tier) · code-loop {pass/skip/check} · bound-tests (--advisory)<br/>canary {record · second} · loop {status·next·replay·verify-progress·…}<br/>dispatch-lens {<base>..<head> · --spec <計劃.md 或 提交:計劃> · --arm·--claim·--disarm·--status}(派工鏡頭:diff 與設計審兩模式)· spec-freeze(設計審派工前凍結計劃) · evidence-pack(代碼審凍結材料時產證據包)<br/>交回來的驗收:fold-check · refcheck · quote-check · seat-check · severity-check"]
    INTEG --> I["anchor {verify · approve}<br/>impact (影響半徑 + 事故觸發 + --sync-check)<br/>cochange · delguard · testmap {build · affected}"]
    SARIF --> ST["sqlfluff-sarif · stylelint-sarif · dart-sarif · dotnet-sarif · xcodebuild-sarif · xcodebuild-test<br/>compose-metrics · macrobench · lint-check"]
    LIFE --> L["install · uninstall · update<br/>bootstrap · init · deinit · teardown"]

    classDef root fill:#1b3a2a,stroke:#3ddc84,color:#e8fff0
    classDef cat fill:#2a3142,stroke:#5a9bd6,color:#e0f0ff
    classDef leaf fill:#222,stroke:#666,color:#ddd
    class ROOT root
    class READ,HEALTH,WRITE,GUARD,LOOP,INTEG,SARIF,CI,LIFE cat
    class R,H,W,G,LP,I,ST,C,L leaf
```

> `guard`/`anchor`/`canary`/`loop`/`code-loop` 各帶子命令(如 `anchor verify`);上面共 122 個頂層命令,權威清單以 `lumos --help` 為準(**分類小計刻意不寫**:只有總數有機械守衛,寫了沒守的數字就是新漂移面)。

## 4. 筆記怎麼跟上程式碼:五段接力

**工作進行中,系統在四個時點主動把東西推到你眼前**(前三個只提醒;收工那個會擋一次,同一個會談第二次才放行):

- 一進場:提醒程式碼為主、筆記補脈絡
- 改檔時:「這個檔會波及哪幾篇」——掛鉤在改之前跑,但 AI 要等那一次改完才看得到(Claude Code 實測,Codex 沒驗);用命令列改檔是改完才推
- 派審查員之前:把牽連到的規則和事故自動附上去
- 收工時:改了程式卻沒動筆記,擋一次要你補或說明

**真正硬擋的關卡有兩個**:提交時、推送時。

**推送時的風險分級有四個來源**(下圖第 ④ 道的「高風險改動」怎麼判):新增的程式行命中風險寫法、改到帶殘留決策的合約或它守的檔、專案宣告的 linter 報了推送閘接不住的新告警,以及專案在 `.lumos/risk-paths.json` 人工宣告的敏感路徑——改到清單裡的檔、或改到清單檔本身,都升最高級。清單讀跟主線分岔點那一版(本機找得到的主線頂端、遠端已有的提交與遠端分支頂端一律併進來、推送範圍起點那一版也併,只會多升),合進主線後才生效;寫法與代價見[指令參考](docs/指令參考.md)。

**全套測試怎麼分給各台**:測試執行器的 `--shard i/n` 照 `governance/test-durations.json`(各支實測秒數)把測試分成總耗時接近的幾份,沒有這張表就照名字輪流分;`lumos test-durations refresh` 把本機跑出的秒數合進那張表(詳見 [[Projects/推送與CI提速_計劃]])。

**推上去之後**,`lumos ci-wait` 把雲端測試的結論拉回同一輪工作裡修(要專案在 `.lumos/config.json` 宣告 `ci` 區塊才啟用)。

> ⚠ **最後那段是「看得到」,不是「擋得住」**:`ci-wait` 只把雲端結論拉回來讓你當輪修,**它擋不了推送、也擋不了合併**;查不到結果時一律放行,不誤擋。
> 要做到「紅燈進不了主幹」,得去 GitHub 開分支保護——那是平台設定,這個工具不碰。Lumos 本 repo 已開:只能走 PR、`all-green` 要過。

```mermaid
flowchart TB
    subgraph BEFORE["🟣 回合內 hooks (Claude / Codex 同一批 · 推播為主)"]
        ENTRY["一進場(SessionStart)<br/>提醒「先讀程式碼、圖譜補脈絡」<br/>+ 哪層防護掉了才多一行 + 上次 CI 結果"]
        PRE["改檔時(PreToolUse: impact-hook)<br/>附上「這個檔會波及哪些節點、這裡出過什麼事故」<br/>AI 改完那一次才看到(Claude Code 實測)<br/>(Codex 改檔走 apply_patch,一樣接得到;何時看到沒驗)"]
        LENS["派審查員之前(dispatch-lens)<br/>把相關節點自動附進派工單,連同「規則綁的測試還在不在」<br/>Claude:改派工單 / Codex:審查員開場自己領一份"]
        STOPH["收工時(Stop: check-graph-sync)<br/>改了 code 卻沒動節點 → 兩家都擋一次,要它補或說明<br/>(2026-09-05 起;之前 Claude 的『提醒』只進除錯日誌)<br/>(環境變數 LUMOS_STOP_BLOCK_OFF=1 可關)"]
    end

    EDIT["改 code + 圖譜"] --> PC{"pre-commit (git)"}
    PC -->|"改 code 沒帶圖譜更新"| BLOCK["⛔ 擋下 (可 --no-verify 繞過,但會留下紀錄)"]
    PC -->|通過| COMMIT["commit"]

    COMMIT --> PUSH{"pre-push (git)"}
    PUSH -->|"① anchor verify"| PB2["⛔ 測試程式或把關腳本被改了,沒人簽名"]
    PUSH -->|"② lumos doctor --ci"| PB1["⛔ 圖譜不健康(斷連結、孤兒、規則沒綁測試…)"]
    PUSH -->|"③ 規格閘複驗"| PB4["⛔ 風險低計劃綁的條款測試沒全綠、<br/>風險高計劃的預期值表沒簽或簽完又改過"]
    PUSH -->|"④ code-loop check (留痕/表態/證據)"| PB3["⛔ 高風險改動沒審過、觸發到的效能檢核題沒表態、<br/>碰到的合約測試紅、新增 linter 告警、登記過的資安護欄證據不合格<br/>(審過留憑證 pass / 說明理由跳過 skip / 每題表態 dispositions / 硬繞 --no-verify 不會留下紀錄;<br/>憑證與表態都綁版本,之後再改程式就失效,只改帳本檔不算)"]
    PUSH -->|"⑤ drift check"| PB5["⛔ 筆記還在提已刪改的名稱或路徑、連結斷了、回頭條件已成立"]
    PUSH -->|"⑥ 回頭重讀"| PB6["⛔ 程式和管它的筆記這次都改了,卻沒對照改動重讀整篇筆記<br/>(只有本機擋,CI 只提醒)"]
    PUSH -->|全過| PASS["push"]
    PASS --> CI["CI (GitHub Actions): 全套測試<br/>+ doctor --ci + anchor verify<br/>(推 main 或開了 PR 才跑;Lumos 本 repo 只能走 PR 進 main,全套看 PR 的 CI)"]
    CI --> WAIT{"lumos ci-wait<br/>(push 後同輪等結論)"}
    WAIT -->|綠| DONE["收工"]
    WAIT -->|"紅 rc1 + 失敗步驟/log"| FIX["當輪修 → 再推 → 再等<br/>(上限 2 次,之後寫 Issue 攤人)"]
    FIX --> EDIT

    classDef gate fill:#3a2020,stroke:#dc5b5b,color:#ffe8e8
    classDef ok fill:#1b3a2a,stroke:#3ddc84,color:#e8fff0
    classDef push fill:#2a2440,stroke:#9a7bd6,color:#f0ecff
    class PC,PUSH,BLOCK,PB1,PB2,PB3,PB4,PB5,PB6 gate
    class COMMIT,PASS,CI,EDIT,DONE ok
    class WAIT,FIX gate
    class BEFORE,ENTRY,PRE,LENS,STOPH push
```

> **這是地板,不是裁判**:改檔時的提醒可以被無視,git 那兩道關卡可以用 `--no-verify` 繞過(後果自負;跳過提交多半會留下紀錄,跳過推送不會)。
> 它守得住「忘了」和「隨手漏」,守不住「刻意繞」——那一層永遠留給人。

## 5. 審查為什麼會越審越準

白話:前四節講「怎麼裝、有哪些指令、哪裡會擋」,這一節講**為什麼審查會越審越準**。圖譜裡的每篇節點(不能破壞的規則、出過的事故、做過的決定、驗過的結果)是每一輪審查的籌碼:派審查員的那一刻,機器把跟這次改動有關的節點附進派工單,審查員不用自己翻、也翻不漏;審完採納進設計的東西再寫回節點,變成下一輪的籌碼。**節點是下一輪的輸入,不是最後的產出物**(Enzo 2026-08-25 裁定;單源 `docs/lumos-toolchain-knowledge/Systems/開發工作流總覽.md`)。

2026-08-26 到 09-05 落地的三塊東西,把這句話從口號變成真的有東西在跑:

- **派人審之前,機器先把該讀的塞給他**:跟這次改動有關、而且帶規則或出過事故的節點,連同「這條規則綁的測試現在還在不在」,一起附進交給審查員的那份說明(下面簡稱派工單)。Claude Code 是在派人那一刻改派工單;Codex 讀不到派工單,改成審查員一開場自己去領一份。
- **交回來的意見要先驗,每條都要有下落,結論要凍結**:審查員交回來的每條意見,機器先驗三件事——**引的句子在原文裡找得到嗎、講的行號真的存在嗎、該讀的材料讀了嗎**。對不回原文的一律不採信(通常代表那句是編的)。每條意見要嘛採納、回頭改設計稿,要嘛寫下理由不採納;一輪裡每條都有交代才算過關。過關的判定凍結成標準答案,每週機器回放,規則改了看舊案會不會翻。
- **量得到**:附上去的節點有沒有真的被審查員用到(利用率重算)、迴圈中被舊決定擋下幾次(逃逸帳)、每支迴圈燒多少(skill-doctor 成本基線)、AI 會不會自己去查圖譜補脈絡(情境探針)。

Claude Code 與 Codex CLI 走同一條路(細節與平台限制:`docs/lumos-toolchain-knowledge/Systems/codex-harness.md`)。

```mermaid
flowchart TB
    NODES[("📚 圖譜:一篇篇節點<br/>不能破壞的規則 · 出過的事故 · 做過的決定 · 驗過的結果<br/>審查的籌碼,也是審查的產出")]

    subgraph R1["① 開一輪 → 派人 → 審 → 交回來驗"]
        direction LR
        NEXT["開一輪審查<br/>算風險分級、第幾輪、派幾席<br/>先列出主題已有的節點"] --> LENS["派工時自動附節點<br/>代碼審從 diff 算 · 設計審從計劃筆記算<br/>超時會留一行說明,不再靜默"] --> SEATS["審查席<br/>幾個不同角度的同門 AI<br/>+ 架構一致席(高風險代碼審再加資安席)<br/>要第二種視角才加派另一家的 AI(2026-09-30 起不預設派)"] --> INTAKE["交回來先機器驗<br/>引的句子找得到?行號存在?材料讀了?<br/>對不回原文的不採信"]
    end

    subgraph R2["② 每條意見有交代 → 記帳 → 過不過 → 留憑證"]
        direction LR
        FOLD["回頭改設計稿<br/>採納的改進稿子,不採納的寫理由<br/>拿不準的另派一個沒看過結論的辯方反駁"] --> LEDGER["記帳<br/>每席一筆 + 一筆彙總<br/>發現了什麼、改了哪些、哪些不採納"] --> GATE{"過不過?<br/>每條都有交代 ∧ 紀錄能重算 ∧ 引的句子全找得到<br/>程式碼審:嚴重的一律要改"} -->|過| FREEZE["凍結判定<br/>存成標準答案<br/>每週機器回放"] --> PASS["「審過了」憑證<br/>綁在這個版本上<br/>推送與 CI 都認它"]
    end

    subgraph R3["③ 外圍:量它、跑它"]
        direction LR
        OBS["觀測帳<br/>附的節點有沒被用 · 被舊決定擋幾次<br/>每支迴圈燒多少"] ~~~ AUTO["每日自動輪(2026-09-05 起預設暫停派工)<br/>挑缺口 → 寫設計 → 走同一條路 → 停在等人放行<br/>暫停期間週期觀測照跑"] ~~~ PROBE["情境探針<br/>AI 會不會自己去查圖譜補脈絡<br/>Claude / Codex 同一批題對照"]
    end

    NODES ==>|"籌碼:相關節點進派工單"| R1
    R1 --> R2
    R2 -.->|"帳"| R3
    NODES <==>|"寫回:驗證紀錄 · 決定 · 候選規則"| R2
    R1 <-->|"沒過:再開一輪(最多 3 輪,到頂交給人裁)"| R2
    R1 <-.->|"數字回頭調席位、調要附什麼;自動輪(暫停中)走同一條路"| R3
    NODES <-.->|"驗規矩有沒有真的被吃進去"| R3

    classDef gnode fill:#1b3a2a,stroke:#3ddc84,stroke-width:2px,color:#e8fff0
    classDef step fill:#2a2440,stroke:#9a7bd6,color:#f0ecff
    classDef gate fill:#3a2020,stroke:#dc5b5b,color:#ffe8e8
    classDef obs fill:#3a2a1b,stroke:#dcab3d,color:#fff5e0
    class NODES gnode
    class NEXT,LENS,SEATS,INTAKE,FOLD,LEDGER,FREEZE,PASS step
    class GATE gate
    class OBS,AUTO,PROBE obs
```

> **天花板要講清楚**:這條路證明的是「在審查員眼裡沒有明顯漏洞,而且每條意見都有交代」,不證明設計或程式是對的;對不對要靠測試真的跑綠、真機驗證、最後由人拍板。節點附上去了不等於被讀了(利用率重算就是在量這個)。Codex 的派工單 hook 讀不到、hook 要人按一次信任,是平台的限制不是工具的缺陷。細節單源:設計審 `skills/lumos-design-loop`、程式碼審 `skills/lumos-code-loop`、派工附節點 `docs/lumos-toolchain-knowledge/Projects/派工鏡頭注入_計劃.md`、記帳與過不過 `docs/lumos-toolchain-knowledge/Systems/loop-convergence-recording.md`、`docs/lumos-toolchain-knowledge/Systems/convergence-evidence-gate.md`。

---

> **接手一篇筆記都沒有的舊專案?** 工具組附一套七步的還原流程(從程式碼和 git 歷史撈回來龍去脈,用到哪補到哪、不整個攤平)——白話版見[接手一個沒有筆記的舊專案](docs/接手舊專案.md),操作全文在 `skills/lumos-project-notes` 的 reference。
