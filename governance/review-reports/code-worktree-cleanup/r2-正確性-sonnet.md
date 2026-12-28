severity: major

### F1 舊 git 加掛鉤環境清別的 repo 殘骸時,退路那次解鎖有沒有拿掉 GIT_DIR,沒有任何測試守著
severity: major
blocking: 否(現行程式行為正確,缺的是測試)
歸因:有證據的修補回歸(退路與 `unset` 都是這次新增)
引句:「        _lens_git(where, "worktree", "unlock", path, unset=unset)」
依據: repro: 在複本把 `_isolated_worktree_unregister` 裡 unlock 那行的 `unset=unset` 拿掉(M1),跑三支測試;再用真 git 2.17.1 帶 `GIT_DIR` 清另一個 repo 的自家殘骸
```
M1 t_wtclean_sweep_asks_the_right_repo: 7 passed, 0 failed
M1 t_wtclean_vanished_leftovers: 2 passed, 0 failed
M1 t_wtclean_old_git_still_works: 11 passed, 0 failed
(M2 第二次 remove 不傳 unset、M3 forget 裡呼叫 unregister 不傳 unset:三支同樣全綠)

git 2.17.1:
orig other repo registrations: {} dir exists: False
M1 other repo registrations: {'wt': 'lumos-temp 1798413431 (temporary; safe to delete with: git worktree remove -f -f)'} dir exists: False
```
- **缺口:**`t_wtclean_sweep_asks_the_right_repo` 只用新 git 走掛鉤情境,新 git 第一次 `remove -f -f` 就成功,走不到退路。兩支舊 git 測試則不帶 `GIT_DIR`。
- **改壞的後果:**(甲)與(乙)交會處(2.17 到 2.19 加掛鉤)會在別的 repo 留下一筆上鎖的登記,而資料夾已經刪掉。
- **影響範圍:**照程式讀,那個 repo 下次開收暫存樹且超過一天時,`_isolated_worktree_forget` 會收掉它。這一段我沒有實跑。
- **補法:**在掛鉤情境那一例外面套上 `_wtc_path_first(舊 git 假程式)`。

### F2 「開樹開到一半」的翻譯只收了中文,德、法、西、日以外多種語系的殘骸仍不收
severity: minor
blocking: 否
歸因:有證據的原有漏查(修前只認 `initializing`,這次補得不完整)
引句:「_GIT_WT_INIT_LOCKS = ("initializing", "正在初始化", "初始化")」
依據: repro: `curl https://raw.githubusercontent.com/git/git/v2.45.0/po/<語系>.po`,取 `msgid "initializing"` 的下一行
```
de: "initialisiere"   fr: "initialisation"   es: "inicializando"   ca: "s'està inicialitzant"
sv: "initierar"       pl: "inicjowanie"      pt_PT: "iniciando"    vi: "khởi tạo"
id: "menginisialisasi" tr: "ilklendiriliyor" bg: "инициализация"   uk: "ініціалізація"
zh_CN: "初始化"        zh_TW: "正在初始化"
```
- **觸發:**舊版 lumos(開樹時不帶理由)在這些語系下被強殺,留下的鎖是譯文。
- **結果:**清殘骸把它當成使用者上的鎖,暫存資料夾與登記一直留著。偏保守,不會誤刪。
- ja 那一檔我沒抓,標題裡的「日」不算證據;上表列出的十二種非中文語系才是實查結果。

### F3 守衛拿掉「第一個字要是 git」之後,一般的字串清單會被判成 git 指令
severity: minor
blocking: 否
歸因:有證據的修補回歸
引句:「子指令看不出來時,整串有 git 才算。」
依據: repro: 載入 `_wtc_scan_py` 餵一般程式
```
'WT_WORDS = ("worktree", "branch")'      [(1, 'git worktree branch')]
'x = {"a": ["worktree", "path"]}'        [(1, 'git worktree path')]
'TYPES = ("maintenance", "feature")'     [(1, 'git maintenance')]
'JAVA_GC = ["gc", "heap"]'               [(1, 'git gc')]
'LANES = ["worktree", "tree"]'           [(1, 'git worktree tree')]
```
- **現況:**整個 repo 目前掃過是綠的。
- **後果:**以後有人寫 `("maintenance", …)` 之類的類型清單,`t_wtclean_guard_repo_is_clean` 會紅,訊息叫人改走 `_isolated_worktree`,跟他寫的東西無關。
- 函式呼叫那一支(`d.pop("gc", None)`、`s.startswith("maintenance")`)也會誤判,那段呼叫邏輯這次沒改,與這次修補無關。

### F4 shell 裡執行檔放變數的 gc 仍抓不到
severity: minor
blocking: 否
歸因:有證據的原有漏查
引句:「_WTC_TEXT = _wtc_re.compile(r"""\bworktree\s+prune\b|\bgit(?:」
依據: repro: `_wtc_scan_text('"$GIT" -C "$r" gc\n')`
```
'"$GIT" -C "$r" gc\n' []
'x=$(which git)\n"$GIT" worktree prune\n' [(2, 'worktree prune')]
```
`worktree prune` 抓得到,`gc` 與 `maintenance` 要有字面 `git` 才抓。

### 逐題:(甲)到(丁)

實跑的單支測試(在 4db82cda 的複本):

| 測試 | 結果 |
|---|---|
| `t_wtclean_old_git_still_works` | 11 過 0 敗 |
| `t_wtclean_vanished_leftovers` | 2 過 0 敗 |
| `t_wtclean_sweep_asks_the_right_repo` | 7 過 0 敗 |
| `t_wtclean_guard_repo_is_clean` | 2 過 0 敗 |
| `t_wtclean_guard_cases` | 7 過 0 敗 |

**(甲)修好了。**
- 上面的 sweep 測試涵蓋:掛鉤裡別的 repo 的使用者鎖不動、自家殘骸收掉、repo 不在原位不動、鎖讀不到不動。
- 另外自寫腳本在 git 2.54 與真 2.17.1 都輸出 `sweep other repo under GIT_DIR: {} False`。
- **行為改變:**登記已經沒了、`wt/.git` 還在的孤兒資料夾,修前會刪,現在保留(`registration already gone -> dir kept: True`)。這落在已寫明的「判不出就留著」,不另列。

**(乙)修好了(2.17.1 到 2.19 以真 2.17.1 驗;更早的版本只有假 git 測試)。**
- 真 2.17.1 上,正常收、樹裡 `.git` 被刪、整個 `wt` 被刪三種情況,跑完登記都是 `{}`。
- 只清殘骸加 `forget`:自家那筆收掉,使用者上鎖且資料夾不在的那筆原樣(`after forget: {'user': ''}`)。
- 解鎖後移除又失敗時:`drop` 會再刪資料夾並呼叫 `forget`,路徑等於自己那一棵就再移除一次。
- 2.17 以前會留下沒上鎖的登記,屬已知限制。

**(丙)列出的寫法大致修好了。**
- 考題與全 repo 掃描都綠,前置檢查確認掃到安裝腳本與精簡版。
- 剩下 F4 的 shell 變數寫法。
- 代價是 F3 的誤判。

**(丁)修好了中文與英文。**三個字各有一例且通過,其他語系見 F2。

### 修補鏡頭其他核對
- **收尾改走 `_lens_git`:**移除不設逾時(`timeout=None`),與原本一致。`rev-parse`、`lock`、`unlock` 有 20 秒上限,逾時回 None,呼叫端當成做不到。
- **`unset` 空集合:**`_lens_git` 不覆寫 env,行為與原本相同。
- **`_git_foreign_env` 查不到變數清單:**`foreign` 為空,問到目前的 repo,查不到那棵樹,結果是保留而不是刪。這一點是讀程式判斷。
- **reference.md 的救援步驟:**讀過,沒有發現要報的問題。

### 固定席筆記
- **guard-kill**(rc 優先序、`--json` 單行):不會破壞。這次只動收樹的 git 呼叫,輸出照舊被擷取,不進 stdout。
- **lumos-cli-read、lumos-cli-lifecycle、design-loop、bound-tests-gate**:不會破壞,search、re-inject、處置閘、合約測試判定的程式都不在修補裡。
- **測試假綠形態**:新測試有前置斷言;現場走不到被測分支的缺口就是 F1。
- **測試執行器、pitfalls-code-loop 與其餘只列名的節點**:修補沒有碰到它們描述的行為;只列名的那些我沒有逐篇開來讀。

### 證據包
`Ef699fedc6d8b`(讀鎖那段的併發提示)依共用規則屬範圍外,不列發現。

我的臨時目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/正確性-sonnet` 已刪;沒有改被審的 repo。
