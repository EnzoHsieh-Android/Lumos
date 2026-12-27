severity: major

## 資源席審查結果:合併指令(45f84dd6..d79a1f4a)

有 1 條 major:GitHub 已經合併,指令卻回報「判不出,沒有合」。另有 1 條 minor。

### R1 合併已經成功,輸出端斷掉後回報「沒有合」、離開碼 2
severity: major
blocking: 是
引句:「_say(f"合進去了:{done}\n接下來等主線的檢查:\n    python3.14 scripts/lumos ci-wait --sha {done}")」
file: `scripts/merge_pr.py:551`
依據: repro: `python3.14 drive.py <臨時目錄>`。`drive.py` 開子程序跑 `merge_pr.main(["5"])`,把 `judge`、`tips`、`_ask` 換成假的,假的 gh 合併要 1.5 秒、回報 MERGED。父端讀到「沒問題,正在合」那一行後關掉 stdout。
```
stdout: 沒問題,正在合(這一步不能中斷)
returncode: 2
stderr: 判不出,沒有合:工具出錯 BrokenPipeError: [Errno 32] Broken pipe
EXIT 2
GitHub 端: MERGED
```
敘述:
- **觸發情境**:用 `merge_pr.py 438 | tee log` 或 `| head` 跑,合併期間讀端結束。例如按 Ctrl-C 時,本程序依設計忽略訊號、照樣合併,但 `tee` 會死掉。
- **走到哪**:`gh pr merge` 成功後,`do_merge` 第 551 行的 `_say` 在任何 `try` 之外丟出 `BrokenPipeError`。
- **壞在哪**:`main` 的 `except Exception` 接住,印「判不出,沒有合」並回 2。第 549、556、559 行的 `_say` 同樣沒有保護,所以「合的不是剛驗的那一版」(應回 3)也會被蓋掉。
- **破壞的約定**:程式註解寫「送出之後不管哪裡壞,都不能說成沒合」,家節點也寫「只有 GitHub 明講拒絕才說沒合」。使用者照訊息重敲或另行處理,就是這條規則要防的事。
- **測試缺口**:現有的中斷與逾時案例沒有一支讓輸出端壞掉。
- **未驗部分**:終端機關掉(SIGHUP 被忽略,之後寫 tty 出 EIO)走同一段程式,這條我沒有實際重現。stderr 也一起斷掉的情況同樣沒實測。

### R2 清理途中再收到一次中斷,暫存就留在原地
severity: minor
blocking: 否
引句:「for s in SIGNALS:          # 被叫停也要走完收尾,暫存才清得掉」
file: `scripts/merge_pr.py:628`
依據: repro: `python3.14 drive2.py <臨時目錄>`。`merge` 換成建一個暫存子資料夾後睡住,`shutil.rmtree` 放慢 1.5 秒模擬大的取出目錄;第一個 SIGINT 在判斷中送,第二個在清理中送。
```
被中斷,沒有判完
EXIT 2 殘留: ['room']
```
敘述:
- 第一次中斷後進到 `alone` 的 `finally: _empty(work)`,這時停止訊號的處理器仍會丟 `KeyboardInterrupt`。
- 第二次 Ctrl-C,或 SIGTERM 之後接著 SIGHUP,會把 `rmtree` 打斷。整份取出的專案和 `origin.git` 留在 `~/.cache/lumos/merge-pr/`,到下次執行這支指令才清。
- 這跟 S7「被中斷時暫存應清掉」不符。影響只到磁碟占用。

### pitfalls 命中與證據包逐條判定
- 誤報: E2731d5a88ad1, Ea79c33f8e3c9, Ec0304f39a6e8 理由:三處 `open` 都在 `with` 裡。
- 誤報: E359a4dfc557b 理由:第 254 行是常數指派,不是共享狀態;併發類在本 repo 也判範圍外。
- **Efd5da2dd1c6e(事件迴圈)**:不適用,整支沒有 asyncio。
- **E876b46d7022a(外呼逾時)**:git、gh、各步驟、工具版本查詢都有逾時,合併指令沒有盲目重送。
- **Ef346573f6e5f(熱路徑)**:`toks.pop(0)` 的量很小,不成立。
- **Eec3e726527a6(記憶體)**:步驟 log 只讀尾端 64 KiB,表態所說的第 326 行屬實。git 輸出與 `GITHUB_OUTPUT` 是整份讀,量小。
- **Ec13ee3166176(並行上限)**:重放腳本的執行緒池上限由命令列給。我另外試過 Ctrl-C:`ex.map` 會取消還沒開始的項目,不列發現。

### 資源五問
1. **子程序**:步驟在逾時、單次中斷、例外時都會整組收掉。
   - 收的只是那個程序群組,步驟裡自己另開 session 的孫程序收不到。我在目前的 gates 步驟裡沒找到會造成實害的例子,所以不列。
   - SIGKILL 母程序時,步驟會繼續跑;下一次執行用全新的暫存目錄,不受污染。
2. **時間預算**:每步 20 分、git 300 秒、合併 180 秒、等鎖 50 分。流程檔讓受波及合約測試那段帶 `LUMOS_SKIP_BOUND_TESTS`,重跑的步驟不重;沒找到正常操作會被誤擋或放行的具體情境。
3. **記憶體**:沒有整份大帳一次讀入或二次方工作。
4. **暫存殘留**:SIGKILL(下次執行清)、R2 的二次中斷、刪不掉時只提醒。
5. **鎖**:用核心檔案鎖,檔案描述子不會傳給步驟,程序死掉就放開;沒找到放不開的路徑。

### 固定席節點
- **bound-tests-gate(含合約)、anchor-integrity、code-loop 守衛盲區**:`pre-push` 只在 stderr 提示段多印一行,有 `-f` 保護,不動任何閘的判定。
- **測試假綠形態(含合約)**:中斷案例有前置的卡住點確認現場成立,我沒有另做翻紅實驗。
- **授權與歸屬(含合約)**:`merge_pr.py` 有 SPDX 標頭,diff 沒動安裝白名單與授權檔。
- **測試執行器、arch-alignment-lens、test-quality-handbook**:這份 diff 沒改到它們宣稱的行為。
- 尾端沒有新增殘留段。

### 鏡頭外的附帶觀察(不列發現)
在 d79a1f4a 的複本跑 `lumos anchor verify` 會失敗:`scripts/hooks/pre-push` 與簽章不符,`scripts/lumos_tests/test_merge_pr.py` 沒簽過。推送前要重新核可,否則推送閘與 CI 會紅;這一步需要使用者同意,我沒有動。

我沒有跑 `scripts/test_lumos.py`,也沒有對真的合併請求跑指令。自己的臨時目錄已刪除。
