severity: minor

整體照既有做法走:題目沿用 `shape_only` 與 `test_evidence_only` 兩個旗標,測試拆成觸發、寫側、讀側三支,範本放在 T1–T3 後面成為 T4,圍欄抽取用既有的 `_csperf_fences`,實跑用環境變數開關,這些都對齊前例。沒有另寫一套既有輔助已做的事,也沒有跨層直接呼叫。以下是三處偏離既有做法的小問題。

**1. 參數化 dotnet 輔助的說明跟輔助現況對不上,而且「預設值維持現在的行為」自相矛盾**
severity: minor
blocking: 否
引句:「參數化時一併修兩件既有輔助的事:子程序環境加 `DOTNET_CLI_UI_LANGUAGE=en`」
file: `scripts/test_lumos.py:121824`(`_arch_tpl_cs_dotnet_test`)
- 「失敗名取最後一段」這件事輔助已經做了。`red` 那行是 `x.split(".")[-1].split("_", 1)[0]`,取完最後一段再取規則編號前綴。T4 的 `L04_…` 直接就能用,不需要「修」。把它寫成修補,會讓實作者去改一個沒壞的正規式。
- 全域加 `DOTNET_CLI_UI_LANGUAGE=en` 會改變架構範本既有呼叫端的子程序環境。這跟「預設值維持現在的行為,既有呼叫端不改」互相抵觸。
- 另一處:專案檔路徑目前寫死成 `_ARCH_TPL_CS_T + "Shop.Architecture.Tests.csproj"`,docstring 也是架構專用。
- 建議:
  - 刪掉「失敗名取最後一段」的修補說法。
  - 語言環境變數改成只在新參數(額外環境變數)裡由 recon 呼叫端傳入。若要全域加,就明講會影響架構那支,並把它列入回退節。
  - 輔助改成帶專案檔路徑參數後,docstring 要同步改。

**2. 夾具放進 `.py` 字串,另走了一條跟架構範本前例不同的放法,家也沒有獨立節點**
severity: minor
blocking: 否
引句:「夾具留在測試總檔字串裡,沒有另開的檔可以掛,所以家放這裡」
file: `scripts/test_lumos.py:121824`、`scripts/test_lumos.py:121850`(前例的夾具是 repo 內的真檔,由 `_arch_tpl_cs_fixture_repo` 展開)
- 前例把 C# 夾具放成 repo 內的檔案,由獨立節點 `Systems/csharp-arch-template` 管。本計劃把兩個 C# 類別嵌在簽過名的測試總檔字串裡,之後改夾具都要重簽。
- 這是第二種放法。計劃已承認並寫了「之後搬成獨立檔再比照另開一篇」,所以只算 minor。
- 建議:至少把這句寫成帶回頭條件的 `REVISIT:`,或在〈不做〉裡說明為什麼夾具只有兩個類別就不走架構範本那種夾具目錄。

**3. 新測試與常數的命名偏離既有前綴**
severity: minor
blocking: 否
引句:「測試總檔加 `t_cs_recon_template_shape`(不用 dotnet,一般跑都會跑)」
file: `scripts/test_lumos.py:149834`(C# 範本形狀測試前例是 `t_csharp_test_templates_sections`、`t_csharp_idioms_t2_kill_evidence`),`scripts/test_lumos.py:72345`(`_CS_FLOW_QIDS`、`t_cs_flow_evidence_*`)
- 範本類測試的前例前綴是 `t_csharp_…`,新名字是 `t_cs_recon_template_*`。
- 兩題一半是帳本(`cs-ledger`),測試與常數卻只叫 `recon`,`-k recon` 找不到帳本那題的意圖。
- 觸發字清單前例是 `scripts/lumos` 裡共用的具名常數(`_CS_FLOW_WHEN`、`_CS_RETRY_WHEN`)。本計劃的範圍 1 只列字面,沒說要不要寫成 `_CS_LEDGER_WHEN`、`_CS_RECON_WHEN`。
- 建議:
  - 範本類測試改成 `t_csharp_recon_template_*`。
  - 題組測試的前綴加上 ledger,或統一用 `t_cs_ledger_recon_*`。
  - 在範圍 1 明寫觸發字用具名常數,跟流程四題一致。

最高等級:minor
