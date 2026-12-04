severity: minor

(以下全部是我讀碼加實跑 Python 的結果。我沒有載入 lumos 跑修前與修後兩版,所以「歸因」欄只能寫未判定或原有漏查。)

## C1 `PYTHON_CPU_COUNT` 寫成 `+4` 時,環境覆蓋那一行不印
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_shard_cpus`(`pcc = str(env.get("PYTHON_CPU_COUNT") or "").strip()` 之後的判斷)
失敗場景:Python 3.14 認 `PYTHON_CPU_COUNT=+4` 是合法值,`os.process_cpu_count()` 會回 4(實測)。這支的判斷只收 `[0-9]+`,所以 `+4` 會被當成「沒覆蓋」。核數照 4 算,但「可用核數來自環境覆蓋」那行不印。
- 後果只是少一行提示,份數與行為不受影響。
- `04` 與 `" 4"`(前面有空白)這兩種都有被認到。
- `4_0`、`4 `(後面有空白)、全形數字、`0`、`abc`、`-1` 在 Python 啟動時就中止,到不了這裡。
重現:`PYTHON_CPU_COUNT="+4" python3.14 -c "import os;print(os.process_cpu_count())"` 印 4;同樣的值丟進 `re.fullmatch(r"[0-9]+", "+4")` 回 None。
建議改法:regex 改成 `[+]?[0-9]+`;或不管值是什麼,只要 `str(env.get("PYTHON_CPU_COUNT") or "").strip().lower()` 不是空字串也不是 `default` 就印。
歸因:未判定。修前那行是只要有設就印,所以比修後多印;`+4` 的漏印是這輪修補帶進來的,但只影響提示行。
引句:「if re.fullmatch(r"[0-9]+", pcc) and int(pcc) >= 1:   # 只有正整數才是覆蓋;default 或其他值不印」

## C2 殘留判斷後,孤兒子程序會走「單份照跑」,實際去跑壞法
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_shard_env` 末段;`cmd_choice_kill` 裡的 `if sh is None or not sh["ok"]: return _choice_kill_main(*args, None)`
失敗場景:主程序刪了 RUN 之後,在這份子程序還在啟動(lumos 單檔很大,啟動不是瞬間)時就死掉。這份啟動完後 RUN 不在,`getppid() != parent`,走到第 6 個分支,回 `ok:False`。呼叫端對 `ok:False` 只印一行原因,然後走單份路徑,真的按自己 argv 的 `--only` 行去跑壞法,一直跑到 `--max-seconds` 的剩餘秒數。
- 這條路徑是原有行為:修前記 ppid 的當下已是接手者,更看不出來,一樣會跑。
- 所以我把它歸為「原有漏查」,不算修補回歸。
- 發生的窗口只有「主程序在 RUN 已刪、子程序啟動完成之前死掉」。
- 殘留環境變數的用途是不再往下開子程序、讓 shell 裡手跑時不被卡死;但這個路徑把「RUN 不在、主程序已不是父程序」也當成可以單跑。
條款對照:S32 與計劃的三種情況(沒帶編號、RUN 不在且父程序對不上、RUN 不在但父程序是主程序)都和程式一致,沒有衝突。
- 沒帶編號:`ok:False`,走單份。
- RUN 不在且父程序對不上:`ok:False`,走單份(就是這條,會真跑)。
- RUN 不在但父程序就是主程序:`ok:True`,監看第一次看到就停,不跑配方,記 interrupted。
建議改法:殘留判斷成立、而且 `--only` 在 argv 裡(確定是主程序開出來的)時,直接 `return 2` 結束;或把這條的訊息與行為都標清楚,照單份跑是刻意的。
歸因:有證據的原有漏查。我依讀碼與測試 S5 的斷言判斷,沒有跑兩版。
引句:「RUN 不在、主程序編號也不是這個程序的父程序:LUMOS_CHOICE_SHARD_* 是殘留的環境變數」

## 對照紀錄(不是發現)
這輪特別要驗的點,結論如下:
1. 監看比對主程序編號:`_ChoiceShardWatch.gone()` 改成 `self._getppid() != self.parent`,`parent` 來自環境變數 `LUMOS_CHOICE_SHARD_PARENT`。
   - 子程序是 `subprocess.Popen([sys.executable, __file__, …], start_new_session=False)` 直接開的,沒有 shell 中介,所以 `getppid()` 等於主程序的 `os.getpid()`,正常路徑不會誤觸發。
   - 主程序在監看建好前就死的情況,現在也看得出來,不會像修前那樣記到接手者的編號。
   - `LUMOS_CHOICE_SHARD_PARENT` 不管怎樣都由 `_choice_shard_child_env` 放進去。
   - 合法值的邊角:`[1-9][0-9]{0,9}` 擋掉 0、負數、前導空白、11 位數;pid 是 1 也能過。
   - 舊帳或舊的三個環境變數、沒帶主程序編號時,回 `ok:False`、單份照跑、不再往下開。這與註解和測試一致。
2. 時間:監看每秒看一次,寫法沒變,這輪沒動到。
3. 資料狀態五問裡,舊帳沒有 shard 或 batch 欄位、合計回傳碼、平行批淨秒數、暫存資料夾刪除,都不在 r3-repair-code 的改動範圍,我沒驗。

已驗主張與證據(都是 `_choice_shard_env` 的單元層,證據來自我讀 `scripts/test_lumos.py` 第 159000 到 159045 行的 S5 斷言與 `r3-repair-code.patch` 原碼,未自跑兩版):
- claim:RUN 不在、父程序對不上時不成立。input:`PARENT=999999999`,無 RUN。expected:`ok:False` 且 why 含「殘留」。case_source:測試 S5。before/after:修前沒有這個分支,修後有;未判定修前實跑。
- claim:RUN 不在、主程序就是父程序時成立(S32)。input:`PARENT=getppid()`,無 RUN。expected:`ok:True`,`parent` 等於父程序編號。case_source:測試 S5。
- claim:RUN 在、主程序已死時成立,交給監看停。case_source:測試 S5。

未驗範圍:沒有載入修前 `50fe9fdcb` 與修後 `3b10b4558` 兩版 lumos 實跑 `_choice_shard_env`,也沒真開子程序驗 `getppid` 路徑。

最嚴重 severity:minor;blocking 共 0 條
