severity: minor

整體上這份 diff 沒有引入第二種做法,也沒有跨層直呼。只有一條要交編排者判斷的 ⚠ 項(a1,minor)。我沒有改壞或跑測試重現,結論都來自讀 patch 與對照 repo 現況。

## 三問

**1. 分層與依賴方向:對齊**
- 規則檔放法跟 Kotlin 一樣,第二批照類別接在既有檔尾:
  - API 類進 `configs/ast-grep/csharp-choice/rules-choice/api.yml`,SBR 類進 `configs/ast-grep/csharp-choice/rules-choice/sbr.yml`。
  - Kotlin 對應物是 `configs/ast-grep/kotlin-choice/rules-choice/api.yml`,C-48 到 C-71 都在同一檔。
- 樣本另開 `configs/ast-grep/csharp-choice/samples/choice-batch2.cs`,不插進舊樣本。這跟 Kotlin 的 `choice-batch2.kt`、`choice-batch3.kt`、`choice-batch5.kt` 同做法。
- 型錄 `skills/csharp-idioms/checks-catalog.md` 的節序與 Kotlin 同(情境決策表、選擇點表、乾節點規則)。選擇點表新列沿用既有 10 欄表頭,CS-48 在第 117 行,CS-72 在第 135 行。
- `scripts/lumos` 新增的 `_choice_lang_live` 緊接在 `_choice_lang_since` 後面(約 84465、84478 行)。它只被同一條選擇點鏈的四處呼叫端使用,沒有跨到別條鏈。
- 筆記寫在既有的家:`Systems/csharp規則包.md`、`Systems/guard-kill.md`、`Systems/test-quality-cli.md`、`Systems/規格閘.md`。about_code 新增 `choice-batch2.cs`,位置在 `sgconfig.yml` 之後,不影響家的歸屬。

**2. 命名與錯誤處理:對齊**
- 命名:
  - 規則 id 接 CS-48 起,空號寫進「已撤列號」行,列號不補位、不重用,跟第一批做法一致。
  - 測試名 `t_cs_choice_fix6_*` 接在既有 `fix_`、`fix2_` 到 `fix5_` 之後。
  - `t_cs_choice_biz_*` 對 C# 這邊的 `t_cs_choice_*`;`t_cs_situations_content_only` 對 Kotlin 的 `t_kt_situation_*`,命名模式一致。
- 錯誤處理:
  - `scripts/test_quality.py` 的 `junit()` 把 `LookupError` 轉成 `JUnitRejected('report_unparseable', …)`,跟同檔 `NoDtdTreeBuilder.doctype` 拒 DTD 的寫法一樣(第 166 行)。
  - `JUnitRejected` 繼承 `ValueError`,所以 `scripts/lumos` 的 `_secev_junit_facts`(約 9289 行)原本的 `except` 順序不受影響;`getattr(tq, "JUnitRejected", ())` 那一支會先接到,並正確帶出 `report_unparseable`。
  - 讀 trx 的 `_TrxStream` 路徑(約 29680 行)原本就自己接 `LookupError`,不是第二套做法,是另一個解析器。
- 輸出方式:`_choice_lang_live` 不印任何東西,只回布林,四處呼叫端的輸出文字都沒變。
- `_choice_requirement_langs`(約 88418 行)仍直接寫 `today >= since`。`_choice_lang_live` 的 docstring 已明寫「推送前判定要不要求另看計劃日期,不走這支」,是刻意保留。

**3. 第二種做法:沒有 major**
- `_CHOICE_RUN_ENV_USER_FIRST` 從 frozenset 改成字典。repo 內唯一讀者是 `_ChoiceCsRun.run`(約 29843 行),已同步改成 `.get(k, ())` 加 `any(...)`。`scripts/test_lumos.py` 沒有直接讀它,沒有漏改的讀者。
- 四處「語言已生效」比較收斂到 `_choice_lang_live`(約 88704、88727、89769 行)。這是把原本各寫一份的做法收成一份,不是新增做法。
- `scripts/test_quality.py` 沒有自創新函式,只是在既有 `junit()` 的唯一入口轉換。

## findings

### a1 ⚠ CA-1 的 Serilog 判斷改用語法樹欄位,其餘分支仍是正則
severity: minor
blocking: 否
引句:「# 接收者後面接的 ForContext…(…) 呼叫鏈(含 ?. 寫法):看語法樹的欄位,不看字面,所以巢狀泛型、多層括號、引數字串裡的 ; 或 )、」
file: `configs/ast-grep/csharp-choice/rules-arid/arid.yml:7`(新增的 utils 區塊),對照 `configs/ast-grep/kotlin-choice/rules-arid/arid.yml:8`(Kotlin A-1 全用 regex)
- 差異:同一條 CA-1 現在是混合寫法。`serilog-call` 加 `sl-base`、`sl-fc1` 到 `sl-fc4` 走語法樹結構,`Console`、`Debug|Trace` 與 `LogXxx` 分支仍走 `regex`。其中 `sl-fc1` 到 `sl-fc4` 是展開四份結構相同的複製。
- 為什麼只標 minor:
  - 展開成四份有成文理由:遞迴寫法在 500 段以上讓 ast-grep 堆疊溢位,檔內註解與計劃都寫明。
  - repo 內已有 utils 加結構的先例,例如 `configs/ast-grep/csharp-choice/rules-choice/sbr.yml` 的 `utils: code`,以及 `configs/ast-grep/kotlin-android/rules-unwired/*.yml`。
  - 所以「語法樹結構」本身不是 repo 沒有的做法,維護風險(四份要同步改)也有 `t_cs_choice_fix6_serilog_arid_structure` 與樣本在守。
- 為什麼標 ⚠:Kotlin 沒有可對的同類結構(它只用單行正則),鄰居本身就不一致,不硬判 major,交編排者決定。
- 重現:不適用(minor)。

## 圖譜鏡頭固定席(逐條必答)

- `Systems/csharp規則包.md`:本分支新增的 WHY 與 PITFALL 沒有搶別人的檔,about_code 也有補 `choice-batch2.cs`。檔案分工那段已改成七支樣本。不影響架構對齊。
- `Systems/guard-kill.md` 的 ★INVARIANT★ 兩條(rc 優先序、`--json` 純度):
  - rc 優先序:diff 沒有碰 `_kill_run` 的回傳碼與判定,只改進入前剔除的環境變數集合。不影響。
  - `--json` 純度:新增的 `_choice_lang_live` 沒有 stdout 輸出。不影響。
  - 提醒:`_kill_run` 的 docstring 寫「選擇點的 C# 跑法最多帶六個變數,使用者已設的記憶體上限由呼叫端先剔掉」,與新行為一致,不用改。
- `Systems/test-quality-cli.md`:`junit()` 新增轉換與 `_TEST_QUALITY_BUNDLE_DIGESTS` 的 `test_quality.py` 摘要值更新同步,三個配套模組載入順序沒變。Kotlin 合併快篩讀到未知編碼也一起變成拒收,計劃已寫明。不影響。
- `Systems/lumos-cli-read.md`、`Systems/pitfalls-code-loop.md`、`Systems/bound-tests-gate.md`、`Systems/測試假綠形態.md`、`Systems/lumos-cli-lifecycle.md`:
  - 牽連只因為都掛 `scripts/lumos`。diff 不碰 search 排除邏輯、re-inject、還原翻紅釘,也沒有新增要綁測試的合約行。
  - 唯一接近的是 bound-tests gate 會逐支真跑綁定測試,而 `scripts/test_lumos.py` 新增了 `t_cs_choice_fix6_*` 與 `t_cs_choice_biz_*`。這些是新測試,不是被綁合約的測試。
  - 這些節點都不受影響,也不構成架構不一致。
- 超出上限、只列名的節點:`design-loop`、`arch-alignment-lens`、`測試執行器`、`test-quality-handbook` 與各 Projects 計劃。diff 與這些節點的交集只有計劃本身(`CSharp型錄與業務選擇點_計劃`),沒有發現矛盾。
- 殘留合約那一條(「這次新增的殘留」):鏡頭自己標明「算不出來(派工鏡頭的時間預算用完)」,我沒有去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,這一條我不答,留給別席。這份 diff 在我主審的 pack-C 與 pack-D 裡沒有新增殘留決策的跡象。
- pitfalls manifest:這次沒有展開 `r1-manifest.json`。派工詞提到它只對 `pitfalls-builtin` 逐條判真隱患或誤報,而架構對齊席的三問不依賴它,所以不作答。

LUMOS-ARCH-TARGET: on
