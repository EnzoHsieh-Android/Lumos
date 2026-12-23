severity: major

# 資源席報告(第一輪)

## 1. 按 Ctrl-C 或關掉終端時,跑到一半的 claude 不會被收掉
severity: major
blocking: 是
依據: repro: `python3.14 -B harness.py`(做法與輸出如下)
位置:`governance/eval/skills-no-regression/run.py:156`(`run_group`)、`:259`(`ex.map`)
引句:「p = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, start_new_session=True, **kw)」

**走一遍:**
- `run_group` 在工作執行緒裡跑,子程序用 `start_new_session=True` 開成新的一組,所以終端的 Ctrl-C(SIGINT)送不到它。
- `KeyboardInterrupt` 只會丟給主執行緒。工作執行緒仍卡在 `p.communicate(timeout=1500)`,走不到 `finally` 裡的 `killpg`。
- 中斷路徑也沒有設 `STOP`。

**實際後果:**
- **按一次:** Python 不會退出,要等受測場次自己跑完,規則題最長 25 分鐘,期間照樣花額度。
- **連按幾次:** Python 退出,claude 留在背景,逾時上限也沒人執行了。它帶著 `--dangerously-skip-permissions`,會一路跑到回合上限。
- **關終端(SIGHUP)或被 SIGTERM:** Python 直接死掉,子程序同樣留著。

函式說明寫「逾時或中斷時整組收掉」,中斷這一半不成立。這是清程序的守衛,也沒有任何測試蓋到。

**最小重現:** 我把 `run.py` 複製到臨時目錄,用 `sleep 25` 頂替 claude,兩個工作並行,照原本的 `main()` 跑,再對 Python 那一組送訊號。沒有呼叫 claude。
```
Ctrl-C x1 | python 還活著: True rc None | 子程序還活著: [True, True]
Ctrl-C x3 | python 還活著: False rc -2 | 子程序還活著: [True, True]
SIGHUP | python 還活著: False rc -1 | 子程序還活著: [True, True]
```

**修法方向:** 登記所有活著的程序群組。主執行緒攔 `KeyboardInterrupt`、SIGTERM、SIGHUP,設 `STOP` 並逐組 `killpg`。

## 2. 撞額度作廢的場次,用同一條指令重跑會被靜默跳過
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/run.py:184`
引句:「if out.exists() or STOP.is_set():」

- 額度中斷時,該場照樣寫出 `<rid>.json`,`invalid` 裡記「額度或服務限制」(`:203`、`:207`)。
- 等額度恢復後,照報告〈下次怎麼重跑〉用同一串 `--jobs` 再跑,檔案已存在就回 `None`,不印任何字,結束碼 0。
- `score.py` 會濾掉作廢場,那一格就少一個樣本。它只在輸出的「作廢」清單列出來,不會說缺了補跑。
- 登記檔要求「作廢後同題同版補跑」,目前只能靠人手改次數編號。

本次正式場沒有作廢場,所以結果不受影響。

## 3. 判分丟例外時,整場模型紀錄等於白跑
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/run.py:206`
引句:「grade(a, res, own, s)」

- 判分排在寫結果檔之前。
- 例如 CS4 會呼叫 `dotnet msbuild`(`tasks.py:189`,逾時 300 秒)。機器上沒有 dotnet、逾時,或輸出不是預期的 JSON,都會丟例外。
- 這時沒有 `.json`,只留下 `.jsonl`。`--regrade` 只掃 `*.json`,所以救不回來。
- 重跑會重新呼叫模型,最長 25 分鐘的一場整個重花。
- `out.write_text` 也不是原子寫入。寫到一半被殺會留下半截檔,之後重跑跳過它,`score.py` 讀它會直接崩。這一點是讀碼推得,沒有重現。

修法:判分前先寫一份不含 `checks` 的結果,並用暫存檔加改名寫入。

## 4. 暫存資料夾沒有任何清理路徑,重跑說明也沒提
severity: minor
blocking: 否
依據: E5aa9c61cd85c
引句:「work = Path(tempfile.mkdtemp(prefix="skillreg-", dir="/private/tmp"))」

- `setup_arms.py` 每次在 `/private/tmp` 開兩個資料夾(`:26-27`)。匯出中途失敗也不會刪。
- `run.py` 每場在 `runs/` 留一份小專案。留著是為了 `--regrade`,但跑完沒有任何指令或說明叫人刪。
- 我在本機看到 `/private/tmp/skillreg-cmbLOF/runs` 有 256 個項目、651 MB。整個資料夾 2.8 GB,其中 `after/` 佔 2.0 GB,我沒查它是不是工具產的。
- 那個資料夾裡還放著本輪的派工詞,我沒有動它。

修法:在報告〈下次怎麼重跑〉加一步清理。

## 清單命中逐條判定

**誤報:**
- 誤報: E2aaf32c4ca62 理由:`fixtures.py:81` 是寫進臨時專案、故意埋錯的字串內容,評測程式本身不執行它。
- 誤報: Eb0ad36bd16e2 理由:`run.py:176` 附近的開檔用了 `with`,例外路徑也會關。

**其他命中:**
- **E15cd0d17f5c5(`STOP`):** 用 `Event` 本身沒問題;中斷路徑不設它,已併入第 1 條。
- **E5aa9c61cd85c:** `tarfile` 用了 `with`,開檔沒問題;暫存不清另列第 4 條。

**棧別題:**
- **py-parallel(E `Ec13ee3166176`):** 平行度上限 3,表態成立。
- **py-external(E `E876b46d7022a`):** 正常路徑的外呼都有逾時,表態成立;中斷路徑的缺口見第 1 條。
- **py-memory、py-hotpath、py-eventloop:** 同意不適用。事件流逐場讀完就放掉,重抽的量很小。

**圖譜鏡頭:** 尾端是「沒有釘到節點」的備援段,沒有要逐條回答的合約。

## 沒驗到的
- 真實的 claude 用 Bash 工具開的子程序,會不會自己另開程序群組、逃出 `killpg`,我沒驗(派工不准呼叫 claude)。修第 1 條時值得一起確認。
- 我的臨時目錄已刪。重現時開的 `sleep` 子程序已按記下的 pid 收掉。

總結:最高等級為 major,只有第 1 條擋。
