severity: clean

# 第 3 輪 資安席報告(資安-sonnet)

本輪沒有可報的發現。

## 逐類檢查

**①提示注入:已看,無。**
- 計劃、測試、檔名的文字印到終端前都先過 `_so_show`,它轉成 `_scope_show`,再轉成 `_kill_esc(hidden=True, wide=True)`。
- 我建了一個檔名帶 `\x1b[31m` 和空白的 `app/空 白\x1b[31mTest.kt`。輸出裡的檔名是跳脫過的字面文字,沒有控制碼進到終端。
- `--answer` 印出的回答指令把計劃名過了 `_sh_quote`。題號固定是 `v-` 加 8 位十六進位,不是外來文字。
- 題目的值來自 `_so_atoms`,取的是 num、word、cjk、sym 四種片段。它們不含空白,所以值不會把換行帶進寫回計劃的標頭行。

**②讀寫與執行越界:已看,無。**
- **符號連結。** 我在工作目錄放了一個指向 repo 外檔案的符號連結 `app/ATest.kt`,裡面寫了 `assertEquals(4242, f())`。結果 4242 沒有出現在輸出的任何地方,連結沒有被跟過去。`_so_read_worktree` 走 `_retro_read_bytes`,再走 `_regular_own_fd`,最後一層是連結就不讀。
- **進 git 的路徑。** `--base` 先過 `_lens_full_sha`,它用 `rev-parse --verify -q --end-of-options`。實跑 `--base --output=/tmp/x` 時,argparse 先擋下,沒有走到 git。
  - 檔案清單用 `-z` 取得,送給 `cat-file` 的是完整 sha 加路徑,沒有拿檔名當選項。
  - 〈出處舉證〉裡的路徑,在 `_so_old_reader` 先擋了 `/` 開頭、含 `..` 的、`.md` 結尾的,再拿 `<完整sha>:<路徑>` 去讀。
- **寫回計劃。** 走 `_write_refusal_reason`(拒符號連結與多重硬連結),再走 `_write_bytes_atomic` 和讀回比對,最後是 `_vault_write_lock`。
- **密鑰與信箱。** 修補差異裡沒有新寫的密鑰或信箱。

**③非刻意、一步就能繞過的守衛:已看,無。**
- 全部只提示,不改任何一道閘的回傳碼。我沒找到一步意外就走過去的守衛。
- `--as-is` 只跟 `--answer`、`--quote` 一起用,否則擋下。
- 用 `--who` 夾帶假標頭,實跑結果仍是一筆 Q6,最後那個日期當分隔,`答` 欄位解析成真的題號。這需要刻意偽造,屬範圍外。
- 環境變數 `LUMOS_SPEC_ORIGIN_SINCE` 只影響「提醒放原話」的生效日,會往 stderr 講一次,不影響守衛。

## 三問

- ① **原本的問題修好了嗎?** 這一席鏡頭範圍內判不出原本的問題是什麼,未判定。就資安面,修補後沒有新增跳脫、路徑或 git 呼叫的缺口。
- ② **修補處的相鄰路徑還成立嗎?**
  - 讀取:新增的 `_so_attrs`、`_SO_KT_AS_RE`、`_so_decls` 都只處理已讀進記憶體的文字。符號連結與跳脫的實驗都過。
  - 輸出:`_so_print` 與各個 `_so_print_*` 在修補前後的跳脫呼叫沒有被動到。
  - 寫入:`_so_answer` 的先驗後寫、鎖與讀回比對都沒有被動到。
- ③ **新發現的同一案例,修前修後各是什麼結果?** 沒有新發現,不適用。

跑過什麼:
- 用 `git clone --shared` 取出修後版本,用 `python3.14 scripts/lumos spec-origin ... --base HEAD~3` 實跑。
- 放了符號連結、檔名帶 ESC 與空白、`--base` 帶選項字串、`--answer` 加偽造 `--who`,共四種輸入。
- 我沒有取修前版本比對,因為沒有發現要比。
- 實驗留下的計劃變動只在我自己的 clone 裡。
- 實驗目錄已用指定的字面路徑刪除,上層與別席的資料夾沒動。

## 固定席

- `lumos-cli-read.md`、`pitfalls-code-loop.md`、`loop-convergence-recording.md`:這份改動沒有動到它們管的 search 預設排除與 stale、風險分級與收斂記帳,不受影響。
- `guard-kill.md`、`bound-tests-gate.md`、`design-loop.md`、`lumos-cli-lifecycle.md`、`測試假綠形態.md`:這份改動沒有碰 guard kill 的回傳碼、綁定測試真跑、處置閘、re-inject,所以不受影響。規格閘多印一行是只提示、不改回傳碼。新增 `t_spec_origin_` 測試與合約測試無關。

最高等級:clean。
