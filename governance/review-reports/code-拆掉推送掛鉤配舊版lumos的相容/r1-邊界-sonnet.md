severity: major

我共提 2 條 finding,另有數項已核對、判不影響。本席沒附到固定席節點(鏡頭計算超時),所以第 3 項圖譜鏡頭沒有逐節點可答,也沒有「新增的殘留」段要答。

**1. 沒有 `docs/*-knowledge` 的獨立 vault 版面,規格閘現在整道被跳過 ⚠**

引句:「沒有知識庫就不叫(跟圖譜健檢同一個判法;叫了它會回 2,被印成工具錯誤),記一筆這次沒檢查。」

- 掛鉤用 `docs/*-knowledge` 與 `docs/knowledge` 判斷 `have_vault`(`scripts/hooks/pre-push` 約 485 行)。
- lumos 自己認的 vault 範圍更寬。`_vault_in`(`scripts/lumos` 約 46193 行)也認「根目錄有 `MOC/` 加 `Verification/` 或 `Systems/`」的獨立 vault。
- 重現:我在臨時 repo 建出 `MOC/` 加 `Systems/` 的版面。
  - `lumos spec-gate --push-check HEAD..HEAD --repo . --push-remote origin --pushed-ref refs/heads/x` 正常跑完,rc=0,印出「選擇點:這次不用處置」。
  - 同一版面下 `lumos doctor --ci` 也認得 vault。
  - 掛鉤在這個版面下會判 `have_vault=0`,依 diff 改成只記一筆 `skipped「沒有知識庫」`。
- 後果:以前叫了就會判,現在這類 repo 的規格閘靜默放行。規格閘是低風險計劃唯一的閘。
- 前提:只有「獨立 vault 版面的 repo 也用這支掛鉤」才會發生。我沒查證有沒有這種 repo,所以標 ⚠。
- 測試:`scripts/test_lumos.py` 沒有「獨立 vault 版面下規格閘要照常叫」的案例。
- 建議的修法:判斷改成問 lumos,或掛鉤也認 `MOC/` 加 `Systems/` 那種版面。
- 依據: repro: 見上,在臨時 repo 跑 `lumos spec-gate --push-check` 得 rc=0
- file: `scripts/hooks/pre-push:477`
- file: `scripts/lumos:46193`

severity: major
blocking: 是

**2. 擋下檔讀不到或是空的時,沒擋下那行寫出「12 道閘沒有擋下(沒擋 0)」**

引句:「return f"全套測試之前 {len(status) or len(_PUSH_GATES)} 道閘沒有擋下({inner})」」

- 觸發條件:`_PP_NREFS>0`、沒有任何擋下,而且擋下檔讀不到或是空的。這正是掛鉤註解寫的「暫存目錄被刪、寫檔失敗照靜默」那種情況。
- 這時 `any4` 為假,`status=[]`,走到上面那行。
- 重現:空檔跑 `lumos push-summary --blocks-file b0 --count 0 --refs 1 --repo <repo>`,輸出如下,rc=0。
  ```
  全套測試之前 12 道閘沒有擋下(沒擋 0)
  ```
- 問題:實際一道閘的結果都沒有,卻寫「12 道閘沒有擋下」,是假的放心。同一個函式在有檔但缺行時,會正確標「沒留下結果 N」。
- 測試:沒有「空檔或讀不到」案例。`t_push_summary_*` 三支都只測有擋下。
- 依據: repro: 見上
- file: `scripts/lumos:968`

severity: minor
blocking: 否

**已核對、判不影響**

- 握手 regex `^LUMOS-HOOK-API:\ ([0-9]{1,9})$`:
  - 前導零用 `10#` 比較,沒問題。
  - 十位數以上、帶 BOM、前面多一行,都走「版本對不上」並擋下,方向保守。
  - 去 `\r` 後只看第一行。
  - rc=2 與 rc=0 分到「版本對不上」,其他非零分到「lumos 跑不起來」,128 以上停下。
  - 測試 ①到⑧涵蓋 rc 分類與 `\r`,沒涵蓋 BOM、前導零、十位數。這只是覆蓋可更完整,不影響行為。
- ref 名含 tab 或換行:`pp_record_block` 與 `pp_record_gate` 都換成空格。U+2028 保留,但 `_push_summary_rows` 只用 `split("\n")`,不會斷成兩筆。
- ref 寫 `-`:空 ref 寫 `-`,讀回時還原成空字串,首尾一致。
- 四欄與三欄的解析:
  - 狀態欄大小寫敏感,`Blocked` 之類的行整行丟掉,靠 `--count` 補成「有 N 筆原因沒寫進暫存檔」。我實測確認這個行為。只有掛鉤會寫這個檔,不會有人寫出這種行,所以不報。
  - 一句欄含 tab 已被掛鉤換成空格。
  - 三欄舊行照 blocked 收,且不產生「其他閘」。
- `--count` 與檔裡行數不一致:N 取兩者較大,差額進 `lost`,正確。
- `_PP_NREFS=0`(只推刪除或沒有標準輸入):
  - `pp_record_ref_gates_skipped "" …` 為九道閘各記一筆 `-` 的 skipped,不動 `_PP_BLOCKED`。
  - 沒擋下時因為 `_PP_NREFS -gt 0` 為假,不叫 push-summary。
  - 有擋下時照叫,「其他閘」顯示九道 skipped。這是設計的行為。
- 閘名對照:掛鉤用到的 12 個閘名與 `_PUSH_GATES` 一致。
- code-loop 擋下種類:翻句只套在四欄的 code-loop blocked 行。空字串、`?` 或表上沒有的種類走 `_CL_KIND_SAY_DEFAULT`。
- `_esc_clean`:未知閘名在 `_push_gate_name` 與其他閘那段各截一次,40 字會多吃一字,只是外觀,不報。
- 其他:
  - `set -u` 下 `pp_record_gate` 的 `$4` 每個呼叫端都有給。
  - 握手用 `head -n 1`,輸出小於 pipe 緩衝時不會因 SIGPIPE 出事。
  - `pf_json` 的 `--pushed-ref` 改成無條件帶,握手已保證新版 lumos,沒問題。

臨時目錄已用字面指令清掉。

總結:整份最高 major
