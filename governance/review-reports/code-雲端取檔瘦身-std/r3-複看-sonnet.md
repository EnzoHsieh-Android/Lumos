severity: minor
審的材料是 r3-snapshot.patch

## F1 看語法樹的守衛還漏三種讀舊版內容的寫法
severity: minor
blocking: 否
引句:「看語法樹:跨行、先組好的指令清單、包成區域函式、模組常數都認得;拼成一整串的 shell 指令認不得。」
依據: repro: 在 repo 根只取出 `_real_root_git_shows`,餵三個樣本(每個都先寫 `r = Path(GRAPHCTL).resolve().parent.parent`)

```
python3.14 -c 'import ast
t=ast.parse(open("scripts/lumos_tests/test_038_dispatch_lens.py").read())
ns={}
exec(compile(ast.Module([n for n in t.body if getattr(n,"name","")=="_real_root_git_shows"],[]),"g","exec"),ns)
R="r = Path(GRAPHCTL).resolve().parent.parent"
for k,b in [("alias","s = str(r)\n    run([\"git\",\"-C\",s,\"show\",\"HEAD:a\"])"),("subdir","d = r / \"docs\"\n    run([\"git\",\"-C\",str(d),\"show\",\"HEAD:a\"])"),("cat-file -p","run([\"git\",\"-C\",str(r),\"cat-file\",\"-p\",\"HEAD:a\"])")]:
    print(k, ns["_real_root_git_shows"](f"def t_x():\n    {R}\n    {b}\n"))'

alias []
subdir []
cat-file -p []
```

- **漏掉的寫法**:
  - 根先轉存別名(`s = str(r)`)。
  - 用根底下的子目錄當 `-C`。
  - `cat-file -p` 讀 blob。
- **後果**:新測試這樣寫,守衛不會紅;雲端內容抓不到時,可能又走回安靜略過。
- **退步的部分**:子目錄這一種,舊版逐行比對的守衛抓得到(我從材料的刪除行還原舊函式跑過,回 `[('t_x', 3)]`),新版抓不到。
- **現況**:我沒看到現有測試用這三種寫法繞過,所以只列 minor。
- **建議**:
  - 右邊是已知根名字的 `str(x)`、`x`、`x / "…"` 也記進 known。
  - 觸發字加上「`cat-file` 搭 `-p`」。
  - 或在說明文字裡把這幾種列為認不得。

## F2 ci.yml 說只有舊版本的內容才連網抓,目前版本的證據其實也是
severity: minor
blocking: 否
引句:「工作之間不共用機器:每個工作各自 checkout(全部提交;shards 的舊版本檔案內容用到才連網抓)」
依據: file: `.github/workflows/ci.yml:13`(同檔 `fetch-depth: 0` 那行的註解寫法相同);actions/checkout v4 的 `src/git-source-provider.ts:168-169`,給了 sparse-checkout 就設 `filter = 'blob:none'`
依據: repro: 暫存小 repo 用 `git clone --no-checkout --filter=blob:none`,套同一份稀疏清單後 checkout,再跑 `rev-list --objects --missing=print HEAD`

```
?1a3d76a550c25f0b0504419bbb114e140b256c28      (缺的物件)
1a3d76a550c25f0b0504419bbb114e140b256c28       (HEAD:governance/review-reports/loop/r1.md)
```

- **問題**:缺的正是 HEAD 目前版本的證據檔,不只舊版本。
- **失敗場景**:有人照這句以為讀 HEAD 的證據(例如 `git show HEAD:…`、`git grep HEAD`)不用網路,實際上會連網,抓不到就失敗。
- **建議**:改成「沒取出的證據與舊版本的檔案內容,用到才連網抓」。test_081 說明裡那句講的就是舊版本,不用改。

## 查過、沒列發現的部分
以下都在瘦的複本做,改過的檔已用 `git checkout --` 還原,`git status` 乾淨,沒跑 sparse-checkout。

**五支搬了執行位置的測試**:原樣在瘦的複本是綠的,把被測行為改壞後都會紅,沒看到斷言變鬆或恆真。

| 改壞方式 | 結果 |
|---|---|
| 審查帳多讀一次 | test_073 四條紅 |
| 配套缺檔不擋 | test_080 紅;test_quality 七支裡六條失敗 |
| 配套載入錯誤直接往外丟 | test_quality 七支共八條失敗 |
| 複製出去的 lumos 不照 `LUMOS_HOME` 找型錄 | test_090 兩條紅 |
| 測試執行器外也認 `LUMOS_KT_CATALOG` | test_090 兩條紅 |

- 把 test_073、test_080 換回基準版(沒指定執行位置)確實會紅。帳的讀取次數從 1 變 3,跟筆記寫的「多算兩次」相符。

**同族還有沒有漏**
- 我挑了 87 支測試(會複製 lumos,或在行程內呼叫 `main()`),逐支在瘦的複本跑。
- 同時在複本的 `scripts/lumos` 暫時加記錄,只要補取關卡對複本根做了擋下或補取就記一筆。
- 87 支都沒有觸發;換回基準版 test_080 的對照組有記到,表示記錄有效。
- 三支超過 180 秒上限,關掉上限重跑全綠。
- 限制:候選是用字樣比對挑的,不是全部測試;用已提交版本的 lumos 跑的子程序,記錄抓不到。

**架構對齊**:`cwd=self.root` 沿用同檔 `run_cli` 的做法;`_rf_count_ledger_reads` 拿掉的 `cwd` 參數沒有其他呼叫端;沒看到死碼。

**筆記新增的那行 PITFALL**:「五支同因」與程式行為相符。它綁的兩支測試只有在瘦的工作區或雲端全套才會因這個坑翻紅。

**清理**:我建的暫存目錄與一個測試留下的 `gctl-run` 現場都刪了,瘦的複本保留。

總結:最高等級 minor,blocking 0 條(F1、F2 都不擋)。
