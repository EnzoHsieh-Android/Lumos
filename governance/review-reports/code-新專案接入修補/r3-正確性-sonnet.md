severity: major

1. bootstrap 在來源目錄跑 install 子行程,相對的 `--lumos-home` 與 `$LUMOS_HOME` 因此失效
severity: major
blocking: 是
引句:「env=dict(os.environ, LUMOS_HOME=str(home)),」
file: `scripts/lumos:39295`(`cwd=str(home)).returncode` 在同一個呼叫,接在 `scripts/lumos:39294` 的 `env=` 後面)
失敗場景:
- `home = Path(lumos_home or os.environ.get("LUMOS_HOME") ...).expanduser()` 沒有轉成絕對路徑。
- 子行程的指令是 `str(home / "scripts" / "lumos")`,環境變數是 `LUMOS_HOME=str(home)`。
- 修補把子行程的 cwd 改成 `home`。相對路徑於是改以 `home` 為基準,不再以專案為基準。
- 輸入:專案 `deep/q`(git repo),執行 `lumos bootstrap --lumos-home ../../repo`。`$LUMOS_HOME=../../repo` 同樣會壞。
- 修後 d7e02266 的結果:
  - 輸出 `can't open file '.../repo/../../repo/scripts/lumos': [Errno 2] No such file or directory`
  - 接著印 `提醒:重新安裝(install --force)失敗,回傳碼 2`,結尾是 `✗ bootstrap 部分失敗:install`
  - 步驟 3 照常進行,機器層沒裝上卻被當成部分成功。
- 修前 2f7378c2 的結果:同一指令 rc0,印 `✓ bootstrap 完成`。
- 為什麼沒被測試抓到:`t_bootstrap_autoinit` 只用絕對路徑的 home。我另試 `--lumos-home ../repo`,因為 project 與 repo 剛好是同層同名目錄,路徑碰巧還能解到,所以沒壞。
- 修法:`home = ....expanduser().resolve()`,或傳 `str(home.resolve())`。
歸因:有證據的修復回歸。兩版查證命令是 `cd deep/q && python3.14 <repo>/scripts/lumos bootstrap --lumos-home ../../repo`。修前 `git show 2f7378c2:scripts/lumos | grep -c "cwd=str(home)"` 為 0,修後有。

2. install 提示用 `.strip()` 取 git 根目錄,尾端空白的目錄名會被誤判成沒圖譜
severity: minor
blocking: 否
引句:「root = Path(top.stdout.strip())」
file: `scripts/lumos:36572`
失敗場景:
- 已接上的專案放在名為 `p4 `(尾端有空白)的目錄。`git rev-parse --show-toplevel` 輸出 `…/p4 \n`。
- `.strip()` 把目錄名自己的空白也剪掉,路徑變成不存在的 `…/p4`,`_vault_in` 回 None。
- 實跑 `lumos install --force`,印出 `⚠ 這個專案還沒接上(…/p4,沒有圖譜)` 與 `lumos init`。同一目錄的 `enforcement` 判斷正常。
- 這正是修補主題「怪路徑」;`_kill_esc` 只管顯示,取路徑這一步沒顧到。
- 修法:改用 `.rstrip("\n")`。
歸因:有證據的原有漏查。2f7378c2 的 `_install_project_hint` 就有同一行 `root = Path(top.stdout.strip())`,不是這次修補造成的。

3. `docs/` 讀不了時,install 與 enforcement 在機器層裝完之後以 traceback 結束
severity: minor
blocking: 否
引句:「cands += [sub for sub in sorted(docs.iterdir()) if sub.is_dir() and sub.name.endswith("-knowledge")]」
file: `scripts/lumos:39453`(呼叫點 `scripts/lumos:36573`)
失敗場景:
- git repo 裡有一個權限 000 的 `docs/` 目錄,執行 `lumos install --force`。
- `_project_wire_cmd` 在 `_install_project_hint` 的 try 外面呼叫,`iterdir()` 拋 `PermissionError`。
- 結果是 traceback,rc=1。`_install_project_hint` 的 docstring 卻寫「提示不能讓裝好的 install 回非零」。`enforcement` 同樣以 traceback 結束。
- 修前 2f7378c2 的 `install --force` 也是同樣的 `PermissionError` traceback,所以不是回歸。
- 實際發生機率很低。
歸因:有證據的原有漏查。

**三問**

① 原問題的修復效果,各附 claim、input、expected、before/after、attribution:

| claim | input | expected | after d7e02266 | before 2f7378c2 | comparison / attribution |
|---|---|---|---|---|---|
| 只有圖譜的專案,提示的那句真的能接上 | `init --no-hooks` 之後 `install --force`,再照提示跑 `lumos init --force --no-pull` | 提示 `lumos init --force`;跑完 `scripts/lumos`、`CLAUDE.md` 都在,兩道 git 掛鉤 active,`enforcement` 與 `install` 都不再說還沒接上 | 與 expected 相符 | 未跑 | 修後事實成立;修前未驗,歸因未判定 |
| 獨立圖譜 repo 不被叫去 init | `MOC/` + `Systems/` 的 git repo,跑 `install`、子目錄 `install`、`enforcement`、`bootstrap --lumos-home <絕對路徑>` | 不提示 init;bootstrap 印「本身就是圖譜 repo」 | 與 expected 相符 | 未跑 | 同上 |
| bootstrap 中間態教 `--force` | 有圖譜、沒工具檔,跑 `bootstrap` | `[3/3] ⚠ … 跑 `lumos init --force` 補齊` | 與 expected 相符 | 未跑 | 同上 |
| lint-new 沒宣告工具時明講沒查 | 無 `lint.json`,跑 `lint-new --diff HEAD~1..HEAD` | rc0,多印「退出碼 0 在這裡是刻意不查」 | 與 expected 相符 | 未跑 | 修後事實成立;`--json` 的 `rc_class` 仍是 `"pass"`,說明文字只在人讀輸出裡,機器讀的人看不到 |

案例來源是 `r3-behavior-cases.json`;其他行為案例只讀了清單,沒逐項重跑。

② 修補處的正常、錯誤與相鄰呼叫路徑:
- 正常與錯誤路徑成立:
  - 子目錄執行 install(已接上與未接上兩種)判斷正確。
  - 非 git 目錄不提示。
  - `enforcement` 的條件分支成立(兩道掛鉤都 inactive 才改建議)。
  - `_nodehome_is_skeleton`:剛建的範本回 True,填了摘要或正文後回 False。
- 相鄰路徑出問題的有兩處,各見上面的 finding:
  - bootstrap 子行程的相對路徑:finding 1。
  - 目錄名有尾端空白:finding 2。
- 已知未修的相鄰問題:已接上專案的新 clone,`core.hooksPath` 沒設,`enforcement` 仍教 `install --force`,照做兩道掛鉤仍 inactive。Issue 〈enforcement對新clone專案教install--force接不上掛鉤〉已記載,我在 p2 重現了,所以不另列 finding。
- 其他弱點:
  - `_nodehome_is_skeleton` 遇到 YAML list 形式的 summary,會把 list 當成空字串,誤判為空殼。實際筆記都用 `|-`,所以只列為弱點。
  - `*.gradle.kts` 排除會連 buildSrc 的預編譯外掛一起漏算。這影響很小,未驗證。

③ 新發現的同一案例,修前與修後各是什麼結果:
- finding 1:修前 rc0、修後 rc1,見上。
- finding 2:修前與修後相同,都誤判。
- finding 3:修前與修後相同,都 traceback。

**圖譜鏡頭(固定席)**
- `lumos-cli-lifecycle`(★INVARIANT★ re-inject 只覆蓋 sentinel 之間、之外 byte-equal):不影響。這次改的是 install 結尾提示、`_vendor_toolchain` 的訊息、bootstrap 分流、錨點清單和 enforcement 建議,都沒碰 re-inject 的寫入。`_vendor_toolchain` 仍呼叫 `_reinject_all`,順序沒變。
- `lumos-cli-read`(search 不排除 stale):不影響。這次沒動 search。
- `guard-kill`、`bound-tests-gate`、`測試假綠形態`:不影響。這次沒動 guard kill 的 rc 順序或 JSON 純度,也沒動 code-loop check 對綁定測試的處理。`lint-new` 只多一行說明文字。
- `codex-harness`、`pitfalls-code-loop`、`loop-convergence-recording`:不影響。開場 hook 只改了一句提醒文字。
- 其餘固定席只列名,沒逐篇讀。

**manifest**
`lumos lint-new` 為 rc0、clean。我沒另外報 ruff 類別的告警。

**角色卡**
- be-api-compat:對外沒有 API 欄位或預設值變動。唯一的外部可見變動是 stdout 與 stderr 的訊息文字。`lint-new --json` 的欄位不變,但 no-config 時 JSON 前面仍有人讀文字(原本就如此)。
- be-authz:這次沒有新增端點,不適用。

**未驗範圍**
- `_stack_ext_counts` 的 gradle 排除、`_ns_tag_hints_collect` 的空 RULE 行、`_anchor_files_for`:我只讀程式與核對 `_VENDORED_ALL` 的交集(只差 `test_autonomous_loop.py`),沒實跑。
- `anchor approve` 與 `anchor verify` 都沒實跑,只讀程式。verify 讀基準線自己的鍵,不用 `ANCHOR_FILES`。
- 我沒跑 `test_lumos.py`,也沒做修前修後的整體回歸比對。

總結:最高等級 major
