severity: minor

整體看,14 支測試的主要判斷都守得住。我在複本上改壞 37 處,26 處測試翻紅,11 處照綠(其中 `end_bleed`、`fence_stop`、`hunk_new0`、`diff_unified` 四處等價或到達不了,不列發現)。存活的都是次要分支或預期值表的子情境,沒有關鍵守衛改壞還照綠的。

邊界輸入(空報告、只有 clean、沒有 severity 行、依據行在檔尾沒換行、CRLF、2 MB 超長行)我在 `_review_basis_parse` 和 `_review_basis_judge` 上實跑過,行為都合理,沒有當掉或誤判。證據包 items 為空由 S4、S5 涵蓋。測試只有「檔尾沒換行」的 file 行數(`src/nonl.py`)有顯式案例,其餘沒有案例。資源方面,14 支測試各自清掉臨時目錄,TMPDIR 底下沒殘留,最慢一支是 S6 的 33 秒。環境變數與模組函式的替換都在 finally 還原。

### 誤報去重鍵少了證據編號,S12 照綠
severity: minor
blocking: 否
引句:「check("S12 誤報段只算 1 筆、依 source 分", g.returncode == 0 and "共 1 筆" in ln and "secret-scan 1" in ln, g.stdout[-800:])」
依據: repro: 把 `_render_gov_false_positives` 的 `key = (r.get("auditor"), r.get("report_sha256"), fp.get("id"))` 改成 `key = (r.get("auditor"), r.get("report_sha256"))`,跑 `-k t_gov_stats_false_positive_dedupe`
```
fp_key_id SURVIVED | 8 passed, 0 failed
```
說明:每一列帳的誤報都只有一筆(`E1a2b3c4d5e6f`),同一席同一份報告裡有兩個不同編號的案例根本沒造。去重鍵少了編號,同席同報告的多筆誤報會被併成一筆,統計少算,但測試看不出來。

### S8 的第 230 條不靠 major 優先序也留得住
severity: minor
blocking: 否
引句:「fs.append(("major", "依據: rule:" + "x" * 300 + "\n"))」
依據: repro: 把 `_review_basis_capped` 的 `0 if it["sev"] in ("major", "blocker") else 1` 改成 `0 if it["sev"] == "blocker" else 1`,跑 `-k t_basis_items_cap`
```
cap_major SURVIVED | 9 passed, 0 failed
```
說明:其餘 249 條都是「有」,第 230 條只要不是「有」就留得住,所以測試證明不了 major 比 minor 優先。單元那一小段只有 blocker 對 minor。表裡「major 先留」這個子情境沒被驗到。

### S3 的 rule: 讀 head 樹,沒測成「證據包的 head」與「目前 HEAD」不同
severity: minor
blocking: 否
引句:「ctx = _rbj_repo(head_files={"docs/kg-knowledge/Projects/測試計劃_計劃.md": plan})」
依據: repro: 把 `ids = _review_basis_plan_ids(ctx, doc["head"],` 改成 `ids = _review_basis_plan_ids(ctx, "HEAD",`,跑 `-k t_basis_rule_must_exist`
```
rule_head_tree SURVIVED | 11 passed, 0 failed
```
說明:這支測試沒在 head 之後再提交,所以「讀 HEAD」和「讀證據包的 head」分不開。S4 有做這件事,S3 沒做。「只在工作目錄的計劃不算」那個案例有被守住(改成永遠有就翻紅)。

### S4:blob 的 git 失敗,以及可執行檔模式沒驗
severity: minor
blocking: 否
引句:「check("S4 head 的樹物件不見:要讀 git 的 file 條目判不了 git_failed",」
依據: repro: 把 `_review_basis_file` 裡 `n_lines is None` 那段回傳改成 `return "none", "x"`,跑 `-k t_basis_file_uses_head_tree`
```
blob_none SURVIVED | 26 passed, 0 failed
```
說明:
- 樹物件不見時,`ls-tree` 先失敗,所以 `cat-file` 失敗那條路(`n_lines is None`)從沒被走到。
- 另把 `mode not in ("100644", "100755")` 改成只收 `("100644",)` 也照綠(`exec_mode SURVIVED | 26 passed`),因為測試裡沒有 100755 的檔。

### S6:三個證據包判斷沒有案例
severity: minor
blocking: 否
引句:「cases.append(("sha256 錯一碼", good[:-1] + ("0" if good[-1] != "0" else "1"), "sha_mismatch"))」
依據: repro: 在 `_review_basis_pack` 把 `got[1] != sha.lower()` 改成 `got[1] != sha`,跑 `-k t_basis_no_evidence_not_blocking`
```
sha_upper SURVIVED | 72 passed, 0 failed
```
說明:同一支測試還有兩個存活的改壞。
- 拿掉 `items` 每個元素的型別檢查(`shape_items`),照綠。測試只有 `items` 是字串的案例,元素不是 dict 或缺 id 的案例沒造。
- 拿掉 `base` 必須是 40 碼十六進位的檢查(`base_regex`),照綠。測試裡的「不存在的 base」`"0123456789"*4` 本身就是合法 40 碼十六進位,所以分不出這個檢查。

### S1 的「總結:依據:」案例到不了判斷程式
severity: minor
blocking: 否
引句:「("minor", f"只有描述,沒寫依據。\n總結:依據: {eid}\n```\n依據: {eid}\n```\n"),」
依據: repro: 拿掉 `_review_basis_parse` 裡 `if _SEV_SUMMARY_LINE_RE.search(ln): continue` 這兩行,跑 `-k t_basis_item_block_bounds`
```
summary_skip SURVIVED | 15 passed, 0 failed
```
說明:`總結:依據: …` 這行行首是「總結」,過不了 `_REVIEW_BASIS_LINE_RE` 的 fullmatch,根本到不了總結句判斷。所以測試名宣稱「總結句行不算」,實際驗的是行首比對,不是總結句判斷。

### S10 只測半形的引句前綴
severity: minor
blocking: 否
引句:「"引句:誤報: E333333333333 理由:引句不算\n"」
依據: repro: 把 `startswith(("引句:", "引句："))` 改成 `startswith(("引句:",))`,跑 `-k t_false_positive_logged`
```
quote_full SURVIVED | 10 passed, 0 failed
```

### S11:沒核完時的 canary 事件、S9:最高等級席沒依據的提示
severity: minor
blocking: 否
引句:「check("S11 secret-scan 狀態 not_checked:印「密鑰去向沒核完」、不印都有去向", r.returncode == 0 and _rbj_lines(r.stderr, "密鑰去向沒核完")」
依據: repro: 把 `_review_basis_after` 裡 `if lst or why:` 改成 `if lst:`,跑 `-k t_secret_hits_without_disposition_listed`
```
sec_event_why SURVIVED | 14 passed, 0 failed
```
說明:not_checked、omitted、沒有 secret-scan 那列這三個「沒核完」的案例都只驗印出的字,沒驗有留 canary warned 事件。S9 另有一處存活:把沒依據提示的 `x["sev"] in ("major", "blocker")` 改成 `== "major"`,`-k t_basis_hints_printed` 仍是 10 passed(`hint_ma_blocker`),因為 blocker 席的案例報告都有依據。

### 改壞結果表

| 改壞點 | 測試 | 結果 |
|---|---|---|
| 區塊結尾改成檔尾 | S5 | 存活(等價,到達不了) |
| 圍欄 stop 不夾區塊結尾 | S5 | 存活(等價,到達不了) |
| 空圍欄也算有 | S5 | 殺掉 |
| 不跳空白行 | S5 | 殺掉 |
| 拿掉 `..` 檢查 | S4 | 殺掉(靠 git_failed) |
| 拿掉絕對路徑檢查 | S4 | 殺掉(靠 git_failed) |
| 可執行檔模式 | S4 | 存活 |
| blob git 失敗記成沒依據 | S4 | 存活 |
| cap 的 major 優先序 | S8 | 存活 |
| gov 去重鍵拿掉編號 | S12 | 存活 |
| 引句前綴拿掉全形 | S10 | 存活 |
| sha 大寫 | S6 | 存活 |
| items 元素型別檢查 | S6 | 存活 |
| base 十六進位檢查 | S6 | 存活 |
| rank 的有、判不了、沒依據互換 | S1 | 殺掉 |
| 同輪席位改成全部輪 | S9 | 殺掉 |
| rule 改讀 HEAD | S3 | 存活 |
| 提示 blocker 降級 | S9 | 殺掉 |
| 圍欄未收尾退回規則 | S5 | 存活 |
| basis_total 改成記下的筆數 | S8 | 殺掉 |
| 誤報總數改成記下的筆數 | S10 | 殺掉 |
| ls-tree、差異不快取 | S14 | 殺掉 |
| 預算不到期 | S14 | 殺掉 |
| off 不留事件 | S13 | 殺掉 |
| 密鑰:不讀前幾輪、不讀本筆、不驗 sha、omitted、waived | S11 | 殺掉 |
| 密鑰:沒核完不留事件 | S11 | 存活 |
| 提示 major 只算 major | S9 | 存活 |
| 誤報去重、why 截斷、gov 90 天下限 | S10、S12 | 殺掉 |
| 生效日取首筆 min 或 max、`>=` 改 `>` | S13 | 殺掉 |
| 證據包開關 off 仍印 | S13 | 殺掉 |
| rule 條款讀 head 樹、題庫 | S3 | 殺掉 |
| 檔尾沒換行行數、5 MB 上限、clean 佔序號 | S4、S1 | 殺掉 |
| 總結句判斷拿掉 | S1 | 存活 |

總結:最高嚴重度是 minor
