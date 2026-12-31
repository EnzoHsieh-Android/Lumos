severity: major

### F1 接上主線後,掛鉤介面版本沒有再加一、指紋沒重釘:守門測試是紅的,配上主線版 lumos 時兩道新閘會靜默放行(be-api-compat)

severity: major
blocking: 是
引句:「_HOOK_API_VERSION = 4」
file: `scripts/lumos:100549`
依據: repro: `python3.14 scripts/test_lumos.py -k t_prepush_hook_api_flags_pinned`(在停在 6be892302 的複本裡跑),以及拿主線版 lumos 跑兩支新子命令

```
✗ ①(介面版本, 指紋)跟釘的一樣…  現在 (4, '1e495ad4e4edd770') 釘的 (4, 'f15c088774bee87b')
6 passed, 1 failed

$ python3.14 lumos-main(= e673aa37d:scripts/lumos) hook-api
LUMOS-HOOK-API: 4
vuln-scan rc=2
dotnet-checks rc=2
```

1. 分支點的介面版本是 3。主線為了 `ef-guard` 加到 4。這條分支加了 `vuln-scan` 與 `dotnet-checks` 兩支掛鉤呼叫,版本仍是 3。
2. 合併時版本與釘值沒有衝突,直接吃了主線的 4 和 `(4, "f15c…")`(`scripts/lumos_tests/test_054_guard_settle.py:1182`)。合併後的掛鉤(`scripts/hooks/pre-push:413`,`_PP_HOOK_API_MIN=4`)比主線多叫兩支子命令。
3. 後果一:`t_prepush_hook_api_flags_pinned` 紅,PR 的全套過不了。
4. 後果二:掛鉤是合併後版本、`scripts/lumos` 是主線版時(多個工作樹共用一份掛鉤,或只更新到其中一支),握手回 4 照樣通過。`vuln-scan` 與 `dotnet-checks` 回 2,掛鉤印「這次沒檢查」後放行。版本握手本來就是為了擋這種情況。
5. 這也違反 `Systems/bound-tests-gate` 的 RULE:掛鉤要求 lumos 多認得新子指令時,同一個提交把兩個版本值一起加一。
6. 修法:
   - `_HOOK_API_VERSION` 與 `_PP_HOOK_API_MIN` 改成 5。
   - `_HOOK_API_PIN` 改成 `(5, "1e495ad4e4edd770")`。這個指紋以目前掛鉤原文計算,掛鉤再改叫用方式就要重算。
   - `t_prepush_hook_api_mismatch_blocks` 的第⑨條寫死 `LUMOS-HOOK-API: 4`,要一起改。

歸因:有證據的原有漏查,接主線後版本撞號把它蓋住了。
- 做法:用測試檔裡的 `_hook_lumos_calls` 與指紋函式,對 `git show <版本>:scripts/hooks/pre-push` 逐版計算。
- 分支點 411a273e1:算出 `770dbf…`,釘 `(3, 770dbf…)`,相符。
- 分支端 ca8dd2a09:算出 `f10959…`,仍釘 `(3, 770dbf…)`,不符。這一版我只算指紋,沒實跑測試。
- 主線 e673aa37d:算出 `f15c08…`,釘 `(4, f15c08…)`,相符。
- 合併後 6be892302:算出 `1e495a…`,釘 `(4, f15c08…)`,不符,已實跑確認紅。

### 證據包逐條

誤報: E77d7b2e4d305, E9ecbb3e60fc9 理由:`_dn_read` 與 `_dc_probe` 的兩處開檔都用 `with`,例外路徑也會關檔。

秘密掃描「一支太大或讀不到的檔沒看到」我沒有另外查。

### 固定席筆記

- **bound-tests-gate**:★INVARIANT★(合約測試真跑的判定)這次沒被動到。同篇的版本 RULE 被違反,見 F1。
- **guard-kill、lumos-cli-read、lumos-cli-lifecycle、測試假綠形態**:合併解法沒碰 guard kill 的回傳碼、search 的濾網、re-inject 或還原翻紅釘,判不影響。
- **pitfalls-code-loop、測試執行器、code-loop守衛main-direct盲區**:分級、切片與主線直推的判定沒改,判不影響。
- **其餘只列名的節點**:沒有逐篇讀。

### 三問

**① 上一輪修的有沒有真的修好**
- 我這一半只看得到 `Where()`。讀碼看邏輯符合說明(從原始檔往上找專案檔,根先認 `.git`)。我沒跑 dotnet。
- `.gitignore`、關掉的閘不點名、舊版提醒三處在另一半,沒驗。

**② 接主線的手動解**
- 除了 F1,我沒找到弄丟或接錯的地方。
- 放行表五類、九份切法的索引、`rewrite` 參數、資料庫升級的理由格式檢查都在。
- 掛鉤的回傳碼方向沒接反(資料庫升級只有 3 放行,另兩道只有 1 擋)。
- 閘的順序與 `_PUSH_GATES` 一致。
- 頂層命令從 `--help` 數出來是 122。
- 下列測試在複本裡單支跑都過:
  - `t_push_gates_table_matches_hook`
  - `t_prepush_next_step_is_the_call_the_gate_ran`
  - `t_prepush_summary_lists_every_gate`
  - `t_prepush_interrupt_stops_every_gate`
  - `t_prepush_hook_api_mismatch_blocks`
  - `t_prepush_each_gate_skipped_line`
  - `t_prepush_collects_all_blocks`
  - `t_prepush_each_gate_blocks_alone`
  - `t_guard_waiver_named`
  - `t_efg_waive_rewrite_and_ack`
  - `t_contract_diff_waiver_bucket`
  - `t_secret_scan_waiver_bucket`
  - `t_vuln_waiver_expires`
  - `t_vuln_waive_needs_until`
- `t_efg_bundle_shipped_and_pinned` 的改法不是放鬆。工具檔清單沒有 `.cs` 的斷言保留,專案裡的 `.cs` 改成精確比對那兩支起始檔,多一支少一支都會紅。實跑 9 條全過。

**③ 夾帶無關改動**
我這一半沒看到。

### 沒驗的
- 沒跑全套,所以不能保證只有 F1 那一支是紅的。
- 沒跑 dotnet。
- 審材後半沒看。第 5 項(新專案開哪幾道閘)在那邊,沒驗。

臨時複本在 `/tmp/lumos-seat-work/code-csharp-starter-guards/r4-正確性/`,留給編排者刪。紅測試另外留下的 `gctl-run-w0u8z17a` 是我跑出來的,已刪。版本庫工作樹沒改。

最高等級:major
