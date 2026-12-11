severity: minor

這輪修補差異(`scripts/lumos` 的 `_evidence_xz_open`、`_snapshot_read(keep=)`、loop next 改叫快照純讀)我沒找到會做出錯行為的問題。只有一條文件措辭的小問題。

### C1 計劃〈不做〉仍寫「loop next 不加後援」,與〈做法〉矛盾
severity: minor
blocking: 否
引句:「`_codeloop_pass_spec_arg`、`loop next` 加後援(各自理由見〈做法〉「讀側入口」)。」
- 位置:`docs/lumos-toolchain-knowledge/Projects/卷證壓縮存放與凍結排除卷證_計劃.md:74`。
- 同一篇的〈做法〉(同檔第 111 行)寫 loop next 原檔不在時叫 `_snapshot_read(…, keep=False)`,認 `.xz`。
- 三個月後接手的人讀〈不做〉會以為 loop next 不認 `.xz`。
- 這條改動不是 r4 加的。修前版本 `e2d248934` 的同一行已經是這句,r1 讓 loop next 認 `.xz` 時漏改。
- 歸因:有證據的原有漏查。驗證:`git show e2d248934:<計劃檔> | grep -c '不給 `_hash_chain_check`'` 輸出 1,修後版本同一句仍在。
- 修法:該句的 loop next 改成「只顯示、不擋」的註記,或從清單移除。

## 三問的回答

**① 原問題的修復效果有何行為證據?**
- 我用修前版本 `e2d248934` 的 `scripts/lumos` 搭新測試真跑:
  - `t_evidence_xz_loop_next_ledger_sha_shapes` 3 條紅:清單、空字串當指紋時,loop next 講 unreadable 或 mismatch。
  - `t_evidence_xz_loop_next_uses_snapshot_read` 5 條全紅。
- 修後版本 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k evidence_xz`,205 通過、0 失敗。
- 我在臨時複本改壞程式,測試都紅了:
  - 拿掉 `_evidence_xz_open` 的 `S_ISREG` 檢查:`t_evidence_xz_fifo_not_hang` 的⑤紅(管道裡有合法內容時讀成 ok)。
  - 帳上指紋改成不判非空字串:`ledger_sha_shapes` 紅 4 條。
  - `keep=False` 改成整份解壓:`snapshot_read_keep_false` 紅 2 條。
- 沒做:拿掉 O_NONBLOCK 的變異,因為會真的卡住等逾時,沒跑。這是 `t_evidence_xz_fifo_not_hang` 防的另一半,此輪未驗它。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 沒壓過的原檔路徑:`_snapshot_read` 的原檔分支沒動。
- 指到一般 `.xz` 的符號連結:測試④驗到仍讀得到。
- 壓縮指令驗既有 `.xz`:改用 `_evidence_xz_open`。
- 沒有任何地方還用 `open(xz, "rb")` 直接開 `.xz`(grep 只剩這兩處呼叫與定義)。
- `os.open` 沒關的風險:`lumos pitfalls` 的 4 條 pitfalls-builtin(檔案 handle 有沒有 with/確定 close?)都判誤報。
  - 1644、1651:`finally` 關。
  - 1812:`with`。
  - 41776:`_evidence_xz_open`,`except BaseException` 關,成功時交給 `fdopen`,測試⑤驗過不外洩描述元。
- 其餘 4324 條是 `lint:ruff`,多半是既有的整檔舊帳(複雜度、`datetime.now()`),我只抽看,沒逐條判。
- 一個極端競態沒處理:`_evidence_xz_sync` 用 `O_RDWR` 開 `.xz`,若驗完才被換成具名管道,是否卡住我沒驗。條件是兩步之間被換掉,且是用戶自己的卷證資料夾,不算問題。

**③ 新發現的同一案例修前修後各是什麼結果?**
- C1 是文件措辭,修前修後都在,見上。
- 沒有新的行為發現。

## 合約與圖譜一致(鏡頭 4)
- **①條款綁的測試:** 計劃、`Systems/loop-convergence-recording` 的 `[test:]` 名稱都存在於 `scripts/test_lumos.py`。兩篇 `lumos lint` 都是 0 問題。
- **②技能文件的凍結指令:**
  - 我在臨時 repo 實跑 `git diff … -- ':/' ':(top,exclude)governance/review-reports/'`,從子資料夾執行也排得掉卷證。
  - 實跑 `git diff --raw --diff-filter=d … -- ':(top)governance/review-reports/'`,100755 的 `run.sh` 與 100644 的檔都印出模式欄。
  - `_NODEHOME_CODE_EXTS` 確實存在,`canary record` 有 50 MiB 提醒。
  - 〈舊輪快照怎麼壓〉的順序與 `_evidence_xz_scope` 的拒絕條件一致:最新一輪引用就拒、判定輪引用就拒並教「開新一輪、暫時提交、`--note` 重凍」。
  - 訊息教的 `lumos loop replay <編號> --freeze --spec … --note …` 跟文件步驟 ② 同形。
  - 整條流程我沒有端到端實跑,只驗了拒絕條件與指令字面。
- **③圖譜筆記與程式:** loop next 帳上指紋只收非空字串、讀不出來含非一般檔案,與程式一致。`pitfalls-code-loop`、那篇 Issue 我沒逐句對。
- **④錯誤訊息照貼:** 未逐條實跑,範圍外。
- **殘留段:** 「這次新增的殘留算不出來」(時間預算用完),我沒去翻 `governance/residual-index.json` 與治理帳。這段的逐條問題我沒答,交編排者。
- **未驗:** 計劃〈依據來源〉的外部網址(python-list、CWE-367、FIO45-C)我沒開網頁核對。

## 清理
- 我刪了自己的 `gctl-run-h6bexk1q` 與 `/tmp/lumos-seat-work/code-卷證壓縮存放與凍結排除卷證/合約-sonnet`。
- 其他幾份 `gctl-run-*` 是別的紅燈或並行會談留下的。我沒法確認哪份是我的,所以沒刪。

severity: minor
