severity: minor

## F1 手冊說重跑安裝「會講原因」,但快取資料夾不可信時安裝只印成功
severity: minor
blocking: 否
引句:「它會講原因;家目錄或 `~/.cache` 是別人能寫的也不會用。」
依據: repro: 臨時 HOME 裡把 `.cache` 做成捷徑,載入主程式後呼叫 `_install_entry(原檔, $HOME/.local/bin/lumos)`(`lumos install` 換入口用的那支),再跑 `lumos --help`,最後 `ls -A` 捷徑指到的資料夾
```
✓ 查詢入口: …/h2/.local/bin/lumos → …/h2/.local/share/lumos/entry.py(只讀不寫的查詢用編好的主程式,其他指令直接跑 …/scripts/lumos)
rc 0
help rc 0
(ls -A 沒有任何輸出 = 沒有建任何快取)
```
位置:`skills/lumos-project-notes/commands/07-安裝維運.md:10`、`scripts/lumos` 的 `_install_entry`。

- **輸入**:`~/.cache`(或 `~/.cache/lumos`)是捷徑,或群組可寫。
- **結果**:`_install_entry` 只檢查 `~/.local/share/lumos` 和 `python3` 版本,不檢查快取那幾層。安裝印成功,查詢照樣每次重編。
- **代價**:使用者照「查東西為什麼沒有變快」那一列做完,拿不到任何原因。`Systems/查詢啟動檔` 的 PITFALL 把「快取資料夾別人能寫」列為觸發情形,指的修法就是這一列。
- **修法**:安裝時順手叫一次啟動檔的 `trusted_box(".cache","lumos","build")`,回 None 就講原因;或把手冊那句改成只有 Python 版本與入口資料夾會講。

## F2 主程式一旦有編譯警告,清單上的查詢每次編兩次,比沒這功能還慢
severity: minor
blocking: 否
引句:「raise RuntimeError("編譯時有警告,共用的話看不到那些警告")」
依據: repro: `python3.14 -I -B -c '<載入 shared_build.py 後呼叫 compiled(b"x = 1 is 1\n","m")>'`
```
RuntimeError 編譯時有警告,共用的話看不到那些警告
```
位置:`scripts/shared_build.py:56`、`scripts/query_launch.py:195`。

- **走法**:`prepare` 先編一次(約 1 秒),`compiled` 丟 `RuntimeError`。入口接住後 `execv` 原檔,Python 再編一次。沒有東西存下來,下次照舊。
- **何時發生**:目前的主程式沒有警告。升級 Python 或改主程式帶進一個 SyntaxWarning 才會發生。
- **代價**:清單上的查詢從省 1 秒變成多花約 1 秒。輸出跟直接跑原檔一樣,所以沒人會發現。測試執行器遇到同樣情形會印「不共用主程式」,這裡是安靜的。

我只重現了丟例外這一步。「編兩次」是照程式路徑推的,沒有計時。

## 證據包判讀
- 誤報: Efc62553a2758, E35805813d576, Ecf3266f0d298, Ed10063f2b906, E062413a3e973, E5eb564a6d5e0, Eb06dd8b772a0, Ee1438cfa5832, E947743d7be88, E3f1fe013e749, Ebe251458d4af, Eb543a3921042 理由:開檔都在 `with` 裡。`_save` 的 `os.open` 回來的描述元下一行就交給 `with open(fd)`。
- 誤報: Efd5da2dd1c6e, E876b46d7022a, Ec13ee3166176 理由:沒有非同步碼,也沒有外呼。多個查詢同時寫快取,是靠暫存檔加 `os.replace` 換上去。
- Ef346573f6e5f(熱路徑):`_find` 最多比 3 份,看不出隱患。
- Eec3e726527a6(記憶體):編好的那份讀之前有 64 MB 上限。主程式整份讀入,跟 Python 直接執行它一樣。表態記錄的 tension 說法與程式相符。

## 固定席筆記
- **lumos-cli-lifecycle**(re-inject 合約):不影響。這次沒動 `CLAUDE.md` 的注入碼。
- **lumos-cli-read**(search 預設排除 superseded):不影響。查詢跑的是同一份主程式編出來的程式碼。
- **測試假綠形態**:新測試多數帶「★前置★」斷言。我沒有逐支做還原翻紅。
- **bound-tests-gate、design-loop**(合約):不影響。這些指令不在 `LISTED`,一律跑原檔。
- **codex-harness**:六支掛鉤的新找法一致。`~/.codex` 裡若還是舊掛鉤,會叫入口檔;它們不叫清單上的查詢,所以仍走原檔。
- **測試共用主程式、測試執行器**:`compiled` 抽出後,`_build` 的行為相同,只有警告訊息文字改了。
- **只列名的其餘節點**:我沒有逐篇打開。

## 查過什麼
**刪掉或換掉的行,原本守的東西都還在:**
- 掛鉤的 `return str(p)` 與 `except OSError`:非入口檔照舊回原路徑。新增擋空檔;入口檔指到的原檔再過一次同一套擁有者與權限檢查。
- `cmd_install` 的「已安裝」判斷:多認一種「指到入口檔,且入口的 MAIN 是本支」。別人的捷徑或一般檔照舊要 `--force`。
- `return 0` 改成 `return _entry_rc`:`merge-failed` 仍回 2。
- `_write_bytes_atomic`:沒給 `mode` 的呼叫端照舊沿用舊檔權限。

**依賴「`~/.local/bin/lumos` 是指到原檔的捷徑」的地方:**
- 掛鉤與 `t_impact_hook_find_lumos_real` 已跟著改。
- `spec-freeze` 的比對先載入來源裡的掛鉤,會拿到原檔。
- `cmd_uninstall` 仍只刪捷徑。
- `slim/install.py` 覆寫前先 `unlink`,不會寫穿到入口檔;`slim/uninstall.py` 比內容雜湊,不受影響。
- git 掛鉤叫的是 repo 裡的原檔。

**小實驗:** 入口與原檔在這幾種情形下輸出末段與離開碼相同:接 `head`、管線提早關閉、關掉 stdout 或 stderr、參數錯誤、ASCII 編碼錯誤。

**沒做的:** 沒跑 `scripts/test_lumos.py`,當時機器負載在 117 到 347 之間,超過 60 的上限。量測腳本讀過,沒有執行。

**給收貨的人(不算發現):** `scripts/query_launch.py` 已加進 `ANCHOR_FILES`,但 `governance/anchor-baseline.json` 裡查不到它。推送前要補 `anchor approve`。

臨時目錄 `/tmp/lumos-seat-work/code-唯讀查詢讀編好的主程式/通才-sonnet` 已刪。
