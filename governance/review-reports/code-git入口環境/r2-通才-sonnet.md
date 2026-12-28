severity: minor

### 1. 開場記憶清掃在防護載不進來時一聲不吭,事件帳還記成正常

severity: minor

blocking: 否

引句:「def _run():                                 # 防護設不上就不清掃;照樣走下面的事件紀錄(同 check-graph-sync.py),查得出這支有跑到」

依據: repro: 把 `memory-sweep.py` 單獨複製到沒有 `_hookshared.py` 的資料夾,給一個只有一條 `verify:` 的記憶目錄:`echo '{}' | HOME=<臨時目錄> python3.14 solo/memory-sweep.py --dir <mem> --budget 20; echo rc=$?`

```
== 6ee44bb14 沒有共用模組
rc=0                      (沒有任何輸出)
== 同目錄多放 _hookshared.py
記憶過期清掃(唯讀,沒有改任何檔):
  ? a.md 這條驗不了(…):檔案在
跑了 1 條檢查。
== 改動前 ce132715d、沒有共用模組
記憶過期清掃(唯讀,沒有改任何檔):
  ? a.md 這條驗不了(…):檔案在
跑了 1 條檢查。
```

`scripts/hooks/claude/memory-sweep.py` 的進入點在 `from _hookshared import …` 失敗時,把整支清掃換成 `return 0`:
- 畫面上沒有任何字,使用者分不出是「沒有過期的記憶」還是「根本沒查」。
- `_hookevent.guard` 看到正常回傳就記 `ok`(我讀了 `guard` 的程式),`lumos enforcement` 會顯示這支健康地跑過。
- 改動前這支不需要 `_hookshared.py` 就能清掃;同一支檔的看門函式也寫著「開場一定有一句出聲」。

觸發條件是部分安裝或舊安裝(少了 `_hookshared.py`,或它匯入時出錯),所以列 minor。建議在這個分支印一句「這次沒清掃:防護設不上」,並用 `mark` 記成非 `ok` 的種類。

歸因:有證據的原有漏查。修前 5458bd4d7 是 `sys.exit(0)`,跑同一案例同樣 rc=0、無輸出;這次修補只補了事件紀錄,沒補出聲。查證命令是 `git show 5458bd4d7:scripts/hooks/claude/memory-sweep.py` 與 `git show ce132715d:…` 各存成單獨一支檔,再跑上面那一行。

## 三問

**① 原問題的修復有什麼行為證據**
- `python3.14 scripts/test_lumos.py -k t_git_entry_env`:第一次是 163 passed、2 failed。那兩支紅是因為我的稀疏取出沒有帶 `docs/`、`configs/`。
- 補取出後單跑 `-k t_git_entry_env_source_guard` 得 45 passed、0 failed;`-k t_git_entry_env_exceptions` 得 27 passed、0 failed。
- 「重演合併前先問自訂合併程式」我只看到靜態守衛(第 ⑨ 條)與程式本身,沒有另外做行為重現。
- 我沒有逐道拿掉防護確認測試會紅。

**② 修補處的正常、錯誤與相鄰路徑**

我抽查的部分成立,方法是在臨時專案載入主程式,拿 `_lens_git` 的輸出對照使用者環境直接打 git,結果全部相同:

| 情境 | 比了什麼 |
|---|---|
| 只動過檔案時間、內容改過、執行權限、符號連結換目標 | `diff --name-only`、`--name-status HEAD`、`--raw HEAD` |
| 子模組裡有未提交改動、split index | 同上三種 |
| 合併衝突中、掛鉤用的暫時索引、從子目錄跑 | `--name-only`、`--name-status`(子目錄只比 `--name-only`) |

- 凍結計劃的新寫法:對 `b`、`d/e`、新的深層路徑、可執行檔四例,建出的目錄物件跟「`read-tree` + `update-index` + `write-tree`」的舊寫法相同。
- 錯誤路徑:問題只有上面第 1 條。
- 自訂合併程式的使用者:留痕紅燈訊息會退成「分不出是自己改的還是主線帶來的」,訊息有講明原因,擋不擋的判定不變。我是讀程式判斷的,沒有實跑。

**③ 同一案例修前修後**

見第 1 條:改動前會清掃並印報告;修前與修後都靜默,差別只在修後多記一筆事件。

## 固定席與 pitfalls

- 固定席:派工詞說鏡頭計算超時,沒有附節點,無可逐條判定。
- pitfalls 風險型樣(開索引鎖檔有沒有關):用的是 `with open(..., "x"): pass`,會關,不成立。其餘風格提醒沒有逐條看。
- 沒看的部分:筆記那一包(`r2-pack-notes.patch`),以及作者聲明不防的內容過濾器與抓遠端兩類。我沒有另外找到可報的「仍會執行對方指令」路徑,但也沒有做完整的資安面掃描。

臨時目錄裡我的副本 `r`,以及我兩次跑測試留下的 `gctl-run-*` 現場都已刪除。
