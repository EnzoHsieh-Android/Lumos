severity: clean

沒有可利用的洞。審查範圍是 `r2-snapshot.patch` 整份。我只讀了 patch 和 `_sh_quote`、`_gate_event_or_warn` 兩個既有函式,沒有跑實驗,所以沒有要清的臨時目錄。派工詞要求檢查的鎖檔 `.warming` 不存在,沒有東西要刪。

## 已看

**①提示注入:已看,無。**
- 新增的輸出只有兩種。一種是固定文字,例如 `_ABOUT_CODE_SPEC_FIRST_HINT` 和空殼提示。另一種是重下指令,內含使用者自己給的 `name`、`--code`、`--responsibility`。
- 這些值只會出現在使用者自己下指令時的 stderr。它們不是來自筆記內容、帳本或席報告這類外部可控的文字。
- 重下指令每個參數都過 `shlex.quote`,值又寫成 `--旗標=值`。開頭是 `-` 的值不會被當成另一個旗標。
- 帶換行或控制字元的 name 理論上能讓 stderr 多出一行偽指令。但輸入者就是下指令的人本人,沒有攻擊者。這是推論,不報。
- 治理事件的 detail 是 `實作後才跑、沒有相符留痕:{'、'.join(greens)[:300]} 已綠`。`greens` 是條款 id,長度截在 300 字。它只寫進治理帳,不進派工詞。

**②讀寫與執行越界:已看,無。**
- `_about_code_path` 的檢查順序沒變:絕對路徑、`resolve()` 後必須落在 repo 根內、筆記資料夾排除、大小寫一致。新增的第三個回傳值 kind 只是把原本的理由分類,沒有放寬任何一道檢查。
- `cmd_new` 改成先收齊所有 `--code` 的理由再一起擋。擋下時不建檔,路徑不會寫到 repo 外。
- 治理事件走既有的 `_gate_event_or_warn`。寫入失敗只印警告,不改判定,也沒有新的 shell 插值。
- 程式沒有新增下載來源,也沒有新增環境變數覆蓋點。新增的程式碼、範本和說明裡沒有密鑰或信箱。

**③非刻意、一步就能繞過的守衛:已看,無。**
- 「找不到」之外的理由(目錄、大小寫、筆記路徑、跑出 repo)仍然一律擋下。重下指令裡也保留了這些沒修好的 `--code`。使用者照貼重下時,同一道守衛會再擋一次,不會因此放行。
- `append` 的路徑檢查原本就在寫入前做。換成 `_append_about_code_value` 後,擋下時仍回 rc2、檔案不動。
- 規格閘補法多兩行說明,擋下時只多寫一筆治理事件,判定沒變。

引句:「relp, err, kind = _about_code_path(env, c, with_kind=True)」
引句:「print("    " + " ".join(_sh_quote(str(x)) for x in redo), file=sys.stderr)」
引句:「redo.append(f"--responsibility={responsibility}")」

## 這份 patch 改到的檔

- `docs/lumos-toolchain-knowledge/Issues/先寫規格時建不了管將新增檔的系統節點.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Issues/規格閘先紅證據的補跑說明太繞.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Issues/規格閘判不到演算法密集的計劃.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Issues/風險低的計劃不收預期值表簽核.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Systems/design-loop.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Systems/lumos-cli-write.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md`:筆記,無程式。
- `docs/lumos-toolchain-knowledge/Systems/規格閘.md`:筆記,無程式。
- `scripts/lumos`:已逐段讀完,包含 `_STUB_VALUE_HINT`、`_spec_gate_low_not_red`、`_spec_gate_push_one`、`_about_code_path` 一族、`_append_about_code_value`、`_cmd_new_code_blocked` 和 `cmd_new`。
- `scripts/test_lumos.py`:新增測試。我沒有逐行審,只確認測試走的是隔離的臨時 vault,看不到真能用的憑證,也看不到會碰 repo 外的命令拼接。
- `skills/lumos-design-loop/SKILL.md`:說明文字,無程式。
- `skills/lumos-design-loop/templates.md`:說明文字,無程式。

最嚴重 severity:clean;blocking 共 0 條
