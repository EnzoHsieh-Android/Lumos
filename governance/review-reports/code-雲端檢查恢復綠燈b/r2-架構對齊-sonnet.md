severity: minor

四問結論:前三問對齊;第四問查到兩條 minor,沒有 major。我跑了 `python3.14 scripts/test_lumos.py --serial -k` 的小子集:`t_run_inproc_matches_subprocess`、`t_runner_now_file`、`t_ci_yml_speed_shape`、`t_prepush_docs_run_subset`、`t_prepush_graph_note_runs_docs_graph`、`t_ci_yml_matrix_and_gates_shape`,全綠。

**1. 分層與依賴方向**
- 對齊。`run_inproc` 放在 `run` 旁,呼叫 `_cli_inproc`。`_cd_run` 也呼叫同一支,方向一致。
- 剩下的小瑕疵是:通用的 `_cli_inproc` 仍定義在 contract-diff 區塊(`scripts/test_lumos.py` 約 199689 行附近),離 `run_inproc` 很遠。這只影響讀碼順序,執行沒問題,我沒另列。
- `_ppds_harness` 把三支掛鉤測試的共同場景抽出來,方向正確。

**2. 命名與錯誤處理**
- 對齊。`_cd_cli_inproc` 改成 `_cli_inproc` 後,我 grep 全 repo(扣除卷證)沒有殘留舊名。
- `_write_now_file` 吞 `OSError`,有測試(④)釘住。`run_inproc` 的 `expect_rc` 丟 `AssertionError`,格式與 `run` 相同。

**3. 第二種做法**
- 沒有新增。`_cli_inproc` 是把原有的 `_cd_cli_inproc` 改名並加上 `err` 參數,沒有另寫一套。
- 掛鉤測試拆成三支,沿用同一個 `_ppds_harness`、`_sc_setup`、`_sg_commit`。

**4. 修補差異有沒有帶進新的錯**
- 改名:沒有漏改。
- `_cli_inproc` 說明列的子指令:
  - 「不能走這裡」的名單,`scripts/lumos` 都對得上:
    - `secret-scan` 走 `_lint_wt_begin`(67090)。
    - `lint-new --worktree` 走 `_lint_wt_begin`(51001)。
    - `choice-kill` 走 `_lint_wt_begin(handler=False)`(101227)。
    - `deploy-verify` 在 52804 有 `signal.signal`。
    - `situation-rule` 在 94462 到 94532 有 `signal.signal`。
    - `spec-origin` 與 `spec-gate` 走 `_so_hard_limit` 的 `SIGALRM`。
  - 說明裡列為「查過、不裝訊號」的 `canary record`、`loop status`、`lint-check`,在 `_cli_inproc` 的使用處沒有走到上述路徑。
  - `contract-diff` 的情況:它在真的叫 oasdiff 時(`_cd_compare`,67681)會呼叫 `_lint_wt_begin(handler=True)`,和說明寫的「不裝訊號處理」有出入。這句話是舊說明就有的,不是這次修補帶進來的,所以不列。
- 新補的工作目錄案例:
  - `lint-check` 不帶 `--repo` 時,`_anchor_repo_root` 從 cwd 往上找 `.git`。
  - 案例用 `mkdtemp` 建一個非 git 目錄當專案外。同檔 197883 行的 secret-scan 案例用的是同樣做法,所以沒有新增假紅風險。
  - 唯一差別是 `out_dir` 的 rmtree 沒包 `finally`,跟既有寫法一致,不列。
- 拆開後的前置:拆出的兩支靠 `_ppds_harness` 補齊場景。我跑過,各有自己的前置斷言(舊版假執行器那條 `(現場成立)` 還在),都綠。
- 筆記數字:
  - 台數與份數對得上:14 台、28 份、`SHARD_TOTAL` 28。
  - 2054 乘 6/7 約 1760,加安裝約 31 分鐘,算得出來。
  - 2.7 秒與 10.7 秒約差四倍,也對。
  - 掛鉤測試「拆前 10 趟推送,拆後 7 趟」與 TIMEOUT 註解一致。
  - 不一致處見 F2。

### F1 新拆出的圖譜筆記掛鉤測試沒有個別上限,本機餘裕只有 2 到 3 倍
severity: minor
blocking: no
引句:「def t_prepush_graph_note_runs_docs_graph():」
佐證 file: `scripts/test_lumos.py:88763`(測試本體)、`scripts/test_lumos.py:51298`(`TIMEOUT_OVERRIDE` 沒有這一支)、`governance/test-durations.json:3108`(110 秒)
依據: repro: `python3.14 scripts/test_lumos.py --serial -k t_prepush_graph_note_runs_docs_graph`
```
69.1s  t_prepush_graph_note_runs_docs_graph  (餘裕 3x)  ⚠ 餘裕不足 3 倍
(第一次跑:83.3s  (餘裕 2x)  ⚠ 餘裕不足 3 倍;當時機器負載 9.65)
```
說明:這支測試要真跑兩次推送掛鉤,耗時表記 110 秒,卻吃全域 180 秒上限。同檔 `t_m2_cluster_gate` 本機約 93 秒,在 CI 兩次超過 180 秒被砍,最後給了 360 秒。這次修補的目的就是不讓測試貼著上限,這支新測試卻帶著執行器自己印的「餘裕不足」警告。我沒能翻出紅燈,只有本機餘裕警告加同檔先例;而且我跑的時候機器負載偏高,實際餘裕可能略好。建議推前確認它在 CI 慢機器上的餘裕,或比照同族給個別上限。

### F2 筆記說「四支貼著上限」,修補刪掉拆測試那句後,第四支的處理沒人交代
severity: minor
blocking: no
引句:「決定讓測試變快、不放寬上限:省掉另開程序之後,本機從 102、116、129 秒降到 11、3、10 秒。」
佐證 file: `docs/lumos-toolchain-knowledge/Issues/CI全套分片貼著45分鐘上限被取消.md:102`、`docs/lumos-toolchain-knowledge/Systems/測試執行器.md:38`
依據: file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:38`
說明:
- Issue 同段開頭寫「四支貼著自己的上限」,但這段只交代三支改成程序內跑。第四支是推送掛鉤那支,實際是拆成三支,這一句被修補整句刪掉。
- `測試執行器.md` 的 WHY 寫「[因:…三支因此在雲端跑到上限的九成以上、一支超時判紅]」,等於把四支都歸因於另開程序的啟動成本。但掛鉤那支的成因是一個測試裡推送十次,不是啟動成本,拆法也不同。
- 後果:下一個讀的人只能從程式碼和 git log 查那支掛鉤測試怎麼處理的。這個缺口在這兩篇筆記裡補不起來。

不對齊共 2 條,其中 major 0 條
