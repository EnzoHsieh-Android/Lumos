severity: major

審查範圍:`r2-pack-test2.patch`(測試檔後半),並對照修補差異 `r2-repair-test.patch`。實驗都在臨時複本跑,複本是 `git archive 50fe9fdcb` 解出來的,repo 沒動。複本已用派工詞指定的那一行指令刪除。

## 測試與合約 finding

## T1 `_gov_choice_shards_complete` 的「份數等於 N」那一半沒有測試釘住
severity: major
blocking: 是
file: `scripts/lumos:18575`(`_gov_choice_shards_complete`),測試在 `t_choice_kill_parallel_net_secs_line`(後半新增的 S33 份數不齊案例)。

- **失敗場景**:一批 4 份,最後兩份(3/4、4/4)被 SIGKILL,帳上只剩 `1/4`、`2/4` 兩筆 run。正確結果是淨秒數 None(不合格)。
- **為什麼測試抓不到**:新增案例只用 `[part(1), part(3)]`、`[1,1,3,4]` 這幾組。它們都會被 `got == set(range(1, len(cks)+1))` 先擋下,所以 `len(cks) == next(iter(ns))` 這個條件從來沒被單獨驗到。
- **重現**:
  - 在複本把該行改成 `return len(ns) == 1 and got == set(range(1, len(cks) + 1))`。
  - 跑 `python3.14 scripts/test_lumos.py -k t_choice_kill_parallel_net_secs_line`,結果 `10 passed, 0 failed`,全綠。
  - 原版載入後,`_gov_choice_merge_batches([part(1), part(2)])` 的 `_net` 是 `[None]`,4 份齊全時是 `[2.5]`。改壞版會把 2 份當齊全。
- **建議改法**:補一列 `[part(1), part(2)]`(`n=4`),預期 `_net is None`、`_batch_n == 2`。這是前綴缺份,正好是註解說的「另兩份被 SIGKILL」。
- **歸因**:有證據的原有漏查。這個測試是 r1 A1 的修補新加的,修補前沒有對應測試,所以不是回歸。
- 引句:「got = m._gov_choice_merge_batches([part(1), part(3)])」

## T2 `t_choice_kill_parallel_no_spawn_after_signal`(S32)對測試程序自己送 SIGTERM
severity: major
blocking: 是
file: `r2-pack-test2.patch` 的 S32 前半。這是 S16 同族問題,S16 已修,S32 沒掃到。

- **失敗場景**:`popen` 替身在 `real_popen` 之後對 `os.getpid()` 送 SIGTERM,這是測試程序自己。它只靠主程序裝好的 SIGTERM 處理器擋住。護欄失效時整支測試程序被殺,不是一條紅斷言。
- **重現**:
  - 在複本把 `_situation_rule_signals` 裝處理器的清單從 `("SIGTERM", "SIGHUP", "SIGINT")` 改成 `("SIGHUP", "SIGINT")`。
  - 跑 `-k t_choice_kill_parallel_no_spawn_after_signal`:沒有任何輸出,管線回傳碼 143。
  - 還原後同一指令是 `2 passed`。
- **影響**:全套切片裡同一片的其他測試會一起陪葬。
- **建議改法**:照 r2 對 S16 的做法,把「送 SIGTERM 給自己」搬到另開的 Python 子程序裡跑,護欄失效時死的是子程序,這裡變成紅斷言。
- **歸因**:有證據的原有漏查。
- 引句:「_os_mod.kill(_os_mod.getpid(), _sig.SIGTERM)」
- S34 對自己送 SIGINT,但它先把 SIGINT 還原成預設處理器,護欄失效時只會丟 `KeyboardInterrupt`,不會殺程序,所以這條不列。

## T3 S39、S40 的「2 秒內」被放寬到可容忍監看間隔 3 秒
severity: major
blocking: 是
file: S39 的 `late = [... if t > t1 + 1.0 + 2.5]`,S40 同式。

- **判準理由**:套用共用說明的 severity 判準,改壞是具體合理的(監看間隔 1.0 改 3.0),測試照綠,被保護的又是驗收條款 S39、S40 的「2 秒內」,所以判 major、blocking 是。有一半放寬是為了機器忙時不偶發紅,我不降級,理由是條款字面就是 2 秒,實際放行約 4 秒。
- **失敗場景**:把 `_CHOICE_SHARD_WATCH_SECS` 從 1.0 改成 3.0,監看每 3 秒才看一次,違反條款 S39、S40 的「每份應在 2 秒內…」。
- **重現**:
  - 改成 3.0 後跑 `-k t_choice_kill_parallel_parent_killed`,3 passed。
  - 改成 3.0 後跑 `-k t_choice_kill_parallel_run_marker_gone`,2 passed。
  - 改成 6.0 才在「刪整個暫存資料夾」那一案翻紅,`late=[3, 4]`。
- **建議改法**:
  - 要嘛把容忍上限縮緊,並把門檻計算寫進註解。
  - 要嘛直接斷言「RUN 消失到印出『主程序要求停止』」的間隔,或釘住 `m._CHOICE_SHARD_WATCH_SECS <= 1.0`。
- **歸因**:未判定。這兩支測試不在修補差異內,屬原有設計,我也沒取修前版對照。
- 引句:「late = [i for i, _w, t, *_r in _ckp_muts(log) if t > box.get("t", 0) + 1.0 + 2.5]」

## T4 S9 用全系統 `ps` 挑要殺的程序,過濾條件沒綁自己的 repo
severity: minor
blocking: 否
file: `t_choice_kill_parallel_shard_crash` 的 `do`。

- **疑慮**:`ps -axwwo` 加上 `--only={_CHOICE_MAIN}:6` 與 `choice-kill` 的子字串比對,沒有包含自己的 vault 或 root 路徑。同機同時有別人跑同一支測試時,可能挑到別人的第 2 份去 SIGKILL。
- **未能重現**:兩份、四份同時跑都全綠,時間窗太窄。
- **建議改法**:過濾條件加上 `str(root)`。
- 引句:「pid = next(int(ln.split()[0]) for ln in ps.splitlines() if f"--only={_CHOICE_MAIN}:6" in ln and "choice-kill" in ln)」

## 已核對、無問題

- **轉印、前綴、統計(S6)**:相加用的預期值是寫死的「殺掉 1、存活 2」,來源獨立。
- **子程序旗標轉傳(S3,r1 T1)**:逐旗標驗了恰好一次與只出現一個。
- **結果檔合法性(S26)**:缺鍵、負數、布林、多鍵四案各自對得到判定。
- **回傳碼(S15)**:預期值是手算,不是呼叫被測函式產生。
- **去抖(S8)**:把 `debounce=2.0` 改成 0.0,兩條斷言翻紅,22 passed、2 failed。測試有效。
- **機器忙時偶發紅**:
  - 時間門檻都有餘裕,只有 T3 的寬鬆。
  - S30 已改用工作樹分組,不再靠集合去重數份數。
  - 測試跑時 `tempfile.tempdir` 被切到每輪獨立目錄,`lumos-ckshard-*` 的前後差集不會被同機別的測試程序汙染。我注入外來資料夾實測確認,放行。

## 三問回答

1. **原問題的修復效果**:
   - S33 份數不齊:修了。`[1,3]`、重複、壞份號、N 不一致、缺欄都會翻紅,但前綴缺份沒有案例(T1)。
   - S16 自殺風險:修了。護欄失效時死的是子程序,rc -15 會變成紅斷言,審查看過程式碼,未改壞實跑。
   - S3 轉傳、S30 偶發、S17 的 inf/nan 與提示:對應案例都在,逐項讀過,未逐項改壞實跑。
2. **修補處的相鄰路徑**:
   - 測試行為未見因修補而退步。
   - 同族漏掃的是 S32(T2)。
   - 全套未跑(派工詞不准)。
3. **新發現在修前後的差異**:
   - T1 的改壞版在修後測試集下全綠;修補前根本沒有這條測試,兩版皆不抓。
   - T2、T3 屬原有案例。修前與修後程式碼的行為相同,我沒另取修前版對照,歸因標未判定或原有漏查。

最嚴重 severity:major;blocking 共 3 條
