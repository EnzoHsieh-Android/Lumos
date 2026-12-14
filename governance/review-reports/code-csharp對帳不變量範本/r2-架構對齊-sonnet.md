severity: minor

只有一條 minor。這次的寫法大致沿用 repo 既有做法,沒有第二種做法,也沒有跨層直呼。

我只讀了 `r2-repair.patch`,並對照了 repo 裡的前例。`r2-snapshot.patch` 沒有逐段看。

新測試 `t_cs_restore_build_hint` 暫改 PATH 的寫法,跟 repo 裡另一個既有輔助不同
severity: minor
blocking: 否
引句:「os.environ["PATH"] = str(b) + os.pathsep + old」
對照前例:file: `scripts/test_lumos.py:113927`(`_with_env`,內部用 `mock.patch.dict(os.environ, ...)`,docstring 自稱是本檔其他測試同一種換環境變數寫法)
- repo 裡手寫 `old = os.environ["PATH"]` 加 `try/finally` 還原的測試很多。例如 `scripts/test_lumos.py:154208`、`:155093`、`:155850`、`:57108`,這些也是在 `helper/bin` 或 tmp `bin` 放假執行檔。新測試是這種多數寫法,所以不算引入第二種做法。
- 但 `_with_env` 是專門做這件事的既有輔助。它離開時會整份還原環境,不怕漏還原。
- 建議:有空時改成 `mock.patch.dict(os.environ, {"PATH": ...})`。不改也不影響合併。

下面這些比對項沒有問題:
- **`_cs_dotnet_env` 抽出共用**:原本 `_arch_tpl_cs_dotnet_test` 和 `_cs_restore_build` 各複製一份環境組裝,這次收成一支,方向正確。它的 `env_extra` 參數和架構那支原有的介面一致。`MSBUILDDISABLENODEREUSE` 這組變數另有 `_CSR_FIXED` 等定義,那是產品端對應表,不是測試輔助,不算重複。
- **`_t4_section` 改用 `_cssec_md_section`**:這就是派工詞點名的前例做法,也修掉了圍欄裡 `##` 行會截斷的問題。`_cssec_md_section` 定義在後面(第 149478 行),但只在執行期呼叫,不影響使用。
- **`_CS_RESTORE_HINT` 模組常數加還原步驟專屬提示**:和 repo 慣用的模組層常數寫法相同,沒有跨層。
- **`t_cs_restore_build_hint` 的假 `dotnet`**:用 `#!/bin/sh` 腳本加 `chmod` 加 PATH 置前,和 repo 其他假執行檔測試的做法一致。
- **改壞案例用 `check(..., s2 != sec, "改壞沒套上")` 確認有套上**:這是 repo 既有的 mutation 驗證習慣。

最高等級:minor
