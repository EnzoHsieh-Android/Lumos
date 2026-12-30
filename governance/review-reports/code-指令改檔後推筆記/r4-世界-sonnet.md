severity: minor

### F1 守衛 `_gee_hardened_first` 的新規則有一處判定缺口
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_git_entry_env.py:574`
引句:「todo += [(name, True) for name in top if any(harden(x) for x in outer)]」

有一條資安發現,細節在保密段。

歸因:有證據的修復回歸(指令與結果在保密段)。

### F2 考題載入找變動那支時的環境還原,在平行考題裡會互相蓋掉
severity: minor
blocking: 否
依據: repro: `python3.14 -I -` 跑兩條執行緒交錯進出 `patch.dict(os.environ)` 的最小實驗
```
leaked after both exit: 1
```
引句:「with patch.dict(os.environ):      # 它一載入就把防護設進環境變數;考題自己的環境不留」

- **哪裡會同時叫到**:`_cn_cf()` 被 `slowgit`、`lookups`、`crumbs` 呼叫,這三題都跑在 `_cn_each` 的 4 條執行緒裡。`lookups` 和 `crumbs` 在同一批。
- **壞法一(環境外漏)**:甲先存快照,乙在甲已設防護時存快照。甲先還原、乙後還原,防護變數就永久留在考題程序裡,其中 `GIT_ALLOW_PROTOCOL` 是空字串。同一分片之後需要連協定的考題會受影響。
- **壞法二(環境短暫變空)**:`patch.dict` 的還原是先清空再填回。別的執行緒這時呼叫 `self.env()` 開子程序,會拿到不完整的環境。
- **官方說法**:CPython 認定多執行緒改程序環境不安全([bpo-39375](https://bugs.python.org/issue39375));[os 文件](https://docs.python.org/3/library/os.html)寫明改 `os.environ` 就是改整個程序的環境。
- **最小改法**:模組層先載入一次並快取(或加鎖),不要在執行緒裡各自存、各自還原。
- **沒驗到**:上面的實驗只證明這個交錯會外漏,我沒在真的考題裡重現。

歸因:有證據的修復回歸。查證方式是讀 `r4-snapshot.patch` 裡 `_cn_cf` 的前後兩版:修前載入這支不改環境,也沒有 `patch.dict`。沒有跑前後兩版的考題。

## 固定席筆記
派工詞說圖譜鏡頭由別席做,這裡不判。

## 看過判為沒問題的重點

**載入時設防護(生產路徑)**
- [匯入系統文件](https://docs.python.org/3/reference/import.html)寫明:模組執行前就放進 `sys.modules`;載入失敗只移除失敗的那一支,已成功載入的留著。
- `_changedfiles` 匯入的 `_hookshared` 沒有反向匯入它,沒有循環匯入。
- 掛鉤不開執行緒。
- 同一支用兩個名字載入,只會把同一串設定再附加一次,後值優先,結果不變。
- 載入它之前的路(`_project`、`_has_graph`)我沒看到開 git。
- 它載入失敗時走 `_tell_once`。`_hookevent.record` 只寫檔,不開 git。
- 改環境會傳給之後叫起的 lumos,這是原本就要的行為;修前也是整個程序設。

**靜態檢查不追動態載入**
- 查不到 mypy 或 pylint 對這種載入方式的官方說明。
- [typing-sig 的討論](https://mail.python.org/archives/list/typing-sig@python.org/message/ULDIMO34DTHLXAJV6WK6XF6LNZIV7BJJ/)指出靜態分析處理不了掛鉤式的匯入,要人工設定。作者改成讓模組自己保證、不去認載入寫法,方向合理。

**「會再看一次」與「補不到」**
- 業界在事件漏掉時多半整批重掃:[inotify 佇列溢位](https://man7.org/linux/man-pages/man5/proc_sys_fs_inotify.5.html)會丟事件並發一個溢位事件,[Watchman](https://facebook.github.io/watchman/docs/install) 收到後重爬整棵樹;[Gradle](https://docs.gradle.org/current/userguide/file_system_watching.html) 狀態遺失時會印訊息。
- 這裡靠快照比對,有快照就等於下次重掃;沒快照就照實說補不到。讀程式對照 `look`、`first`、`compare`,沒找到「該說補不到卻說會再看」且之後完全不出聲的路。
- 連續失敗的第 2 次不出聲,這是沒改到的舊行為。之後成功會補看或講「已經重新記下」,第 3 次失敗會講停 10 分鐘。
- 搶不到鎖又沒快照時說「補不到」,偏保守,不會讓人誤以為沒事。

## 三問
1. **第三輪的兩個重大問題修好了嗎**:我只讀了程式和計劃裡的摘要(訊息承諾、防護換形狀),讀起來兩處都照那個方向改了。派工要求不跑考題,所以沒有行為證據,我不宣稱已修復。
2. **有沒有弄壞別的或夾帶無關改動**:發現上面 F1、F2 兩條。快照裡沒看到無關改動。正常路徑沒實跑。
3. **新函式與同類做法**:`again()` 與 `FindFail.kept` 的用法跟旁邊一致,停 10 分鐘那句用同一個 `kept` 分流。

**沒驗的**:沒跑任何考題或掛鉤;沒讀 `r3-intake.md`、`r3-fix.json`、逐行改壞的統計;沒挑新的改壞法跑考題。沒寫任何檔,也沒建實驗資料夾。

**一行總結**:兩條 minor,一條是守衛判定缺口(見保密段),一條是考題的環境還原在平行執行下不安全;生產路徑沒找到會讓 git 在防護前被開,或讓人誤以為沒事的情況。
