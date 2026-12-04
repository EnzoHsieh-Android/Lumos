severity: clean

本輪零 finding。修補差異裡的程式改動都是小重構,我沒找到能出錯的極端輸入。

**已驗主張與證據**

- **剩餘秒數改用 `_git_timeout`**
  - `_sc_numstat`:deadline 為 None 時仍是 `left=None`,即不設逾時,既有兩個呼叫端行為不變。有 deadline 時改成 `min(20, 剩餘)`。
  - 該上限與 `_UNSEEN_BUDGET = 20.0` 相同,所以這個 20 秒上限實際上不會多擋任何東西。這是我讀程式推出來的,沒另外跑測試。
  - `_unseen_prep`:deadline=None 時 `_git_timeout` 回 20,跟舊的 `else 20` 等價。
  - 截止時間剛好 0 時 `left<=0` 回「逾時」,git 呼叫 0 次,舊版也是這個結果。
  - 逾時判斷經 `_git_timeout` 算,deadline=None 時永遠是 20,不會誤判成「逾時」。
  - 證據:`t_honest_code_loop_ok_names_unseen` 的「截止時間已過、git 呼叫 0 次」那條綠。
- **`_unseen_choice_lines` 拿掉 `rr` 參數**:唯一呼叫端 `cmd_choice_points` 已同步,函式本體沒用到 `rr`。
- **`disarm_unseen()` 與 `arm_unseen` 成對**:`on_ok = None` 只剩 `__init__`、`fin`、`disarm_unseen` 三處。merge-base==HEAD 那條早退行為不變,`t_honest_unseen_step_edges` ①綠。
- **`_tg_rb_entry` 改讀 `_TG_SRC_EXTS`**:這項在程式裡其實不是本輪修的。修前 `dc25635b` 的 `_tg_rb_entry` 就已經是 `tpath.endswith(_TG_SRC_EXTS)`(`git show dc25635b:scripts/lumos` 對得上),修補差異只補了測試。新測試有前置斷言加換常數的兩邊檢查,能抓「改回字面 `(".kt", ".java")`」。
- **test-guard 清單上限**
  - 剛好 20 支:逐行列 20 支、不印「另 N 支」。
  - 25 支:另 5 支、`--json` 全列。
  - 21 支只靠 `len(fs) > _UNSEEN_LIST_MAX` 這一行的程式推理,沒另外跑。
  - 檔名走 `_kill_esc`;`more` 的計算只依 `len(fs)`。
  - 測試另有 `cap==20` 的前置檢查,上限被改掉會紅。
- **新增的放行小結案例**:⑤分支頂端已在主線且帶範圍、⑥`choice.skip_dirs` 排除,都在 `t_honest_unseen_step_edges`,現場有前置斷言。
- **測試結果**:`python3.14 scripts/test_lumos.py -k honest` 為 90 passed, 0 failed。

**圖譜鏡頭**
- 固定席節點(`bound-tests-gate`、`guard-kill`、`design-loop`、`lumos-cli-lifecycle`、`lumos-cli-read`、`測試假綠形態`、`pitfalls-code-loop`、`code-loop守衛main-direct盲區`)宣稱的行為與合約,本輪差異都沒碰。
- 本輪只動誠實層的提醒與共用材料計算,不改 rc、不寫治理帳、不動綁定測試的跑法。
- 檔尾「這次新增的殘留」:該段本身寫明「時間預算用完、算不出來」。本輪差異不含 `residual-index.json` 或問答列變更,所以沒有可對照的殘留問答,我也沒獨立重算。

**三問回答**
1. 原問題的修復效果:上述各項都有行為案例,且在修後版本跑綠。修前紅燈的證據我只對 `_tg_rb_entry` 查了(修前程式已是 `_TG_SRC_EXTS`,所以那條案例是補測試,不是修行為)。其餘各項沒跑修前版本,沒有修前紅的證據,只靠讀程式推出前後等價,所以未判定「修前會紅」。
2. 修補處的正常、錯誤與相鄰呼叫路徑:`deadline=None`(既有呼叫端)、deadline 已過、deadline 剛好 0、mech_only、merge-base==HEAD 都仍成立。
3. 新發現:無,所以沒有修前/修後對照。

**未驗範圍**
- 三格共用材料在某格例外或逾時時,另兩格拿到什麼。我只讀了 `_unseen_prep` 的共用算法,沒動手做注入例外的實驗。
- 檔名含控制字元、換行、超長、改名、刪除、二進位的實際輸出。
- 鎖檔:派工詞指的 `112500816…json.warming` 在 dispatch-lens 目錄裡不存在,我沒有刪任何鎖,也沒等它。

總結:最高 clean,共 0 條,blocking 0 條
