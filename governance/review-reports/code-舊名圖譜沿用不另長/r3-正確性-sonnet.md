severity: clean

正確性鏡頭下沒有 finding。`_slug_of_vault` 改成回傳 `str | None` 之後,我沒找到任何一條路徑會拿到 None。`docs/-knowledge` 在 init、update、doctor 三處都按宣稱擋下或明講推不出。內容與上一版相同,只補了各段的引句。

## 已驗主張與證據

我在臨時目錄 clone 固定版本 26d52814f 實跑,並用修前版本 d9cec43e 的 `scripts/lumos` 對照。每次都帶 `HOME` 與 `LUMOS_HOME`,指令一律加 `--no-pull`。

**① 修復效果(repair 案例)**

引句:「    if name == "-knowledge":」

| 版本 | 輸入 | 結果 |
|---|---|---|
| 修前 d9cec43e | 只有 `docs/-knowledge` 的 repo 跑 `init --force --no-pull` | rc0,`docs/` 底下多建了 `knowledge`,CLAUDE.md 的 `{{KG}}` 指到 `docs/knowledge/` |
| 修後 26d52814 | 同一個 repo 跑 `init --force --no-pull` | rc2,`docs/` 只剩 `-knowledge`,沒有 CLAUDE.md |
| 修後 | 同一個 repo 跑 `update --no-pull`、`update --no-pull --dry-run`、不帶 `--force` 的 `init` | 都是 rc2,沒有寫任何檔 |
| 修後 | 同一個 repo 跑 `doctor` | Check D 印「圖譜資料夾名推不出 slug,紀律區塊沒辦法比對」和建議動作,沒有判一致 |
| 修後 | 在子目錄(`src/`)跑 `update` | 一樣擋下 rc2 |

**② 修補處的各條呼叫路徑**

引句:「            print("擋下:" + _VAULT_SLUG_UNKNOWN.format(vault=existing), file=sys.stderr)」

- **呼叫端覆蓋**:`_slug_of_vault` 只有三個呼叫端,三個都處理了 None。
  - doctor Check D:`_d_slug is None` 走 warn,`_expected_claude_body` 在 None 時不會被呼叫。
  - `cmd_update`:None 檢查在 `--dry-run` 分支和 `_update_preview` 之前,所以預覽路徑拿不到 None。
  - `cmd_init`:None 檢查在 reinject、`_vendor_toolchain`、`_scaffold_project` 之前,而 `cmd_init` 在 slug 決定之前沒寫過任何檔。
- **間接路徑**:其餘 slug 來源(`--name` 經 `_slugify_vault`、獨立圖譜 repo 經 `_slugify_vault`)都不會是 None。`_vendor_toolchain` 和 `_reinject_all` 只有 `cmd_init` 與 `cmd_update` 兩個呼叫端,`_update_rule_plan` 的 slug 來自 `_update_preview`,因此都拿不到 None。
- **改名救得回**:把 `docs/-knowledge` 改成 `docs/foo-knowledge` 後,`init --force` rc0,`docs/` 只有 `foo-knowledge`,doctor Check D 兩份指示檔都判一致。
- **同時有 `docs/-knowledge` 和 `docs/real-knowledge`**:`_vault_in` 排序後先回 `-knowledge`,所以被擋下。這跟其他指令選到的圖譜一致,修前也是指錯地方,不算新問題。
- **帶 `--name zed`**:`--name` 路徑不經 `_slug_of_vault`,仍照舊建出 `docs/zed-knowledge`。

**③ preserve 案例與測試殺傷力**

引句:「        check(f"{argv[0]}:docs/-knowledge 擋下 rc2 並講出推不出", r.returncode == 2 and "推不出" in out, f"rc={r.returncode} {out[-600:]}")」

舊名 `docs/knowledge`、新名 `docs/foo-knowledge`、`docs/knowledge-knowledge` 三種佈局,各跑 `init --force`、`update`、不帶 `--force` 的 `init`,再跑 `doctor`。修前與修後的 rc、`docs/` 目錄清單、CLAUDE.md 的 `{{KG}}` 路徑、Check D 結果都相同。

我在自己的 clone 裡逐一改壞四處,各自重跑 `-k vault_slug_round_trip`,四次都紅:

- 拿掉 `_slug_of_vault` 的 `-knowledge` 分支。
- 拿掉 `cmd_init` 的擋下。
- 拿掉 `cmd_update` 的擋下。
- 讓 doctor 改成 `or ""`。

原版這支測試 11 條斷言全過。

## 圖譜固定席判定

引句:「            warn([_VAULT_SLUG_UNKNOWN.format(vault=env.vault)], "圖譜資料夾名推不出 slug,紀律區塊沒辦法比對:",」

- **`Issues/init-force-slug誤用basename`**:既有圖譜的資料夾名仍是權威 slug,`docs/foo-knowledge` 沒有被 basename 蓋掉,仍成立。
- **`Systems/lumos-cli-lifecycle` 的 ★INVARIANT★**(reinject 只覆蓋 sentinel 之間):這份差異沒動 reinject 的覆寫邏輯。擋下發生在寫入之前,所以不影響 sentinel 之外內容原樣保留。
- **其餘固定席**(`lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`design-loop`):與這份差異無關。

## 未驗範圍

- 獨立圖譜 repo 的 update(`vault.parent.parent` 本來就算錯,修補說明已列為範圍外)。
- 目錄名剛好是 `-knowledge` 的獨立圖譜 repo。
- 大小寫不敏感檔案系統上的 `docs/Knowledge`。
- 全套測試(依規定未跑)。

臨時目錄已在上一版報告前刪除。

最後總結:clean
