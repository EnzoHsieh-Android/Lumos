severity: minor

只有 1 條 finding,是 minor。其餘修補處我讀完沒找到會做出錯行為的地方。

1. `_json_at_ref` 在 deadline 為 None 時,單次 git 上限從 20 秒變成 10 秒
severity: minor
blocking: 否
引句:「r = _lens_git(repo_root, "show", f"{ref}:{rel_path}", binary=strict, timeout=timeout)」
佐證 file: `scripts/lumos:74021`,`scripts/lumos:74096`(讀 .lumos/config.json 的呼叫端),`scripts/lumos:74097`(讀 .lumos/cochange.json 的呼叫端)。
- 失敗場景:修前 `timeout=10` 這個參數宣告了卻沒用到,`_lens_git` 一律吃預設 20 秒。修後無條件把 `timeout` 傳進去,沒給 deadline 的呼叫端也被縮成 10 秒。派工詞與函式說明都寫「None 時行為不變」,這裡不成立。
- 後果:大 repo 或慢磁碟上,讀 base 版設定、`dispatch-lens` 和角色鏡頭的呼叫會在 10 到 20 秒之間改判成讀不到。
  - 該版沒有設定檔 → 設定回 None → 整條鏈當成沒設定。
  - 用 `_lumos_config_at_ref` 讀時 → 改判成 `git-failed`。
  - 方向是多唸、不擋,但跟「不變」的宣稱不符,也沒有測試釘它。
- 查證(把 `_lens_git` 換成記錄 timeout 的替身,呼叫 `_json_at_ref("/x","HEAD",".lumos/config.json")`):
  - 修前 `40a011ec5515c87ea256583d0712340c29859938` 版,記到 `['default20']`。
  - 修後 `e75cfe31b5021306bb3af22fae90444cb3c5b551` 版,記到 `[10]`。
- 修法:`deadline is None` 時不傳 `timeout`(或沿用 20)。
- 歸因:有證據的修復回歸。

三問的回答:

**① 原問題的修復效果有何行為證據**
- 新測試 `t_honest_unseen_prep_deadline_and_trusted_skip` 實跑 10 支全過(`-k t_honest_unseen_prep_deadline`)。
- `-k honest` 101 支全過,`-k vendored` 141 支全過。
- 工具副本鏈:慢 git 替身下,每支 git 的單次上限不超過預算,預算用完整段回「逾時」。
- skip_dirs 鏈:找主線、分叉點、讀設定每一層的單次上限都不超過 5 秒;只在分支自己加 skip_dirs 時,底下的 .cs 仍算進選擇點那格。
- 路徑錯誤訊息:跟 `_TG_SRC_EXTS` 走(測試 `x/Foo.rs` 的訊息含 .cs 與 .kt)。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**
- 呼叫端:全 repo 搜 `_vendored_*`、`_choice_skip_dirs_at`、`_trusted_decl_ref`、`_lens_trusted_ref`、`_mainline_ref`、`_lens_full_sha`、`_lumos_config_at_ref`、`_json_at_ref`,沒傳 deadline 的呼叫端都吃預設 None,簽名相容。
- 測試假函式:`_lens_full_sha`、`_mainline_ref`、`_vendored_*`、`_json_at_ref` 的假函式我搜過都已收 `**_k`,沒找到漏改的。
- 回傳形狀:`_unseen_decl` 改回 frozenset 後,呼叫端全用 `is None` 判斷,沒有 `decl[0]` 或元組解包的殘留。
- 空集合:所有宣告平台都帶 `test_tool` 時回空 frozenset,呼叫端沒有用真值判斷,所以不會被當成「沒宣告」。
- 時間用完:`_vendored_state` 沒時間時當成存在、沒對上,照樣掃;`_unseen_prep` 事後逾時回 `{"error": "逾時"}`。
- 已知取捨:`_choice_skip_dirs_in_worktree` 擋門,可信版本有 skip_dirs 而工作目錄拿掉時會少扣、多唸。計劃與程式說明都寫了,方向安全。

**③ 新發現的同一案例在修前、修後各是什麼結果**
- 只有第 1 條有可比的案例,結果見該條。

文件與案例核對:
- 計劃預期值表補的五列(四列 S3、一列 S2)都有對應測試:S3 四列對新測試或既有 skip_dirs 測試,S2「剛好 20 支」對 `t_honest_test_guard_unseen_list_capped`。
- 〈合約候選〉第 3 條與〈範圍〉1 和程式一致:`_TG_SRC_EXTS` 與 `_KT_SIT_EXTS` 是唯一常數,`_tg_rb_entry` 也讀它。
- 代碼審手冊新增那句引用的 `governance/review-reports/code-CSharp誠實層/cap-retro.json` 存在。

核對時沒找到問題,但屬於未驗證:
- 測試品質標準的「抓不到」清單與 `_TG_LIMITS` 逐字一致:我只看了開頭一段是同一份,沒有逐字比完整串。
- 計劃合約條款 [S3] 的 `[test:]` 沒綁新測試,新測試靠預期值表對應。看不出會做出錯操作,沒有列成 finding。
- 沒做「拿掉每層 deadline 傳遞」的改壞驗證,因為本席不能改工作樹。

固定席節點(圖譜鏡頭):
- `bound-tests-gate`、`pitfalls-code-loop`、`guard-kill`、`design-loop` 等 [家] 節點:這輪只改 `scripts/lumos` 內部函式的選填參數,沒改它們的 ★INVARIANT★ 所指的行為。我沒有重跑這些節點綁的測試,判「不影響」只憑 diff 讀的結果。
- `code-loop守衛main-direct盲區` 與 `scripts/hooks/pre-push`:這輪補丁沒動掛鉤,不影響。

「這次新增的殘留」那題:參考資料說殘留算不出來(鏡頭時間預算用完)。我沒有重算。這輪補丁也沒動 `governance/residual-index.json` 或問答列編號,憑 diff 判無。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp誠實層/整合-sonnet` 已按派工詞的字面指令刪除。

總結:最高 minor,共 1 條,blocking 0 條
