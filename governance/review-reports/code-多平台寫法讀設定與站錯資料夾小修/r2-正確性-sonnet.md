severity: clean

這輪沒有 finding。我逐 hunk 讀了 r2-snapshot.patch,挑具體輸入走過執行路徑,並實際跑了測試、做了改壞實驗。

## 配對案例結果(分開報)

**repair:`t_lens_fallback_multiplatform` ⑥ 與單平台副檔名過濾的文件**
- 主張:起點設定寫錯(未知 profile)丟 `ValueError` 時,「平台根不存在只講一次」記號仍會還原。
- 輸入:`bad = {"platforms": {"old": {...root:"legacy"}, "zz": {"profile": "no-such-profile"}}}`。
- 預期:丟例外,`_PLATFORM_ROOT_WARNED` 與呼叫前相同。
- 修後:跑 `-k t_lens_fallback_multiplatform` 得 10 passed、0 failed。
- 改壞實驗:我把 `_lens_plat_index` 的 `try/finally` 改成成功路徑才還原,只動這一處。⑥ 翻紅,其餘 9 條仍綠,紅的原因是 `old`、`out` 兩個記號沒還原。所以 ⑥ 守得住例外路徑,而且只有它守這條。
- 修前:r2-repair.patch 只改測試與文件,沒改 `scripts/lumos`,`try/finally` 在修前就有。修前沒有斷言保護這條,所以「修復」是補斷言,不是補程式。
- 文件:計劃〈範圍〉1 與 `Systems/派工鏡頭` 的 WHY 行都寫了「單平台也照副檔名過濾」,內容與 `_lens_test_method_re` 的 `ext in exts` 判斷一致。

**preserve:①–⑤ 與 `t_dispatch_lens_fallback_grids`**
- 修後這兩支測試都綠,`t_dispatch_lens_fallback_grids` 是 6 passed、0 failed。
- 修前我沒跑,屬未判定:修前版本沒有獨立執行檔,而 repair 只動測試與文件,沒有行為差異可比。

## 三問

1. **原問題的修復效果**:有行為證據。上面的改壞實驗證明 ⑥ 會因例外路徑沒還原記號而翻紅。
2. **修補處的正常、錯誤、相鄰路徑**:仍成立。
   - 正常路徑:⑤ 與 ①–④ 都綠。
   - 錯誤路徑:例外照常丟給 `_lens_fallback` 的 `except Exception`,印「略(算不出)」。
   - 相鄰路徑:`_choice_plat_prefix` 對 `"."` 回 `""`、對其他根回 `"x/"`,有尾斜線,所以 `android` 不會誤吃 `android2/`;根在 repo 外回 `None`,該平台不參與。
3. **新發現的同案例前後結果**:沒有新發現,不適用。

## 其他已驗的正向主張

- **`--repo` 擋下**:我造了一個 git repo,裡面有 `sub/`,另有指向 repo 與 `sub` 的符號連結。
  - `code-loop check --repo` 帶 `r`、`lnk`、`.`(在 `r` 底下)都放行。
  - 帶 `r/sub`、`lsub`、`..`(在 `sub` 底下)都放行對的一邊;在 `sub` 底下帶 `.` 會擋下,並指出最上層。
  - 理由:符號連結寫法不影響判斷,因為 `_git_toplevel` 問的是 git 的子路徑前綴。
  - 路徑:`scripts/lumos:51979`。
- **macrobench 站錯資料夾**:`_e2e_wrong_root` 在 `here` 自己有設定檔、或 `here` 就是最上層時回 `None`,不會誤擋。只有「這裡沒有、git 根有」才擋。`what` 參數只換訊息文字。
- **`_lens_fallback` 例外接法**:`load_platforms` 丟的例外落在格 1 的 `except Exception`;`TimeoutError` 路徑沒受影響。
- **起點設定不讀工作樹**:`cfg_json` 經 `or {}` 後是 dict,`load_platforms` 的 `_given is None` 才會讀工作樹,所以這條成立。

## 本案特定鏡頭

單平台寫法下,備援結果與修前的差異有兩處:副檔名不屬於該 profile 的測試檔不再用那個 profile 的寫法硬抽(`_lens_test_method_re`),起點設定寫錯時印「略(算不出)」。兩處都已寫進計劃〈範圍〉1 與 `Systems/派工鏡頭`。`_lens_plat_index` 的例外路徑已有 ⑥ 守。

## 圖譜鏡頭

固定席節點這次沒附,因為鏡頭計算超時,所以我只能從 diff 自己判。這份 diff 沒有破壞 `Systems/派工鏡頭`、`Systems/代碼審修正關卡`、`Systems/pitfalls-code-loop`、`Systems/macrobenchmark-adapter` 與 `Systems/android-e2e-acceptance` 宣稱的行為或合約。這幾篇說明都已同步改寫,與程式一致。

## 未驗範圍

- 全套測試沒跑。
- `-k` 子集只跑了兩支,即 `t_lens_fallback_multiplatform` 與 `t_dispatch_lens_fallback_grids`;`t_code_loop_*` 與 macrobench 相關測試沒跑。
- 我只在上述手造 repo 驗了 `--repo`,沒驗 `GIT_DIR` 與 `GIT_WORK_TREE` 並存的情形。
- `_fix_changed_tests` 只讀了程式,沒實跑。

總結:最高等級 clean,blocking 0 條。
