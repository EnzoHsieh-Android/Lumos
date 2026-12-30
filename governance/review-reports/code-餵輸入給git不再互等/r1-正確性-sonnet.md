severity: major

逐段讀完差異。換成暫存檔餵輸入這件事本身沒找到問題。問題出在「讀不到就講明」的其中一處:它讓原本會擋的變成不擋。

## F1:筆記形狀擋讀不到後面那批筆記時,前面已經查到的違規被整批丟掉(`scripts/lumos:71960`,`_note_shape_eval`)

severity: major
blocking: yes
引句:「if blobs is None:      # 讀不到筆記就看不出有沒有舊引用:算沒查成,不當成沒有」
依據: repro: python3.14 scripts/test_lumos.py -k t_zz_probe_shape_drop

以下是結果描述,輸出經我自己刪節:
```
讀得到:擋下兩條
讀不到:兩條都沒報
```

重現用的暫時測試只在我的複本裡,已隨暫存目錄刪掉。做法如下:

1. 佈景照 `t_git_fed_input_unread_is_said`。
2. 第二個提交同時新增程式檔 `src/new.py`,並在筆記新寫一行 `src/a.py:5`。
3. 讓 `_nodehome_cat_blobs` 只在呼叫者是 `_note_shape_eval` 時回 `None`。
4. 呼叫 `cmd_note_shape(diff_range=...)`。

**出錯路徑**
- 走到喚醒那段之前,`viol` 已經裝了「這次新增行」的違規。
- 改動前讀不到時是 `or []`,只漏掉喚醒那一路,前面的違規照報、照擋。
- 改動後,前面已經查到的違規在後面那批筆記讀不到時被整批丟掉,原本會擋的變成不擋。

**觸發條件**
- 這次有檔案新變成程式檔,而且批次讀失敗(60 秒逾時、git 錯誤)。

新測試只斷言 `shape() is None`,等於把這個行為鎖住了。

**建議**:喚醒那一路讀不到時只跳過那一路、保留已有的 `viol`,並記成沒查成(或放進 `errs`)。測試改成「前面已有違規時,仍然擋下」。

## F2:新守衛認不出分兩步寫的「讀不到當成空的」(`scripts/lumos_tests/test_git_fed_input.py`,`_gfi_bad_spots`)

severity: minor
blocking: no
引句:「if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or) and isinstance(n.values[0], (ast.Call, ast.IfExp))」
依據: repro: python3.14 -I g.py(把 `_gfi_bad_spots` 抽出來,餵它下面那段兩步寫法)
```
輸入:blobs = _nodehome_cat_blobs(r, s)
      for a, b in zip(n, blobs or []):
輸出:[]
```

- `or` 左邊是變數而不是呼叫,守衛就放過。
- 這正是判定紀錄那處改動前的原寫法(`zip(names, blobs or [])`)。
- 那一處另有行為測試守著,所以目前沒有實際漏洞。但之後新增的同形寫法不會紅,而守衛的說明寫的是「讀不到時不准直接當成空的」。

## F3:判定紀錄整批讀不到時,印出的是「檔案壞掉了」(`scripts/lumos` 的 `_note_audit_load_verdicts`)

severity: minor
blocking: no
引句:「for n, b in zip(names, blobs if blobs is not None else [None] * len(names)):」
依據: file: `scripts/lumos:82725`

- 呼叫端對 `bad` 清單一律印「判定檔 X 壞掉了(讀不成 JSON 或缺欄位),當作不存在」。推送檢查那處印的是類似字樣。
- 實際情況是 git 讀取失敗、檔案沒壞。使用者可能因此去刪掉或重審好的判定檔。
- 擋或放的方向沒變:改動前讀不到一樣算沒涵蓋。只是沒有做到「講明沒查成」。

## 檢查工具清單(manifest)逐條
- **`test_git_entry_env.py:460` 括號**:誤報。`_run_fed or (在名單內 and hit)` 的優先序就是想要的。
- **`_gfi_bad_spots` 太複雜、指定 lambda**:測試碼的風格告警,不是隱患。
- **效能檢核題**:沒有非同步碼。每次餵輸入多開一個暫存檔;編碼多一份複本,原本的 `input=` 也要編碼。逾時仍然有。沒有隱患。
- **架構對齊題**:歸另一席。

## 本案鏡頭
- **換成檔案後的行為差異**:
  - 逾時例外仍帶部分輸出,子程序照樣被殺掉並回收。
  - `env`、`cwd`、`errors` 照傳。
  - 文字模式的輸入固定用 utf-8 編碼,原本跟語系走,在本專案的環境沒有差別。
  - 暫存檔開不起來會丟 `OSError`。我看過的呼叫端都有接;`suite_split.py` 沒接,只會印出錯誤堆疊。
- **漏網的邊餵邊收**:在 `scripts/`、掛鉤與 `skills/` 搜過 `input=`、`stdin=PIPE`、帶輸入的 `communicate`,產品碼裡沒有剩下的。
- **放行/擋下方向**:F1 反了,其餘方向沒變。
- **測試替身**:沒看到斷言變弱。`_ib_run_until` 改接真的 stdin 檔,漂移測試改用真的 git 專案。

## 角色卡
- **be-api-compat**:`_lumos_again` 的 `input=` 改成 `data=`,唯一帶輸入的呼叫端已經跟著改,查詢的輸入輸出格式沒變。部分安裝的情況:新版 `check-graph-sync.py` 配舊版 `_hookshared.py` 會匯入失敗、整支靜默結束,這沿用既有設計。
- **be-authz**:沒有新增或改動任何端點,不適用。

## 固定席筆記
- **guard-kill**:離開碼優先序與 `--json` 純度兩條合約的程式沒有動到。
- **lumos-cli-read**:搜尋的過濾沒有動到。
- **lumos-cli-lifecycle**:重新注入的寫入沒有動到。
- **bound-tests-gate**:合約測試閘的判定沒有動到。
- **graph-sync-coverage**:`_git` 只是改走 `run_fed`,例外與回傳形狀相同。
- **pitfalls-code-loop**:分級與審查閘沒有動到。
- **測試執行器**:只新增一支分檔測試和測試替身。
- **測試假綠形態**:新測試有前置斷言。
- **只列名的其餘筆記**:沒有逐篇讀。其中跟形狀檢查有關的行為受 F1 影響。

## 跑過的測試
- `-k t_git_fed_input`:32 過。
- `-k t_git_entry_env_source_guard`:140 過。
- `-k t_handoff_hook_import_is_pure`:4 過。

我的暫存目錄已刪除,原工作目錄沒有改動。

最高嚴重度:major(F1)。
