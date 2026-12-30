severity: major

### 解除安裝的兩道防誤刪判斷拿掉後,測試照樣全綠

severity: major

blocking: 是

引句:「    if _trusted_private_dir(built, ".cache", "lumos", "build"):」

依據: repro: 複製 `scripts/`、`skills/` 到臨時目錄,把 `cmd_uninstall` 的兩道判斷同時改壞,再跑 `python3.14 scripts/test_lumos.py -k t_query_launch_install_cycle`

```
改壞後(grep -n):
45028:    if _entry_file().is_file():      # 原為 if _entry_main(_entry_file()) is not None:
45056:    if built.is_dir():               # 原為 if _trusted_private_dir(built, ".cache", "lumos", "build"):

跑測試:
rc=0
  ✓ S14 沒有啟動檔的原檔:指到原檔
  ✓ S14 原檔一個位元組都沒變
30 passed, 0 failed
```

- **位置**:`scripts/lumos` 的 `cmd_uninstall`;測試在 `scripts/lumos_tests/test_query_launch.py` 的 `t_query_launch_install_cycle`。
- **第一道改壞會出什麼事**:`~/.cache/lumos` 是指到別處的捷徑時,`lumos uninstall` 會 `rmtree` 掉捷徑那頭的 `build/`。
- **第二道改壞會出什麼事**:使用者自己放在 `~/.local/share/lumos/entry.py`、沒有標記行的檔會被刪掉。
- **為什麼抓不到**:解除安裝的幾個案例裡,沒有一個把 `.cache/lumos` 做成捷徑,也沒有一個在入口檔位置放使用者自己的檔。「別人的檔」那格放的是 `~/.local/bin/lumos`,不是入口檔。
- **現行程式**:兩道判斷本身是對的,缺的是測試。
- **作者清單**:`mq.py` 有「解除安裝不刪入口」「解除安裝不刪編好的」,沒有「刪之前不查」這兩種。
- **建議**:`t_query_launch_install_cycle` 補兩格,各斷言那個檔或資料夾在解除安裝後還在。

### umask 002 的機器上,安裝自己建出 0775 的 `~/.local`,接著自己判它不可信,永遠不會加速

severity: minor

blocking: 否

引句:「    if not _mkdir_trusted_under_home(".local", "share", "lumos"):」

依據: repro: 臨時 HOME(原本沒有 `~/.local`),`umask 002` 後用 `env -i HOME=<臨時> python3.14 <複本>/scripts/lumos install`

```
rc=0
⚠ …/h/.local/share/lumos 或它的上層別人能寫、或是捷徑,不把入口檔放那裡:lumos 照常能用,只是查詢不會變快
drwxrwxr-x  h/.local
drwxrwxr-x  h/.local/bin
h/.local/bin/lumos -> …/src/scripts/lumos
```

- **原因**:`cmd_install` 開頭的 `bindir.mkdir(parents=True, …)` 照 umask 建出 0775 的 `~/.local`,後面的可信檢查就擋掉它。
- **影響**:輸出與行為仍然正確,但沒有加速。計劃只寫 Windows 與 3.14 以下不加速,警告講「別人能寫」,使用者不會想到是安裝自己建的。
- **同類前例**:`_mkdir_private_layer` 的註解寫著這類問題以前修過(umask 002 建出 0775,馬上被自己的檢查判不可信)。
- **測試看不到**:`_QlCli` 固定用 umask 022,另一格只試 077。
- **同族(讀程式推得,未實跑)**:`~/.cache` 本來就是 0775 時,`trusted_box` 會回 `None`,安靜地永遠不快取。

### 放入口檔的資料夾唯讀時,`lumos uninstall` 丟追蹤、只解除一半

severity: minor

blocking: 否

引句:「        _entry_file().unlink()」

依據: repro: 臨時 HOME 安裝後 `chmod 500 <HOME>/.local/share/lumos`,再跑 `uninstall`

```
  File ".../pathlib/__init__.py", line 1042, in unlink
    os.unlink(self)
PermissionError: [Errno 13] Permission denied: '…/h2/.local/share/lumos/entry.py'
rc=1
(之後 h2/.claude/skills 裡的技能都還在;h2/.local/bin 已空)
```

- **結果**:捷徑已經刪掉,技能與編好的那份沒刪。
- **對照**:同一支函式後面刪 `build/` 時,刪不掉只提醒。這裡接住 `OSError`、印一句提醒就能走完。

### 查過、沒發現問題的部分

- **用真的主程式比輸出**:`search hello` 在無旗標、`-I`、`-S`、`-P`、`-O`、`-W error`、`-B`、`-bb`、`-X dev` 下,跑原檔、第一次走入口、第二次走入口三者相同。
- **管道與關閉的標準輸出**:`--help | head -1` 與 `--help >&-`,原檔與入口的離開碼相同。
- **奇怪參數**:非 UTF-8 參數、空字串、`--top=`,兩邊印出的內容看起來一致(只看了前幾行,沒逐字比)。
- **目前目錄已刪掉**:兩邊都丟同一種 `FileNotFoundError`,只比了追蹤末三行。
- **HOME**:設成空字串時照常跑。設成相對路徑且該目錄存在時,快取會建在目前目錄底下,情境太刻意,不列發現。
- **併發與快取內容(讀程式)**:`_find`、`_save` 的競態最壞是沒存到、或改跑原檔,不影響結果。
- **量測腳本**:沒看到問題。

### 證據包

- **檔案 handle**:誤報: Efc62553a2758, E35805813d576, Ecf3266f0d298, Ed10063f2b906, E062413a3e973, E5eb564a6d5e0, Eb06dd8b772a0, Ee1438cfa5832, E947743d7be88, E3f1fe013e749, Ebe251458d4af, Eb543a3921042 理由:讀檔都在 `with` 裡;`_save` 的 `os.open` 馬上交給 `with open(fd)` 收掉。掛鉤那六處我只開了 `check-graph-sync.py` 一支,其餘依測試要求的「六份逐字相同」推定。
- **棧別題**:Efd5da2dd1c6e、E876b46d7022a、Ec13ee3166176(事件迴圈、外呼、平行)不適用,同意表態。Eec3e726527a6(記憶體):編好的那份有 64 MB 上限;原檔沒有上限,但它就是主程式本身。Ef346573f6e5f(熱路徑):沒有反證。

### 固定席筆記

- **`lumos-cli-lifecycle`(重新注入只改 sentinel 之間)**:這次沒碰注入程式,不影響。安裝與解除安裝的改動見上面三條。
- **`lumos-cli-read`(search 預設排除 superseded)**:快取跑的是同一份原始碼,不影響。
- **`測試假綠形態`**:新測試多數有前置斷言;解除安裝那兩道守衛沒有走到被擋的分支,即第一條。
- **`bound-tests-gate`、`design-loop`**:沒改相關判斷,檢查也不經入口,不影響。
- **`測試共用主程式`、`測試執行器`**:`_build` 改叫 `compiled`,警告照樣丟 `RuntimeError`,只有訊息少了「測試」兩字,不影響。
- **`codex-harness` 與只列名的節點**:掛鉤只多了認入口檔這一步;只列名的那些我沒有逐篇讀。

### 我執行時的兩件偏差

- **動到真的家目錄一次**:測「HOME 沒設」時用了 `env -u HOME` 跑入口,Python 退回真的家目錄,建出 `/Users/enzo/.cache/lumos/build/`,裡面一份約 10 MB 的快取。這違反了「不准在真的家目錄跑入口檔」。我核對建立時間是這次指令產生的之後,已整個刪掉;沒有動到安裝的捷徑。
- **負載超過 60 仍開跑**:第二次跑 `t_query_launch_install_cycle` 時 `uptime` 是 266,我沒有等。該次 30 條全過、耗時 27 秒。

臨時目錄已刪。我第一次跑測試留下的 `gctl-run-neuw_e5s` 現場也刪了。repo 沒有改動。
