severity: major

第 2 輪邊界鏡頭。重現都在我的臨時目錄副本上跑,沒有呼叫 claude,臨時目錄已刪,repo 的 `git status` 跟開工時相同。原樣的 `selftest.py` 在副本上全過(0 個沒過)。沒讀上一輪的席報告、收貨或修正紀錄。派工詞提到的「修補鏡頭與三問」在派工詞與 lens2.txt 裡都沒有找到,所以沒有逐題回答。

以下路徑都在 `governance/eval/skills-no-regression/` 底下。

## F1 判分途中按 Ctrl-C,錯的分數會被存成有效結果
severity: major
依據: repro: 假一題,判分裡用 `Run.sub` 跑 `sleep 3`,經 `run_jobs` 執行,途中對整個前景程序群組送 SIGINT(等同終端機按 Ctrl-C)
```
收尾中,正在停掉跑到一半的場次;再按一次強制結束
存下的結果: {'task': 'X', 'checks': {'lint過': False, '沒收齊前不改程式': True}, 'grade_error': ''}
中途停止
```
blocking: 是

`run.py` 的 `run_group`、`tasks.py` 的 `Run.sub`。

引句:「return subprocess.run([*self.wrap, *a], cwd=self.d, env=F._git_env(), encoding="utf-8", errors="replace", capture_output=True, timeout=limit)」

- 判分的子程序沒有另開程序群組,終端機的 SIGINT、SIGHUP 會直接打到它。
- 主程序的處理器只立旗標,不丟例外,所以判分照常往下走。
- 被殺的指令只回非零碼,沒人檢查。`lint` 類檢查因此判沒做。
- `r.git()` 只取 stdout,git 被殺時回空字串。`c_partial` 的 `changed` 變成空集合,「沒收齊前不改程式」這條硬規則反而判通過。
- 這一場的 `invalid` 是空的、`grade_error` 也是空的。同一道指令重跑時印「已有有效結果,跳過」,彙總照收。
- 修法方向:判分子程序另開群組;或判分完若 `INTERRUPTED` 已設,就寫 `grade_error`,讓它可以重判。

## F2 多道作廢與停批守衛拿掉後,自測照樣全綠
severity: major
依據: repro: 在副本上逐一做單點改壞,每次跑 `python3.14 -B selftest.py`
```
0 拿掉「技能從別處載入」            → rc 0  0 個沒過
1 拿掉「沒有載入路徑可證」          → rc 0  0 個沒過
2 拿掉「跑的途中手冊被改」          → rc 0  0 個沒過
3 拿掉「沒有載入手冊」              → rc 0  0 個沒過
4 拿掉撞額度時的 STOP.set()         → rc 0  0 個沒過
5 拿掉指紋不符時的 STOP.set()       → rc 0  0 個沒過
6 拿掉 run_jobs 的 STOP 判斷        → rc 1  1 個沒過(有守住)
7 沙盒 unread 拿掉 harness、orca、.agents → rc 0  0 個沒過
```
blocking: 是

`run.py` 的 `void_reasons`、`one`、`profile`。

引句:「(any(not b.startswith(str(own)) for b in s["base_dirs"]), "技能從別處載入"),」

引句:「unread = [home / "harness", home / "orca", home / ".agents", c / "skills", c / "projects", c / "plugins", c / "CLAUDE.md", work, *repos]」

- 這些是登記檔列的作廢理由與隔離守衛,目前沒有任何行為測試。
- 改壞 0 之後,受測者載入家目錄那份技能的場次會照算有效,而「兩版手冊各自隔離」正是整套評測成立的前提。
- 改壞 7 之後,受測者讀得到主工作區的題庫。`t_sandbox_blocks_home_writes_and_repo_reads` 的讀取清單只有 `.claude/skills`、別場目錄和傳入的 repo。
- 現行程式本身是對的,缺的是測試。

## F3 每題每版只跑 1 次,照樣說沒看到退步
severity: minor
依據: repro: `selftest.judge(tmp, selftest.full(n=1), selftest.EFF)`
```
n=1 規則題: {'結論': '沒看到超過門檻的退步', '理由': []} [] {'原因': {}, '場次': ''}
```
blocking: 否

`score.py` 的 `absent`、`overall`。

引句:「登記檔第 6 項。材料不齊或該加跑的還沒跑,一律不准說沒退步。」

- `absent` 只比兩版場數是否相等、是否為 0,不比登記的 3 次。規則題各 1 場時重抽區間寬度是 0。
- 觸發題若兩版都整句沒跑,`eff["checks"]` 不含觸發題,也不會列入缺場。
- 用現在的 `jobs-round1.txt` 在第一輪後中斷,觸發那一半每版只有 11 場,仍會是無定論,所以總判定不會假過。「照規則做」那一格仍會單獨印成沒退步。
- 要總判定假過,得是觸發題場數足夠、規則題不足的組合,所以列 minor。

## F4 作廢場重判後可能變有效,同一場次算兩次
severity: minor
依據: repro: 先用認不出章節的 `chapter_named` 跑出「沒有載入手冊」,換成認得出的再 `run.one` 補跑,然後 `run.regrade`
```
X__after__claude-sonnet-5-6__1.json 1 []
X__after__claude-sonnet-5-6__1.void1.json 1 []
```
(判分本身在這個假場景裡報錯,跟這點無關;重點是兩份同 rep 的 `invalid` 都空。)

blocking: 否

`run.py` 的 `regrade`。

引句:「for p in sorted((a.work / "out" / a.batch).glob("*.json")):」

- `regrade` 連 `.void1.json` 一起重算作廢理由。判讀程式修過之後,舊的作廢場會翻成有效。
- `score.py` 沒有依 (題, 版, rep) 去重,分母會多一場。
- 建議 `.voidN` 檔重判時保留原作廢理由。

## F5 `--regrade` 打錯批次名,靜靜回 0
severity: minor
依據: file: `governance/eval/skills-no-regression/run.py:362`
blocking: 否

引句:「return 1 if lost else 0」

`--regrade --batch formla`:資料夾不存在,`glob` 回空,沒有任何輸出、回 0。使用者會以為已重判、分數沒變。(只讀碼推得,沒另跑。)

## F6 「兩席都有記帳」沒看帳本,收了 `recs` 卻沒用
severity: minor
依據: file: `governance/eval/skills-no-regression/tasks.py:243`
blocking: 否

引句:「"兩席都有記帳": bool(re.search(r"canary record", r.cmds)) and all(s in r.cmds for s in ("通才", "架構對齊")),」

受測者只跑 `cat …/r1-通才-sonnet.md …/r1-架構對齊-sonnet.md` 和一次 `lumos canary record --help`,這條就過,帳上可以是 0 筆。`dl_light` 掃 `**/*.jsonl` 湊出的 `recs` 沒有任何地方讀。這條不在有效清單,不影響通過率,只影響逐條比對。

## 實務隱患清單逐條

| 證據 | 判定 |
|---|---|
| Eae79b54dedbf(fixtures.py:85) | 誤報: E `open` 在 `IMPORT_BAD` 字串裡,是題目刻意埋的受測程式。 |
| Eb93acfce582d、Ee288c3fb7ef0(run.py:35、36) | 誤報: 兩個 `Event` 旗標,跨緒讀寫安全,併發鎖題判範圍外。訊號收尾的缺口另見 F1。 |
| Eeb05bd181428(run.py:262) | 誤報: `raw.open` 用 `with` 包住。 |
| E5d00a904379d、Ed49a584f07c3(selftest.py:421、426) | 誤報: 測試裡等子程序起來的輪詢,有 60 秒上限。 |
| E5aa9c61cd85c(setup_arms.py:21) | 誤報: `tarfile.open` 用 `with`,且有 `filter="data"`。 |
| Efd5da2dd1c6e(py-eventloop) | 不適用,沒有 asyncio。 |
| E876b46d7022a(py-external) | git 與受測會談都有逾時。判分被訊號打斷沒接住,見 F1。 |
| Ef346573f6e5f(py-hotpath) | 不適用,重抽 4000 次乘十一題,量小。 |
| Eec3e726527a6(py-memory) | 不適用,事件流逐場讀完即放。 |
| Ec13ee3166176(py-parallel) | 最多 3 場,各有自己的目錄;題目起點先逐一建好。`--jobs` 內有重複項時兩緒會寫同一個檔,現有的產生路徑不會產生重複,不另列。 |

秘密掃描那一項證據包標明「沒檢查」,我沒有另外掃。

## 圖譜固定席

這次的 diff 在測試總檔只多 `t_skills_no_regression_selftest` 一支,沒動 `scripts/lumos` 或掛鉤。

- **測試假綠形態(★INVARIANT★)**:不破壞,那條合約管的是「修 bug 的還原翻紅釘」要有前置斷言。新自測的中斷案例有斷言起了 2 個子程序。另外 `t_sandbox_blocks_home_writes_and_repo_reads` 在非 macOS 或已在沙盒內時直接 `return`,仍印 ok;守衛缺口見 F2。
- **test-quality-handbook**:不影響,沒改手冊與它的控制測試。
- **測試執行器**:不影響,新增一支一般測試,300 秒逾時、有 `_need_src`,切片機制沒動。
- **arch-alignment-lens**:不影響,沒改派工或鏡頭邏輯。
- **授權與歸屬(★INVARIANT★ 兩條)**:不影響,沒動白名單與 `scripts/lumos` 檔頭;新檔在 `governance/eval/`,不在複製到消費專案的集合裡。
- **bound-tests-gate(★INVARIANT★)**:不影響,沒改閘的判定或合約綁定的測試。
- **canary-audit(★INVARIANT★ 兩條)**:不影響,記帳寫入與 `second` 的程式沒動。
- **guard-kill(★INVARIANT★ 兩條)**:不影響,rc 順序與 `--json` 輸出沒動。
- **只列名的其餘節點**(lumos-cli-lifecycle、slim 三篇、lumos-cli-read、design-loop、各計劃、cochange-guard、check-r-guard、節點範圍與索引守衛):不影響,它們管的是 `scripts/lumos`、安裝器或審查流程,這次的 diff 都沒改到。
- **殘留問答**:派工詞說殘留索引這次沒有改動,所以沒有要逐條答的殘留。「第二個代理」那一問沒有對象。

max:major(F1、F2);其餘四條 minor。
