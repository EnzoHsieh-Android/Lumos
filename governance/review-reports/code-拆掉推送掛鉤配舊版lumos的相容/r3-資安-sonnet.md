severity: minor

第三輪資安審查（①提示注入、②讀寫與執行越界、③非刻意一步繞過的守衛）。整份 patch 照審，第二輪修補處（獨立知識庫判法的逐格測試、握手印對版本卻回非 0、旗標反方向檢查、知識庫候選說明句、`_push_summary_blocked_lines` 抽出）多看。可利用的洞找不到，只有一條縱深防禦類的 minor。重現只用讀程式與跑 `lumos` 本身的指令，沒有設任何 `LUMOS_SKIP_*`。

**F1**（推論 ⚠，縱深防禦）：重查指令進「下一步:」那行時，ref 名與遠端名沒清控制字元。
- 誰：能影響分支名的人（例如依外部文字自動建分支名的流程），或遠端網址帶憑證的使用者本人。
- 從哪：`pp_record_block spec-gate` 的第四欄重查指令，這次修補新增了 `--push-remote` 與 `--pushed-ref`。它經 `_PP_FIRST_NEXT` 原樣印到終端與 AI 看得到的輸出。
- 送什麼：git 允許 ref 名含 U+0080 到 U+009F 的 C1 控制字元，而 `pp_q` 只加引號、不清。
- 拿到什麼：認 8 位元 CSI 的終端可能被注入序列。遠端若是帶 token 的網址，token 會印進輸出。
- 為何只算 minor：drift、room-guard、secret-scan、contract-diff、reread 這幾道早就用同一個 `_push_args` 做同樣的事，這次只是再多一道。lumos 那一側的彙總已用 `_esc_clean` 清過，只有掛鉤自己印的這行沒清。
- 實際利用要使用者終端會解 C1，我判不準。

引句：「lumos spec-gate --push-check $_brange --push-remote $(pp_q "$_PP_REMOTE") --pushed-ref $(pp_q "$_rref")」
severity: minor
blocking: 否
file: `scripts/hooks/pre-push:685`

**逐類「已看，無」：**

- **①提示注入：已看，無。**
  - 進給 AI 內容的路徑只有 `LUMOS-BLOCKS:` 那一行。掛鉤取最後一行、從輸出濾掉，第四欄只接受 `_CL_KIND_SAY` 的鍵，其他值換成通用句。
  - 外來文字進彙總都經 `_esc_clean`（C0、C1、DEL、雙向字元都清）。
  - 筆記與 skills 的文字改動沒有新指令性內容。

- **②讀寫與執行越界：已看，無。**
  - 握手多叫一次 `"$PY" "$GRAPHCTL" hook-api`，執行的是 repo 內 `scripts/lumos`，信任邊界沒變。
  - 握手只讀標準輸出第一行，用 regex 加 `10#` 十進位比較，`[[:cntrl:]]` 清掉再截 120 字；八進位、前導零、`\r` 都處理了。
  - 擋下檔在 `mktemp -d` 建的私有目錄裡。`push-summary --blocks-file` 只讀不寫該檔，帳本寫入沿用既有路徑。
  - 測試檔沒有 `shell=True`、`os.system`，也沒有真憑證或信箱。`_hook_flags_missing_in_lumos` 只跑 `lumos <子指令> --help`。
  - 沒有下載、沒有環境變數可覆蓋的網址。

- **③非刻意一步繞過的守衛：已看，無。** 逐項核對如下：
  - 握手任何非 0、格式不對、版本小、輸出被污染，一律 `exit 1`；128 以上以該碼停下。
  - 有擋下時一定 `exit 1`。`push-summary` 回什麼都只影響印出來的字，被訊號殺掉也是停下。
  - 擋不擋只看 `_PP_BLOCKED` 與 `_PP_NBLK` 這兩個記憶體純量，擋下檔怎麼寫都不能把擋下算成沒擋。`pp_record_gate` 只收 passed 與 skipped，也不動這兩個純量。
  - `blocked` 與 `passed` 同名時，`_push_summary_gate_status` 取最重，擋下優先。三欄舊行一律當 blocked。
  - 主目錄掛鉤新、工作樹 lumos 舊：握手擋下（失敗方向是擋）。主目錄掛鉤舊、lumos 新：靠 `t_lumos_keeps_old_hook_probe_strings` 守九串探針字樣。
  - 閘改成無條件帶新旗標後，只有「版本夠但旗標被 lumos 改名」這條會讓閘回 2 被記成放行。`t_prepush_hook_api_flags_pinned` 的 ① 指紋與 ⑤ 反方向 `--help` 檢查把這條守住了。
  - 獨立知識庫的 bash 判法與 `_vault_in`、`find_vault` 從 repo 根往上到 `.git` 的行為一致。規格閘在無知識庫時本來就回 2，所以不叫它沒有放寬任何擋下。
  - 抽出的 `_push_summary_blocked_lines` 與舊內聯碼行為一致。唯一差別是 blocked 列表改成表上的閘排前面，只影響顯示順序。
  - 殘留的 `LUMOS_SKIP_*` 與 `PYTHONPATH` 沒有新路徑，掛鉤先前已註明在天花板之外。

- **範圍外順手看到的（minor、否）：**
  - 掛鉤的 `docs/*-knowledge` glob 不含點開頭目錄，Python 的 `iterdir` 含。目錄名要刻意取成 `docs/.x-knowledge` 才會讓圖譜健檢與規格閘被記成「沒有知識庫」。一般操作碰不到，屬刻意多步。
  - `--push-remote` 的值若以 `-` 開頭，argparse 會回 2，那道閘變成這次沒檢查。要把本機目錄取名 `-foo` 再 `git push -- -foo`，不是非刻意情境。

總結:整份最高嚴重度為 minor

臨時目錄 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/資安-sonnet` 已照指令刪除。
