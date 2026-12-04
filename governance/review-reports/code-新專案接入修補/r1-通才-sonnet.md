severity: major

我對六項修補都跑了端到端實驗,範本空殼跳過那條抓到測試漏洞。六項修補的行為我都驗過。新增和被牽連的測試在原始碼 repo 全綠(`-k` 子集:anchor、enforcement、nodehome_new,加上各新測試)。我用 init 加 new system 加 git commit 走過真掛鉤,範本空殼提交時確實不唸。

1. 「只豁免剛新建的」這條邊界沒有測試守住,拿掉守衛測試照綠。
severity: major
blocking: 是
引句:「if route_src.get(rel, rel) not in B.notes and _nodehome_is_skeleton(note["text"]):」
file: `scripts/lumos:52551`
- 修補宣稱:`_nodehome_evaluate` 的 [S15] 只對「這次才新建、又是範本空殼」的節點跳過。筆記裡也明寫 `[不選:…豁免所有新節點…]`,並說「舊節點多掛一支沒提到照唸」。
- 漏洞:測試 `t_newsys_code_not_hinted_unmentioned_at_commit` 的「舊節點」對照組,正文是 `實作在 src/a.py`,不是空殼,所以分辨不出「只豁免新建」和「豁免所有空殼」。
- 具體改壞:把 `route_src.get(rel, rel) not in B.notes and ` 整段拿掉。測試跑出 `4 passed, 0 failed`。
- 會漏掉的情境:上一個提交建了空殼 `new system 空殼 --code src/a.py`,下一次 `lumos append 空殼 about_code src/b.py`。
- 重現:在 repro 專案(src/a.py、src/b.py,節點 空殼,基準提交時為空殼)跑 `lumos append 空殼 about_code src/b.py` 後 `git add -A`,再跑 `lumos home check --staged`。
  - 原碼:輸出含「沒提到」,`grep -c` 得 1。
  - 拿掉該條件的改壞版:得 0。
- 缺的案例:舊的空殼節點多掛檔,要有人唸。

2. `_nodehome_is_skeleton` 的「摘要只有空前綴」那半沒有測試守住。
severity: minor
blocking: 否
引句:「if t and not re.fullmatch(r"[A-Z][A-Z-]*:", t):」
file: `scripts/lumos:52577`
- 把該 `return False` 整段換成 `pass`,`t_newsys_code_not_hinted_unmentioned_at_commit` 仍是 `4 passed`。
- 失敗情境:新建節點摘要寫了真內容(例如 `WHY:…`)但正文只有標題,about_code 卻沒提到檔,提交時會被當成空殼放過。
- 測試只用「正文有內容」那一條路,沒有「摘要有內容、正文空」的案例。

3. 新測試無條件讀來源 repo 才有的 `skills/`,沒掛 `_need_src`,在消費專案會紅。
severity: minor
blocking: 否
引句:「新測試讀 skills/ 或本 repo 的注入區塊,消費專案(沒有 skill、注入的是自己的 slug)更新後全套會紅;來源 repo 專用的斷言拆出來掛 _need_src」
file: `scripts/test_lumos.py:132146`
- 這是 `筆記內容閘` 節點記的既有 PITFALL。`t_lint_new_no_config_says_nothing_machine_checked` 最後一段直接讀 `skills/lumos-code-loop/SKILL.md`。
- 重現:在 `lumos init` 後的消費專案(沒有 skills/)跑 `python3.14 scripts/test_lumos.py -k t_lint_new_no_config`,前 5 項通過,最後得到 `✗ … EXCEPTION: [Errno 2] No such file or directory: '…/skills/lumos-code-loop/SKILL.md'`。
- 影響有限:`t_update_dry_run_lists_vendored_changes` 等既有測試在消費專案本來就因缺 `install-graph-toolchain.sh` 而紅。這支新測試只是多加一支假紅,所以定 minor。
- 改法:手冊那段拆出來,前面加 `_need_src("skills/lumos-code-loop/SKILL.md")`。

## 圖譜與 manifest 判定(分組摘要)

- 固定席節點:`lumos-cli-lifecycle`、`lumos-cli-read`、`pitfalls-code-loop`、`bound-tests-gate`、`guard-kill`、`design-loop` 等。
  - 本次改動沒有碰到它們宣稱的合約:re-inject 只覆蓋 sentinel 之間的 body、search 排除 superseded、bound-tests 逐支真跑、guard kill 的退出碼優先序、設計審處置閘。
  - 對 `lumos-cli-lifecycle`:被刪的 KEY「vendor 結尾 diff 自癒」不是 INVARIANT,沒有綁定測試,新的 WHY 已承接。
  - 對 `bound-tests-gate`:這次只改了指令輸出文字,沒動 `code-loop check`。
- 帶 INVARIANT 的節點:其餘節點(lifecycle、read、bound-tests、guard-kill、design-loop)的 INVARIANT 都只牽連 `scripts/lumos` 與測試,走不進它們各自的型別。
- manifest:4006 條 lint:ruff 是整檔既有告警,我不報。
- 表態記錄:`py-eventloop`、`py-parallel`、`py-external`、`py-memory`、`py-hotpath` 的 na 理由跟我讀到的一致,都是同步命令列流程。
- 其他確認過的行為:
  - `_anchor_files_for` 只影響 `approve`;`verify` 看基準線內容,不受影響。
  - 消費專案的 ANCHOR_FILES 與 `_VENDORED_ALL` 的差集只有 `scripts/test_autonomous_loop.py`。
  - `cmd_install` 只從 `main()` 呼叫。
  - 6 篇 Issue 與 5 篇 Systems 節點 `lumos lint` 全部 0 問題。
  - 舊字串「結尾自癒:補齊 installer 漏的」除了被改的測試外,沒有別處解析它。

我的臨時目錄已經用字面路徑清掉了。

severity: major
