severity: clean

這份 diff 在資源鏡頭下沒有找到會出錯的 finding。鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/b39e495aac28c371a163d2842ff7679dca3e21f21b1437d47aba2133801969ac.json.warming` 不存在,所以沒有鎖要處理。

**驗證方式**
- 我在 `/tmp/lumos-seat-work/code-選擇點變異回報修補/資源-sonnet/repo` 建了 `--shared` clone,檢出 0596675213c35f074ba178801a8ca25c748297ed,所有實驗都在這裡跑。
- 新測試逐組跑過,全綠:
  - `-k guard_kill_timeout_detail`:7 passed,約 17.6 秒。
  - `-k choice_kill_timeout`:14 passed,約 34 秒。
  - `-k choice_kill_survived_ran`:3 passed,約 11 秒。
  - `-k choice_layer_mode_conflict`:15 passed,約 34 秒。
- 跑完後用 `ps` 查過,沒有殘留的 `slow_run`、`sleep(30)` 或 `gradlew` 程序,測試用的 TMPDIR 也是空的。

**本案資源鏡頭三條**
- **子程序收掉**
  - 壞法逾時走 `_kill_run`:`TimeoutExpired` 時 `_kill_proc_group`、`proc.wait()`,`KeyboardInterrupt` 時也先收程序群組再往上丟。
  - 新增的 `math.ceil(m_timeout)` 只在 `m_to` 為真時才算。這時 `m_timeout` 一定是有限數,所以 `LUMOS_KILL_TIMEOUT_FLOOR=inf` 或 `nan` 都不會讓它丟例外。
  - 測試新加的睡 30 秒假命令靠這條路被 killpg 收掉,實測沒留孤兒。
  - `_ckt_guard` 行程內呼叫在 `finally` 還原環境,`_ksp_sh.rmtree` 也在 `finally` 裡。
- **時間預算**
  - 逾時上限仍是 `max(b_elapsed*5, floor)`,這次沒改,只是多記 `timeout_s` 與 `detail`。
  - 新逾時測試的實際耗時合計約 100 秒(四組合計約 97 秒,以 floor 5 秒的逾時等待為主),可接受。
  - 逾時測試的 timeout_s 斷言要求基準耗時 b 滿足 b×5 小於等於 floor。floor 為 5 時 b 要小於 1 秒,floor 為 4.2 時 b 要小於 0.84 秒。這只在基準慢 20 倍以上的機器上才會不穩。我造不出具體失敗,所以不當 finding 交。
- **大輸入與記憶體**
  - 我用單檔 N 行互不相同的 `if (aK > bK) saveK()` 配上假 C-1 命中,量 `_choice_file_points`,對比 `first=None` 與 `first=on`:

    | N | first=None | first=on |
    |---|---|---|
    | 2000 | 0.17 秒 | 0.22 秒 |
    | 10000 | 1.81 秒 | 2.55 秒 |
    | 20000 | 7.07 秒 | 10.39 秒 |

  - 時間約多 40% 到 50%,這個二次方成長改動前就有,出在 `_choice_identity` 內的 `_count_overlapping`。
  - 最大記憶體 20000 行時約 198MB(maxrss),沒有因 `first` 翻倍。
  - 單檔兩萬行以上的比較運算不是合理輸入,所以不交 finding。

**其餘邊界**
- **choice-layer 模式衝突**:`_choice_layer_mode_conflict` 只做集合比對,沒有 I/O,也沒有資源取得。
- **存活句 `len(p['order']) - len(aborted)`**:走到 survived 時 live 一定非空,因為 live 為空會先判 no_result,所以不會印出 0 支。
- **`_choice_timeout_gradle`**:`platforms.get(plat)` 與 `run_cmd` 都有型別防呆,平台不在設定時不丟例外。

**圖譜鏡頭**:派工尾端沒有附固定席節點(`LUMOS-LENS` 寫「這次沒附固定席節點」),所以沒有逐條必答的合約。

總結:整份最高等級 clean,blocking 共 0 條。

我已照編排者給的整行字面指令 `rm -rf /tmp/lumos-seat-work/code-選擇點變異回報修補/資源-sonnet` 刪掉自己那一層,上層沒動。
