severity: clean

沒有 finding。我從資源角度找不到會做出錯行為的洞,下面是已驗的範圍和證據。

**歸因說明**:沒有 finding,所以沒有要歸因的新發現。下面唯一一個「修前修後各跑一次」的案例,兩版結果相同,不是修補造成的回歸。

**已驗項目與證據**
- **子程序收尾**:`_install_project_hint` 的 `git rev-parse` 帶 `timeout=10`。`subprocess.run` 逾時或 Ctrl-C 時會自己殺掉子程序,所以不會留孤兒。`except Exception` 會吞掉 `TimeoutExpired` 和 `UnicodeDecodeError`。
- **bootstrap 的 install 子行程**:改在來源目錄跑(`cwd=str(home)`)。我讀過 `cmd_install` 的內容,它只用 `__file__` 和 `Path.home()`,不依賴 cwd,所以換 cwd 不改行為。這個子行程本來就沒有逾時,這次沒有新增這個缺口。
- **`sh -c` 包的 install**(`t_wire_cmd_edges_standalone_vault_and_odd_paths` 用到):用 `exec` 取代 shell,不會殘留。
- **錨點清單**:`_anchor_files_for` 只在 approve 路徑使用。我實際載入 `scripts/lumos` 檢查,`ANCHOR_FILES` 裡不在 `_VENDORED_ALL` 的只有 `scripts/test_autonomous_loop.py`,符合意圖。
- **新增測試的耗時(實測)**:12 支新測試各用 `-k` 單獨跑,都是 passed、0 failed。
  - 單支耗時:install_hints 6s、enforcement_suggestion 8s、wire_cmd_edges 8s、wire_suggestion 6s、enforcement_suggests_init 4s、vendor_message 5s、doctor_gradle 4s、newsys_skeleton 13s、newsys_template 6s、newsys_code_not 17s、lint_new_no_config 6s、anchor_consumer 4s。
  - 每次啟動載入 `scripts/lumos` 約花 3 到 4 秒,所以單支數字含這段。扣掉啟動後,12 支合計大約多 40 秒。
- **測試暫存**:`gctl-run-*` 隔離的家目錄與暫存目錄之外,`/tmp` 和 `/var/folders` 下沒有殘留的 `gctl-*`。
- **熱路徑**:`_nodehome_is_skeleton` 只對「這次新建、且是 system 類」的節點各解析一次 frontmatter,不是每個節點都跑。`_stack_ext_counts` 多了一次 `.lower().endswith`,可忽略。`_project_wire_cmd` 在 enforcement 只於有層沒生效時才呼叫一次。
- **開場掛鉤時間預算**:這次對掛鉤只改了 `_enforcement_alert` 的字串,沒有新增子程序或 I/O,沒碰到預算。
- **邊界檢查**:我造了「`docs/` 權限 000」的 git repo,修前(2f7378c2)與修後(d7e02266)跑 `install --force` 都是同一個 `PermissionError` traceback、rc=1。`_vault_in` 沒有包 try,這是原有行為,修前就會這樣。因為兩版一樣,不算這次修補的回歸;我也沒有找到修補讓它變糟的證據。

**三問**
1. **原問題的修復效果**:install 結尾提示、enforcement 建議、bootstrap 中間態,三處共用 `_project_wire_cmd`。對應測試 `t_install_hints_init_in_uninit_repo`(6 passed)、`t_enforcement_suggestion_follows_each_condition`(8 passed)、`t_wire_suggestion_actually_wires_half_project`(5 passed)都過。最後一支真的照建議跑 `init --force` 並確認 `scripts/lumos` 裝進來。上面只有這三支加上 `t_vendor_message_first_init_vs_refill`(10 passed,涵蓋裝工具檔說明分三種)我用 `-k` 單獨跑過。
2. **修補處相鄰路徑**:
   - 已驗:錨點清單、非 git 目錄、獨立圖譜 repo、目前目錄被刪掉、怪名路徑,對應測試都過。
   - 未驗:`docs/` 不可讀(見上,修前就壞)、Windows 路徑、受限檔案系統。
3. **新發現同一案例修前修後**:沒有新發現。`docs/` 不可讀案例修前修後結果相同。

**未驗範圍**:我沒有跑不帶 `-k` 的全套,所以不能對整體無回歸下保證。

總結:最高等級 clean
