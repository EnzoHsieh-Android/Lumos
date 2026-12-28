severity: minor

兩條都是 minor，都在 `_git_diff_env`，而且上一輪版本就已經如此。大索引記憶體、二次方工作、暫存資料夾持續累積這三項，沒找到要報的問題。

### 1. 有截止時間的呼叫沒把新加的「查索引位置」算進預算

severity: minor

blocking: 否

引句:「r = _lens_git(repo_root, "rev-parse", "--git-path", "index", binary=True, env=env, unset=tuple(k for k in os.environ if k not in base))」

依據: repro: 在 PATH 前面放一支遇到 `--git-path index` 就睡 5 秒的假 git，再呼叫 `_lens_git_dl(p, "diff", "--no-ext-diff", "--name-only", "HEAD", deadline=time.monotonic()+1)`

```
lumos_old deadline=1s elapsed 5.3 result 0
lumos deadline=1s elapsed 5.08 result 0
```

- **哪裡**:`scripts/lumos` 的 `_lens_git` → `_git_diff_env`。
- **壞在哪**:`_lens_git_dl` 先把剩餘秒數算成 `timeout`。`_lens_git` 接著呼叫 `_git_diff_env`，裡面的 `rev-parse` 用預設的 20 秒，跟呼叫端給的 `timeout` 無關。之後那次 diff 仍拿原本的整段 `timeout`。
- **後果**:截止時間只剩 1 秒的呼叫，最壞多跑約 20 秒加複製索引的時間，回傳仍是成功。要 git 很慢（網路磁碟、機器過載）才會發生；正常機器上 `rev-parse` 只要毫秒級。
- **改法**:把剩餘時間傳進 `_git_diff_env`，並在查完之後重算 diff 的 `timeout`。

歸因：有證據的原有漏查。上面兩行分別是 `git show 5458bd4d:scripts/lumos`（修前）與 `6ee44bb1`（修後）的結果。

### 2. 索引複製失敗時，結果悄悄變樣，而且每呼叫一次多留一個半成品資料夾

severity: minor

blocking: 否

引句:「shutil.copy2(src, os.path.join(box, "index"))」

依據: repro: 把 `shutil.copy2` 換成「寫 100 位元組後丟 ENOSPC」，對一支只動過時間、內容沒變的檔連問三次差異

```
lumos_old ['d0/f0\n', 'd0/f0\n', 'd0/f0\n'] boxes 3
lumos ['d0/f0\n', 'd0/f0\n', 'd0/f0\n'] boxes 3
```

同一個 repo 在複製正常時，結果是 `''`。

- **哪裡**:`_git_diff_env` 的 `except (OSError, ValueError): return env`。
- **結果變樣**:退回的環境裡 `diff.autoRefreshIndex` 是關的，所以只動過時間的檔被當成有改。沒有任何提示，跟「自己專案的結果要跟改前一樣」不符。方向是多列檔案，不是漏列。
- **資料夾累積**:失敗時 `box` 已經建好，但沒寫進 `_GIT_DIFF_IDX`。下一次呼叫又開一個新的，並再掃一次暫存區。半成品要到行程結束才清；暫存區快滿時，這些半成品會再吃掉剩餘空間。
- **改法**:失敗時當場刪掉 `box`、印一行「沒能重看檔案時間」，同一個行程不必重試。

歸因：有證據的原有漏查。修前、修後輸出相同，見上。

### 量過但不報的項目

- **每次比差異都重讀內容**:5000 支檔、共 200MB、時間全部改過。Lumos 的 diff 每次約 0.33 秒，`status` 約 0.8 秒。直接打 git 第一次 1.21 秒，寫回索引後 0.09 秒。這個代價寫在函式說明裡，這個量級吃不掉任何時間預算。
- **暫存區掃描**:本機系統暫存區有 34,375 項，列一遍 0.025 秒。
- **被強制停掉的殘留**:SIGKILL，以及一般模式下的 SIGTERM／SIGHUP，會留下一份索引大小的資料夾。超過一天後，在下次開複本時掃掉。函式說明已寫明。
- **凍結計劃**:修後不再建暫存索引資料夾，逐層讀目錄的工作量與目錄大小成正比。

### 圖譜固定席與 pitfalls

- **固定席**:派工詞沒附節點（鏡頭計算超時），沒有可逐條判的項目。
- **pitfalls 唯一的風險型樣**（開檔有沒有關）:`index.lock` 用 `with open(..., "x")` 開，有關，不成立。

### 三問

1. **原問題的修復有什麼行為證據？**
   - 本席範圍內，只實跑確認到「正常結束後暫存夾是空的」：實驗用的 TMPDIR 跑完後 `ls | wc -l` 為 0。
   - 過期掃除、工作樹模式 SIGTERM 清除、fork 子行程不刪母行程的複本，我讀到 `scripts/lumos_tests/test_git_entry_env.py` 裡有對應考題。
   - 我跑 `python3.14 scripts/test_lumos.py -k t_git_entry_env_index_copy` 時排在別席後面，被我設的 100 秒上限停掉，沒有跑到。這三項行為回答**未判定**。
2. **修補處的正常、錯誤與相鄰路徑還成立嗎？**
   - 正常路徑：成立。上面的量測裡，`diff HEAD` 三次都回空，`status` 兩次都回空。
   - 錯誤路徑：複製失敗、查詢過慢這兩條有上述兩個問題。
   - 其他相鄰呼叫端沒有逐一實跑，未判定。
3. **同一案例修前、修後各是什麼結果？** 兩條發現在 `5458bd4d` 與 `6ee44bb1` 上結果相同。

實驗用的程式副本與實驗資料夾（`/tmp/lumos-seat-work/code-git入口環境/資源-sonnet/r`）已刪除，被審的工作樹沒有改動。
