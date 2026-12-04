severity: major

本席已驗:改簽名的函式沒有漏改的呼叫端,手冊的「抓不到」清單與 `_TG_LIMITS` 一致,`-k t_honest` 全綠(70 過 0 敗)。找到 1 條 major、2 條 minor。

1. 選擇點那格的 `choice.skip_dirs` 排除,這輪被搬到新位置,卻沒有任何測試守
severity: major
blocking: 是
引句:「dirs = _choice_skip_dirs_config(cfg)[0]」
佐證 file: `scripts/lumos:86481`(`_unseen_prep`,skip_dirs 改在這裡讀);`scripts/lumos:86527`(`_unseen_choice_cell` 讀 `res["skip_dirs"]`);`scripts/test_lumos.py:160386-160800`(整段 t_honest_* 找不到 skip_dirs)。
具體失敗場景:
- 做法:把 `_unseen_prep` 裡那行換成 `dirs = []`。
- 預期:放行小結與 `choice-points` 會把 `choice.skip_dirs` 底下的 `.cs` 也算成「沒看過」。
- 結果:所有 `t_honest_*` 照綠。我在 `dc25635b5` 的 scripts/skills 複本上做了這個改壞。唯一的紅是 `t_honest_choice_points_names_unseen_cs` 的 3 條斷言,未改壞的複本同樣紅 3 條,所以不是改壞造成的。原因是複本缺 docs 型錄,並非 skip_dirs。
- 影響:計劃〈用詞〉明寫選擇點那格「不在 `choice.skip_dirs`」,這是被規格要求的行為。
- 兩版對照:修前版 `51c9ab21e` 的測試同樣沒有 skip_dirs 案例(grep 無命中)。修後版 `_unseen_choice_cell` 簽名與讀取來源都改了。
- 行為證據:設定 `{"test_profile":"csharp-xunit","choice":{"skip_dirs":[{"dir":"app/src/gen",...}]}}`,改 `app/src/gen/A.cs` 與 `app/src/main/B.cs`,修前、修後都印「1 支 .cs」。目前行為正確,只是沒有測試釘住。
- 最小重現:上面那行換成 `dirs = []`,跑 `python3.14 scripts/test_lumos.py -k t_honest`。
歸因:有證據的原有漏查(修前沒測;修補重寫了這條路徑仍未補)。

2. 計劃〈範圍〉1 還寫舊的共用判斷簽名與回傳形狀
severity: minor
blocking: 否
引句:「新函式 `_unseen_files(rr, rng, seen_exts, mode, deadline)`」
佐證 file: `scripts/lumos:86492`(現為 `..., deadline, memo=None`,回傳多了 `"skip_dirs"`);`scripts/test_lumos.py:160604`(測試因此把 `got == {...}` 放寬成 `.get(...)`)。
具體失敗場景:照計劃寫替身或呼叫端,會漏掉 `memo`,也不知道回傳有 `skip_dirs`。照計劃寫完整字典相等的斷言會紅。範圍 4 已改成「三格傳同一個 memo」,範圍 1 沒跟上。
歸因:有證據的修復回歸(修補改簽名,同步只做一半)。

3. `_unseen_choice_lines(res, rr)` 的 `rr` 參數已沒人用
severity: minor
blocking: 否
引句:「files = _unseen_choice_cell(res)」
佐證 file: `scripts/lumos:86550`、`scripts/lumos:81772`
具體失敗場景:`_unseen_choice_cell` 改成只吃 `res` 後,`_unseen_choice_lines` 仍收 `rr` 卻不用。三個月後的讀者會以為這裡還會讀設定檔,實際上 skip_dirs 已在 `_unseen_prep` 讀完。
歸因:有證據的修復回歸。

三問回答:
- ①原問題的修復效果:
  - 沒有本分支改動時不再印「算不出來」:測試 `t_honest_unseen_step_edges` 用 merge-base 等於 HEAD 驗證,修後綠。
  - 清單上限:`t_honest_test_guard_unseen_list_capped` 驗到 25 支列 20 支加「另 5 支」,`--json` 全列。
  - 共用材料只算一次:`_unseen_prep` 的呼叫次數斷言為 1。
  - off 與 mech_only 兩條邊界:有測。
  - 讀者掃描:全 repo 沒有 `_unseen_decl_exts`、`_unseen_lists`、`_UNSEEN_MEMO` 的殘留。
- ②修補處的路徑:
  - 單獨呼叫的 choice-points 與 test-guard 不傳 memo,走 `memo={}`,仍正確。
  - 推送判定傳共用 memo,decl 預先放入。
  - `_nodehome_list` 與原 ls-tree 同樣做 NFC 正規化。
  - 唯一的相鄰差異:`deadline=None` 時逾時從「無上限」變成 20 秒,正式路徑都帶截止時間,不影響。
  - 未被保護的只有第 1 條的 skip_dirs 路徑。
- ③新發現(第 1 條):修前、修後行為都對(都印 1 支),差別只在修後那條讀取路徑沒有測試守,改壞後測試照綠。

附帶核對:
- 手冊「抓不到」13 項逐項比對 `_TG_LIMITS`,全部一致(只差反引號)。
- 計劃〈合約候選〉第 3 條與〈範圍〉1 的新說法跟程式一致。`_tg_rb_entry` 確實已改讀 `_TG_SRC_EXTS`。`_RG_SRC_EXTS` 是另一條獨立常數,與「常數只是宣告」的說法不衝突。
- 預期值表新增的三列(25 支、推主線、off/clean)都有對應測試斷言。條款的 [test:] 綁定的測試都存在。
- 固定席圖譜鏡頭(`lens-r2.txt`):該檔寫明鏡頭計算超時,所以我沒有逐條判固定席。檔尾「這次新增的殘留」也寫「算不出來」,我無法答。

未驗範圍:
- 沒有整套測試,只跑了 `-k t_honest`。
- 沒有驗 `pre-push` 的實際轉印,是靠測試 `t_honest_prepush_filter_passes_unchecked`。
- 沒有驗 `lumos lint-new` 的結果,只讀了 `lintnew-r2.txt` 的描述。

總結:最高 major,共 3 條,blocking 1 條
