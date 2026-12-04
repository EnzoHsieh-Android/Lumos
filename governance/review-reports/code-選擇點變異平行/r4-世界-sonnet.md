severity: clean

世界鏡頭四題都沒找到「我們的做法和官方文件不同、而且會做出錯行為」的地方。我沒改 repo,收尾的刪除指令已照派工詞跑完。

我另外做了三件事。我查了派工詞指的暖鏡頭鎖檔,沒有動它。我實跑了 python3.14 驗 `PYTHON_CPU_COUNT`。我沒讀前三輪的席報告。

## 對照紀錄(不是發現)

1. **子程序環境繼承**
   - 來源是 https://docs.python.org/3/library/subprocess.html。文件寫明 env 不是 `None` 時,「these are used instead of the default behavior of inheriting the current process' environment」,所以傳一份清過的複本是正規做法。
   - 子程序自己加的協調變數(`LUMOS_CHOICE_SHARD`、`_OUT`、`_SECS`、`_PARENT`)都以 `LUMOS_CHOICE_SHARD` 開頭。`_choice_shard_scrub_env` 只清這個前綴就夠,`PYTHON_CPU_COUNT` 這類不屬於協調用的變數保留也對。
   - 沒有跑修前版,修前行為只引用作者在 r4-repair.patch 的說明,所以這條對「修前」的對照是未判定。
   - 引句:「return {k: v for k, v in (os.environ if base is None else base).items() if not k.startswith("LUMOS_CHOICE_SHARD")}」

2. **測試裡的訊號與隔離**
   - 來源是 https://docs.python.org/3/library/_thread.html。`interrupt_main` 在該訊號被設成 `SIG_DFL` 或 `SIG_IGN` 時「does nothing」,而且只排程處理器、不真的送訊號。這和作者記的 PITFALL(背景分片繼承忽略 SIGINT 時,`interrupt_main` 沒作用)一致。
   - 把會對自己送訊號的測試放進另開的 Python,是 pytest-forked 的做法,沒有官方建議反對。
   - https://docs.python.org/3/library/subprocess.html 說 `restore_signals` 不含 SIGINT,所以子程序要靠 `preexec_fn=_ppc_sigint_default` 把 SIGINT 裝回預設,不是多餘。
   - 同一份文件警告 `preexec_fn` 在有執行緒時可能在 exec 前死結。`_ppc_sigint_default` 只呼叫 `signal.signal`,測試檔裡的執行緒(約 63302、99433 行)是短命或 daemon。我給不出具體會死結的路徑,依抑噪紀律不立 finding。
   - 這輪修補沒用 SIGALRM 逾時,pytest-timeout 的 signal 與 thread 方法差異、pytest-isolate 我沒深查。
   - 引句:「同一片的其他測試一起被殺。★整類規則(代碼審 r3 U1)★:測試程序裡凡是對自己送訊號」

3. **cgroup v2 `cpu.max` 階層語意**
   - 來源是 https://docs.kernel.org/admin-guide/cgroup-v2.html。文件說「The restrictions set closer to the root in the hierarchy can not be overridden from further away」,所以有效上限是沿路徑各層的最小值。
   - 修補「自己那層到根逐層取最小」、`max` 算不限、目錄在檔不在算不限(沒開控制器),都和文件一致。
   - 這頁文件我只讀到前 10 萬字元(全文約 14.3 萬)。
   - 引句:「讀資源那支在 `process_cpu_count` 是 10、自己那層 `cpu.max` 是 `400000 100000` 時 應 回 4」

4. **`PYTHON_CPU_COUNT` 解析**
   - 來源是 https://docs.python.org/3/using/cmdline.html。文件只說「positive integer」,沒寫接不接受 `+` 與空白,所以我實跑 python3.14 驗證。
   - `4`、`+4`、` 4` 都被當成覆蓋,`os.cpu_count()` 與 `os.process_cpu_count()` 都回 4。`default` 和空字串沒覆蓋,回機器實際核數 10。
   - `+0`、`-1`、`0x4`、全形數字、`4 `(尾端空白)都讓 Python 啟動就中止,到不了 `_choice_shard_cpus`。
   - 修補的 `\+?[0-9]+` 加 strip 與 ≥1 的判法與實跑一致。對尾端空白算覆蓋雖和 Python 不同,但那種值到不了這裡,無害。
   - 引句:「if re.fullmatch(r"\+?[0-9]+", pcc) and int(pcc) >= 1:   # 照 Python 的認法」

## 三問回答

1. 原問題的修復效果:第 1、3、4 題的正向主張都有對照證據,第 4 題是我實跑 python3.14 的結果。
2. 修補處相鄰路徑:`_run_body_in_child` 子程序仍用 `preexec_fn`,這點判未判定,不立 finding。
3. 新發現的同一案例修前修後:我沒有新發現。

最嚴重 severity:clean;blocking 共 0 條
