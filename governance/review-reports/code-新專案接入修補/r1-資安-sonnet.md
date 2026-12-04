severity: minor

1. 判「是不是工具鏈 repo」只看一支檔在不在,工具鏈 repo 缺這支檔時會少錨一個驗證器
severity: minor
blocking: 否
引句:「return [rel for rel in ANCHOR_FILES if rel in _VENDORED_ALL]」
file: `scripts/lumos:39487`
- 誰:使用者本人,在工具鏈 repo 的工作樹照常跑 `lumos anchor approve`。
- 從哪:`cmd_anchor_approve` 改走 `_anchor_files_for`。它靠 `_is_toolchain_repo` 判分流,而這個函式只查 `skills/lumos-project-notes/SKILL.md` 在不在。
- 送什麼:工作樹裡沒有 `skills/` 的工具鏈 repo,例如稀疏簽出排除了 `skills/`,或那支檔暫時被刪。
- 拿到什麼:工具鏈 repo 被誤判成消費專案,錨點清單少掉 `scripts/test_autonomous_loop.py`。`anchor verify` 只比對基準線裡有的檔,那支驗證器之後不再被守,也不會報缺檔。
- 重現:我在複本 checkout 到 `ef8f207`,執行 `git sparse-checkout set --no-cone '/*' '!/skills/'`,再執行 `python3.14 scripts/lumos anchor approve --repo <複本> --note t`。輸出是「14 個錨點寫入 baseline」,基準線裡 `scripts/test_autonomous_loop.py` 為 False。修補前同樣的工作樹會用整份 `ANCHOR_FILES`,那支檔不會被丟掉。
- 定級理由:前提是稀疏簽出或刪檔,不是平常操作,而且被丟掉的只有這一支驗證器,hook 層的檔都還在。所以我只給 minor,沒升 major。

其餘本案特別留意的三點都已看,沒有可用的攻擊路徑。
- 消費專案多放 `skills/lumos-project-notes/SKILL.md`:只會多錨,不會少錨。
- 消費專案自己放了 `scripts/test_autonomous_loop.py`:重簽後它不再進基準線,但那不是它的驗證器,無風險。
- 空殼節點跳過 [S15]:`_nodehome_is_skeleton` 要求摘要只有空前綴、正文只有標題,而且節點必須是這次才新建的(`route_src.get(rel, rel) not in B.notes`)。寫了任何內容的節點照查,舊節點多掛檔也照唸。放過的只有「正文本來就不可能提到檔名」的空殼,而且只是提醒,不是擋。
- `lint-new` 沒宣告工具:退出碼照舊 0,這次只多印一句警語,沒有新增繞過。「沒宣告就不查」是修補前就有的決定。

三類逐類:
- ① 提示注入:已看,無。新增的輸出字串都是固定常數;`_print_vendored_copy` 印的檔名來自 `_VENDORED_ALL` 常數;`_install_project_hint` 印的是使用者自己 cwd 的 toplevel 路徑。
- ② 讀寫與執行越界:已看,無。`_install_project_hint` 只跑 `git rev-parse --show-toplevel`,不會觸發 fsmonitor 或 hook,沒有 shell 插值。新增的寫檔只有 `anchor approve` 寫 repo 內的基準線,路徑固定。diff 和測試檔沒有新密鑰或信箱,測試裡的子程序都是列表參數、沒開 shell。
- ③ 非刻意一步繞過:除了 finding 1,已看,無。`_stack_ext_counts` 跳過 `*.gradle.kts` 只影響 doctor 的提醒與技術棧推測,不碰守衛。`_enforcement_root` 只是把原本的找根邏輯抽出來,行為一致。

看過的檔(patch 改到的全部):
- `docs/lumos-toolchain-knowledge/Issues/` 下六篇:`doctor把gradle建置腳本算成掃不到的測試檔.md`、`init印installer漏檔讓人以為安裝出錯.md`、`new-system範本一建好就被提交提醒唸.md`、`新專案跑install不會提示要init.md`、`沒宣告檢查工具時新增告警閘回成功碼.md`、`消費專案的錨點清單含工具鏈專用檔.md`
- `docs/lumos-toolchain-knowledge/Systems/` 下六篇:`anchor-integrity.md`、`lumos-cli-lifecycle.md`、`pitfalls-code-loop.md`、`每支檔有家.md`、`筆記內容閘.md`(以上五篇逐行看過),另一篇 patch 內同批改的筆記
- `/Users/enzo/harness/lumos-onboard-fixes/scripts/lumos`
- `/Users/enzo/harness/lumos-onboard-fixes/scripts/test_lumos.py`(掃過命令與環境相關行)
- `/Users/enzo/harness/lumos-onboard-fixes/skills/lumos-code-loop/SKILL.md`

我的暫存目錄 `/tmp/lumos-seat-work/code-新專案接入修補/資安-sonnet` 已照指定字面指令刪除。

severity: minor
