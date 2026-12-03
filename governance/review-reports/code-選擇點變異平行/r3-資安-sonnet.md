severity: minor

已看〈工具鏈三類〉①②③。①提示注入:沒有自由文字進給 AI 的指令。②讀寫越界:暫存資料夾用 `mkdtemp`,RUN 標記權限 0600,結果檔由 `_write_bytes_atomic` 寫入,`_choice_shard_read_result` 嚴格驗證格式。③見下面唯一的一條發現。

## S1 子程序的測試程序再叫 choice-kill,會被當成子程序模式
severity: minor
blocking: 否
file: `scripts/lumos:84639`(`_choice_shard_env` 判成立的條件)與 `scripts/lumos:29056`(`_kill_run` 開測試程序時沒清環境)

攻擊路徑(照常操作版,屬③):
- 誰:使用者本人或照常操作的 AI。
- 從哪:跑 `choice-kill` 且 `choice_kill.parallel≥2`,被綁的測試程序裡又叫了一次 `lumos choice-kill`。工具鏈自己的測試套件有這種呼叫的可能。
- 送什麼:`_choice_shard_child_env(os.environ, …)` 放進子程序的五個環境變數,原封不動被測試程序繼承。
- 拿到什麼:別的程序被當成子程序。

為什麼成立:
- 巢狀的 choice-kill 不是主程序開的,它的父程序是測試程序。但判成立的條件是「RUN 不在 且 父程序不符」才不成立。真主程序的 RUN 還在,所以條件不觸發,`ok=True`。
- 這個巢狀程序會用 `LUMOS_CHOICE_SHARD_OUT` 指到的真子程序的 `shard-k.json` 當結果檔,`getppid != parent` 讓監看執行緒第一秒就觸發停止,run 事件帶上別人的 `shard` 與 `batch`。
- 真子程序晚於它寫結果檔,正常時會蓋回去,影響不大。真子程序若異常結束沒寫結果檔,主程序會讀到巢狀程序留下的結果,把它當這份的結果。
- `_choice_shard_may_spawn` 回 False,所以巢狀程序也不會再平行化。這是安全的方向。

重現(`python3.14 -I probe.py`,importlib 載入修後版,RUN 檔存在、PARENT 設成不是本程序父程序的 pid):
```
nested ok: True may_spawn: False
watch gone immediately: True result path: …/run1/shard-1.json
```

歸因:有證據的原有漏查。這組變數是這個功能新增的,修前版(50fe9fdcb)沒有它,所以不是修補造成的回歸。我沒有在兩版各跑同一案例,只對修後版跑了。

建議改法:`_choice_shard_popen` 不用解決這件事。在 `_kill_run`、`_BtProcs.launch` 這些開測試程序的地方,環境裡去掉 `LUMOS_CHOICE_SHARD*` 五個變數。或者讓子程序模式額外要求 `getppid == parent` 才算成立,RUN 在不在不當判準。這樣 S32 的剛喊停情境仍成立,因為那時父程序仍是主程序。

引句:「RUN 不在但主程序就是父程序(主程序剛喊停、這份正好剛開出來,S32)或 RUN 在而主程序已不是父程序(主程序在監看建好前就死)→ 照子程序模式,交給監看執行緒第一次看就停。」

## 對照紀錄(已驗,不是發現)
- 殼裡殘留的五個變數,RUN 已不存在、父程序不符:`ok=False` 且走單份。不會被當成主程序的子程序,也不會往下開。
- 殘留但 RUN 還在(只有主程序存活期間才有):就是上面 S1 的情況,和使用者 shell 殘留無關,因為 RUN 在主程序結束時會被 `rmtree`。
- pid 是十位數字以內的正整數,`LUMOS_CHOICE_SHARD_OUT` 的路徑只用來寫自己的結果檔。這個變數由使用者自己的環境控制,不是外部可控的輸入。
- 防遞迴只看 `LUMOS_CHOICE_SHARD` 在不在,讀不懂也一律不再往下開。引句:「防遞迴(〈用詞〉子程序模式):環境帶 LUMOS_CHOICE_SHARD(不論其他變數讀不讀得懂)→ False」。
- 修補鏡頭三問:
  - ①(原問題的修復效果有何行為證據):我沒有對修補差異做修前修後比對,只審了資安面,未判定。
  - ②(修補處的正常、錯誤與相鄰呼叫路徑是否仍成立):資安面的正常路徑與殘留路徑成立,相鄰的測試程序巢狀路徑見 S1。
  - ③(新發現的同一案例在修前、修後各是什麼結果):S1 同一案例修前沒有這組變數,故無對應行為。
- 未驗範圍:並行、速度、治理帳寫入一致性不在資安席範圍。

最嚴重 severity:minor;blocking 共 0 條
