severity: major

**1. `_t4_section` 自己重寫了一套「取 markdown 一節」,而專案已有 `_cssec_md_section`**
severity: major
blocking: 否
引句:「i = tpl.find("\n## T4 帳本與對帳的性質測試\n")」
對照前例:file: `scripts/test_lumos.py:149443`(`_cssec_md_section`,圍欄裡的行不當標題,效能與資安測試共用 `_csperf_skill_section`,見 `scripts/test_lumos.py:152331`)
`_t4_section` 用 `find("\n## ")` 找下一節的邊界,圍欄裡的 `## ` 行會被當成標題,所以 T4 的 csharp 圍欄若含這種行,節會被切短。這是第二套做同一件事的寫法。建議改成 `_cssec_md_section(tpl, "## T4 帳本與對帳的性質測試")`,找不到時走前例的 `or ""` 或 None 判斷。

**2. `_cs_restore_build` 複製了 `_arch_tpl_cs_dotnet_test` 的 dotnet 環境與子程序組裝**
severity: minor
blocking: 否
引句:「env = dict(os.environ, MSBUILDDISABLENODEREUSE="1", DOTNET_CLI_USE_MSBUILD_SERVER="0", DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1")」
對照前例:file: `scripts/test_lumos.py:121939`(`_arch_tpl_cs_dotnet_test`)
同一份環境變數表與去除 `FORCE_COLOR`/`CLICOLOR_FORCE` 的邏輯寫了兩遍。同一個 diff 已經替 `_arch_tpl_cs_dotnet_test` 加了 `proj`/`env_extra` 參數來重用,另一支卻沒抽共用。建議抽一支 `_cs_dotnet_env(env_extra)` 兩邊共用,以後新增環境變數時才不會漏改其中一支。

**3. T4 夾具以內嵌字串存在測試檔,跟 C# 夾具放 repo 檔案的前例做法不同**
severity: minor
blocking: 否
引句:「_T4_FIX_SAMPLE = """// 受測的正確實作(工具鏈夾具用);環境變數 RECON_BUG 埋錯」
對照前例:file: `scripts/test_lumos.py:122199`(`t_arch_template_csharp_fixture_scenarios` 的夾具由 `_ARCH_TPL_CS_FIXTURE` 指到 repo 內的檔案)
夾具靠實跑才驗得了,而實跑被 `LUMOS_RECON_DOTNET=1` 擋住。環境變數開關和前例 `LUMOS_ARCH_DOTNET` 是同一種做法,可以接受。但把約 100 行 C# 內嵌進測試檔,會讓測試檔繼續變大,也讓夾具不能單獨用 `dotnet` 開來看。這只是放法的偏好,不擋。

沒列為問題的比對項:
- `_CS_LEDGER_WHEN`、`_CS_RECON_WHEN` 的定義位置和 `"when": list(...)` 的用法,跟 `_CS_FLOW_WHEN` 一致。
- `shape_only`、`test_evidence_only` 的欄位,以及 `_CS_LEDGER_RECON_QIDS` 對應 `_CS_FLOW_QIDS` 的命名,都跟流程四題同形。
- 新增的 `t_cs_ledger_recon_triggers`、`t_cs_ledger_recon_test_only_write`、`t_cs_ledger_recon_test_only_check` 對應前例三支 `t_cs_flow_evidence_*` 的拆法。
- `_t4_shape_problems` 的圍欄取用走 `_kt_fence_blocks`,跟 `t_csharp_test_templates_sections` 一帶的前例一致。
- 我沒有逐行審 `test-templates.md` 的 T4 本文和各份說明文件,只比對了程式與測試的結構。

最高等級:major
