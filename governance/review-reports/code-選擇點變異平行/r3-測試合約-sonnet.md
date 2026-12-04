severity: major

我用臨時複本對 r3-pack-test1 與 r3-repair-test1 的大部分修補測試各做了改壞實驗(`python3.14 scripts/test_lumos.py -k <名>`,改壞前清了 `__pycache__`)。多數改壞都會讓測試翻紅,有一條改壞測試照綠,另有一條小缺口。

## T1 cpu.max「取小」測試分不出「第一個有值的層就算數」
severity: major
blocking: 是
file: `scripts/test_lumos.py`(`t_choice_kill_shares_cap`,r2 整族掃新增的那列);被測碼在 `scripts/lumos` 的 `_choice_cgroup_cpu_limit`(`lim = v if lim is None else min(lim, v)`)。

失敗場景:自己那層 4 核、父層 2 核時,cgroup v2 的有效上限是 2,產品碼應回 2。把取小改成「第一個讀到的就算數」`lim = v if lim is None else lim` 之後,會回 4,份數因此開太多。測試照綠。

原因:新增案例 `cpus("a/b", {"a": "400000 100000", "a/b": "200000 100000"})` 是自己那層小(2)、父層大(4)。沿路徑往上走時,自己那層先讀到,「取第一個」與「取最小」結果同為 2。沒有任何案例的父層比自己那層小。

重現(改壞後只跑 `-k choice_kill_shares_cap`):`33 passed, 0 failed`。
對照:把 `min` 改成 `max`,同一個案例會紅,輸出 `✗ S2 自己那層 2 核、父層 4 核 → 取小 2 (4, [])`。所以這條案例只能抓到 max,抓不到「取第一個」這種退化。

歸因:有證據的原有漏查。這條「取小」案例是 r2 修補才補的,但補得方向不對。修前版本我沒另行載入比對。

建議改法:加一列自己那層 4 核、父層 2 核,預期 2。
引句:「check("S2 自己那層 2 核、父層 4 核 → 取小 2", got[0] == 2, repr(got))」

## T2 同批含布林 secs/ran 時,批次併入的守門(`ok()`)沒被測到
severity: minor
blocking: 否
file: `scripts/test_lumos.py`(`t_gov_choice_stats_batch` 新增的布林案例)。

那條案例用的是沒有 batch 的單筆列,走不到 `ok()`,實際只驗了 `_gov_choice_net` 的型別判斷。把 `ok()` 改成 `isinstance(v, (int, float))`(布林會被收進批次)測試仍綠。同批裡有布林欄位的案例沒有。
引句:「check("S12 secs 是布林 → 不算數字、淨秒數不合格", len(got) == 1 and got[0].get("_net") is None, repr(got))」
建議:補一組同 batch 兩份、其中一份 `secs=True` 的案例,預期不併。

## 已驗主張(證據都是同一案例改壞後的實際紅綠)
- **S2 份數 why 條件**:改成 `cap < want` 時,(3,1,10,5) 案例紅。
- **cpu.max / PYTHON_CPU_COUNT 解析**:以下改壞各自翻紅,都是目標斷言失敗,不是匯入或語法錯。
  - 三欄內容也收
  - ceil 改 floor
  - 掛載點壞時不報
  - 非 Linux 也讀 cgroup
  - 取 max(上面 T1 的對照)
  - 移除 `int(pcc) >= 1`
  - 移除 `.strip()`
- **S28 `_ledger_write_once` / `_local_ledger_append`**:以下改壞各自翻紅。
  - 移除 `fd is None` 判斷
  - 只接 `OSError`(NUL 路徑案例紅)
  - 本機帳不傳 `_regular_own_fd`(捷徑案例紅)
- **S12 批次合併**:以下改壞各自翻紅(布林見 T2)。
  - 去掉 gate 條件
  - 去掉 kind 條件
  - float secs 不收
  - 非 run 也算淨秒數
  - `has_batch` 只看 `_batch_n`
- **S1 設定值**:最上層是清單、`choice_kill` 不是物件的案例,在以下兩種改壞下紅。
  - `_config_block` 拿掉 `isinstance(cfg, dict)`
  - `share_cpus` 拿掉 dict 判斷
- **S25**:以下改壞各自翻紅。
  - 設定 1 也讀資源:兩條斷言紅,「呼叫 0 次」紅,★對照★ 也紅
  - 讀不到又多印一句
- **S3 `--max-seconds`**:改取整與去掉下限 1.0 都紅。「平行那支回 None」案例在去掉 `if rc is not None` 時紅。
- **起跑柵欄(S19)**:把 `_ledger_write_once` 改成每 1000 位元組分段寫,三進程併發案例紅(`行數=953`、`壞 144 行`)。
- **監看間隔(`_ckp_watch_sleeps`)**:`_CHOICE_SHARD_WATCH_SECS` 改成 3.0 時,斷言 `[3.0, 3.0]` 紅。`gone` 不看 RUN 時,S40 兩個真跑案例與替身案例都紅(替身案例以例外「監看看到 RUN 不見還不停」收場)。替身案例不量牆上時間,機器忙時不會偶發紅。
- **`_run_body_in_child`**:我把 `_fanout_trap` 的訊號安裝(test_lumos.py 內的函式,不是產品碼)改壞。結果子程序回傳碼 -15、父測試程序存活,變成一條紅斷言。我沒有改壞任何防遞迴條件。

## 三問回答
1. **原問題的修復效果**:上面每項都有同一案例的改壞紅綠證據,唯一例外是 T1 那條「取小」。
2. **相鄰呼叫路徑**:`_local_ledger_append` 與 `_gate_event` 共用 `_ledger_write_once`,兩個呼叫端的短寫、捷徑案例都在,改壞會紅。
3. **新發現的修前修後**:T1、T2 都是修補才補的測試本身沒抓到退化。我只在修後版本做了改壞,沒另行載入修前版本比對,所以兩條都標「未判定修前表現」。

## 未驗範圍
- 本半包之外的測試(後半包、`_ckp_sig_case` 系列真跑案例)。
- 修補者自報的 7 處判等價,我沒有逐條抽查,只驗了上面列的案例。
- 完整全套測試沒跑。

最嚴重 severity:major;blocking 共 1 條
