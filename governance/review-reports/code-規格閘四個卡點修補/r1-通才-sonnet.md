severity: minor

## G1 重下指令丟掉 --plan 與 --systems
severity: minor
blocking: 否
file: `scripts/lumos:36400`(`cmd_new` 的 `redo` 組裝處,位置在 diff 的 `redo = ["lumos", "new", ntype, name] + ...`)
1. 輸入是 `lumos new system X --code app/src/Fee.kt --plan Projects/甲_計劃 --systems Systems/乙`。
2. `cmd_new` 簽名有 `plan`、`systems`,擋下後印出的重下指令是 `lumos new system X`。指令只重建 `--code` 和 `--responsibility`,沒有帶 `--plan`、`--systems`。
3. 使用者照貼這行,節點建成了,但原本要連到計劃和系統的連結沒了。後面的 `for rel in plan_rels:` 與 `for rel in sys_rels:` 兩段連結邏輯都不會跑。這條指令是印給人原樣貼上的,貼了會悄悄少掉連結。
4. 測試 ③、⑤ 只檢查 `--code` 與 `--responsibility`,沒帶 `--plan`、`--systems` 的案例,所以測試照綠。我跑了 `-k sgfix`,34 項全過。
引句:「redo = ["lumos", "new", ntype, name] + [x for c in code if c not in gone for x in ("--code", c)]」

## G2 重下指令自己再寫一次引號處理
severity: minor
blocking: 否
file: `scripts/lumos:36400`(同一段 `cmd_new`)
1. 新碼用 `import shlex as _shlex` 加上 `" ".join(_shlex.quote(...))`。專案已有 `_sh_quote`(`scripts/lumos:468`),同一個 hunk 的上方 `_spec_gate_low_not_red` 也用它。
2. 失敗代價不是錯誤結果,是維護成本:引號規則以後改了,這一處不會跟著改。同一個函式裡的 `_shlex` 匯入已經有一處前例。
引句:「print("    " + " ".join(_shlex.quote(str(x)) for x in redo), file=sys.stderr)」

## 固定席筆記
本次沒附固定席節點(鏡頭計算超時),不必逐條答。

## manifest 判定
- claim:`lint:ruff`,`scripts/test_lumos.py` 新增的註解含 EN DASH(「S1–S3」)。
- 判定:誤報。
- 依據:`test_lumos.py` 裡已有 94 行含 `–`,不是這次新引入的模式。我在 repo 根目錄的 `pyproject.toml` 與 `ruff.toml` 都沒找到 ruff 設定。註解內的標點也不影響執行。

## 其他檢查
- 「找不到」之外的理由代碼(目錄、abs、outside、vault、case)都照舊走即時 `return 2`,沒被改壞。
- `_about_code_path` 的 lint 呼叫端(`scripts/lumos:13069`)沒帶 `with_kind`,回傳形狀不變。
- `_append_about_code_value` 只對 `type == "system"` 節點接說明,事故節點不接,跟計劃一致。
- `low-after-impl` 事件只記在 `if greens:` 分支的擋下路徑,提早回 0 的路徑不記,符合計劃。
- 這次變更跟計劃裡範圍 2、3 的未來形狀沒看到衝突。

最嚴重 severity:minor;blocking 共 0 條
