severity: major

審的是 `871231f4a..15d689b8b` 的兩份 patch。實驗都在我自己的臨時目錄跑，用的是評測程式的複本，沒有呼叫 claude，目錄已刪。下面的重現腳本也隨目錄刪掉了，所以我把步驟寫在各條裡。

目錄簡寫：`EV=governance/eval/skills-no-regression`。

正式場的 `runs.jsonl` 有 152 場、0 場作廢，所以第 1、2 條沒有影響這次已公布的結論。它們會咬到下一次重跑。

## 1. 作廢場用同一條指令補跑，會被靜默跳過

severity: major
blocking: 是
位置：`EV/run.py:184`（`one()`），寫檔在 `:207`
引句:「if out.exists() or STOP.is_set():」

- **情境**：跑到一半撞額度。那一場帶著 `invalid=["額度或服務限制"]` 寫進 `out/<批>/<rid>.json`，整批停下。
- **結果**：額度恢復後照同一條 `--jobs` 再跑，這一場回 `None`，不重跑、不印任何字，結束碼 0。逾時、型號不對的作廢場也一樣。
- **與登記檔不符**：登記檔寫的是「作廢後同題同版補跑」。要補跑得自己換次數編號，報告的〈下次怎麼重跑〉沒提。
- **同一行的另外兩個後果**：
  - `out.write_text` 寫到一半被殺，留下的半截 JSON 也會被當成已完成。之後 `score.py` 讀它會直接丟例外。
  - `rid` 只取型號第二段（`sonnet`），同一批換另一版 Sonnet 也會被跳過。

依據: repro: 在臨時目錄放 `out/formal/T01__after__sonnet__1.json`（內容含 `invalid`），把 `run.prepare` 換成一被呼叫就記錄的替身，再呼叫 `run.one(a, ("T01","after","1"))`
```
A: one() 回 None 有沒有重新佈置: False
```

## 2. 某題只剩一版有有效場時，整題消失，仍判「沒看到退步」

severity: major
blocking: 是
位置：`EV/score.py:94`（`rules()`），`:73`（`per_check()`）
引句:「ts = sorted(set(pa) & set(pb))」

- **情境**：改後版手冊讓某題每場都逾時（這正是一種退步）。這些場全被作廢。
- **結果**：
  - `rules()` 只取兩版都有的題，這題直接不見。
  - `per_check()` 的 `if a and b` 也不報。
  - 「待加跑」「硬規則退步」都是空的。
  - 只剩「作廢」清單有紀錄，判定照樣是通過。

依據: repro: 造 2 題、每版 3 場的假結果。「壞題」的改後 3 場全部 `invalid=["逾時"]`，硬規則清單含壞題。跑 `python3.14 -B score.py <假結果夾> --effective eff.json`
```
B: {'a': 1.0, 'b': 1.0, '差': 0.0, '區間': [0.0, 0.0], '判定': '沒看到超過門檻的退步'} 逐題 ['好題'] 硬規則退步 [] 待加跑 [] 作廢數 3
```
建議：任何一題有一版有效場數為 0，或兩版場數不齊，就在輸出點名，判定改為無定論。

## 3. 工作目錄不在時跑 `--regrade`，原判分被覆寫成全部沒過

severity: major
blocking: 是
位置：`EV/run.py:225-235`
引句:「判分程式改過之後,用留著的事件流與工作目錄重判,不重跑模型。」

- **情境**：`res["dir"]` 是當初 `/private/tmp/...` 的絕對路徑。下列任一種都會讓它指到空的地方：
  - 為省空間刪了 `runs/`。
  - 把整個 work 搬到別處保存，再用新的 `--work` 重判。
  - `/private/tmp` 被系統清掉一部分。
- **結果**：只讀檔、不開子程序的判分（`cs_write`、`cs_review`、`c_dispatch`）不會報錯。每條都變 False，`chapters` 變空，直接寫回原結果檔，沒有備份。
- **缺的守衛**：`regrade()` 沒有檢查目錄存在。

依據: repro: 造一筆 CS1 結果（3 條 True、`dir` 指向不存在的路徑、事件流為空檔），呼叫 `run.regrade`
```
C: 覆寫後 checks 為真的數量 0 / 9 chapters []
```

## 4. 中斷或砍掉執行器時，受測的子程序不會被收掉

severity: major
blocking: 是
位置：`EV/run.py:154-166`（`run_group`）、`:258`（執行緒池）
引句:「自成一組跑;逾時或中斷時整組收掉,免得受測者開的子程序留著。」

- **原因**：子程序用 `start_new_session=True` 開，收不到終端機的 Ctrl-C。`run_group` 又跑在工作執行緒裡，`KeyboardInterrupt` 只進主執行緒，`finally` 不會因此觸發。
- **SIGTERM（或關掉終端）**：父程序直接死，子程序掛到 pid 1 下繼續跑。逾時是父程序在算的，所以也沒有時間上限了。實際使用時，這是帶 `--dangerously-skip-permissions`、最多 90 回合、持續吃額度的 `claude`。
- **SIGINT**：父程序不退，要等該場自己跑完（最長 1500 秒）。
- 表態記錄的 `py-external satisfied` 只在「逾時」這條路成立。

依據: repro: 腳本用 `ThreadPoolExecutor` 呼叫 `run.run_group(["sh","-c","echo $$ > child.pid; exec sleep 25"], 60)`，1.5 秒後分別對父程序送 SIGTERM、SIGINT
```
TERM 父程序結束 rc -15
  受測子程序還活著 pid 23314 ppid/pgid: 1 23314
INT 送訊號 8 秒後父程序還在等
  受測子程序還活著 pid 23489 ppid/pgid: 23477 23489
```

## 5. 逾時時最後一行停在中文字中間，整場紀錄丟失

severity: minor
blocking: 否
位置：`EV/run.py:131`
引句:「for line in raw.read_text(encoding="utf-8").splitlines():」

- 程式註解說會容忍「最後一行只寫了一半」。實際上解碼在 `json.loads` 之前，停在多位元組字中間會丟 `UnicodeDecodeError`。
- `one()` 因此不寫結果檔，這個作廢場不會被列出，跟登記檔「作廢場照列」不符。
- 判分函式丟例外時（例如 `r.tool` 逾時）也是同樣後果。
- 加 `errors="replace"` 即可。實際被砍在字中間的機率低，所以列 minor。

依據: repro: 寫入一行完整事件，再接一行停在「中」的前兩個位元組，呼叫 `run.read_events`
```
D: UnicodeDecodeError 'utf-8' codec can't decode bytes in position 43-44: unexpected end of data
```

## 6. 迴圈判定遇到加引號的變數仍會冤枉

severity: minor
blocking: 否
位置：`EV/tasks.py:280`（`ran_sub`）
引句:「loop = rf"for \w+ in [^;]*(?<![\w-]){sub}(?![\w-])[^;]*;\s*do\b[\s\S]{{0,200}}?lumos \$"」

- `lumos "$c"` 是很常見的寫法，目前判成沒做。這正是這次宣稱修掉的那類誤判。
- 同類的 `pn_write`「有跑格式檢查」（`:236`）仍只認逐字的 `lumos lint` / `lumos doctor`，迴圈寫法沒有處理。
- 兩條都不在有效清單，不影響通過率，只影響逐條比對。

依據: repro: `tasks.ran_sub(<指令>, "rejections")`
```
F: for c in rejections search; do lumos $c x; done -> True
F: for c in rejections search; do lumos "$c" x; done -> False
```

## 證據包逐筆判讀

誤報: E2aaf32c4ca62 理由:`Path.write_text` 自己會關檔。
誤報: E15cd0d17f5c5 理由:只是一個停止旗標 `Event`，併發類題目在本 repo 屬範圍外。
誤報: Eb0ad36bd16e2 理由:`raw.open` 包在 `with` 裡，例外路徑也會關。
誤報: E5aa9c61cd85c 理由:`mkdtemp` 的目錄是要交給下一步用的產物，刻意保留。匯出中途失敗會留下半套目錄，但不影響結果。

- `py-eventloop`、`py-memory`、`py-hotpath` 的「不適用」成立。
- `py-parallel`：起點目錄先逐一建好，成立。
- `py-external`：見第 4 條。

## 其他核對

- **圖譜鏡頭**：派工詞寫明沒有釘到節點，沒有必答項。新增的兩篇筆記跟程式行為沒看到矛盾。
- **報告數字**：用 `results/` 對過以下幾項，都吻合：
  - 98 條檢查（彙總的 109 條扣掉 11 條觸發題）、有效 28 條、硬規則 16 條。
  - 89.1% / 94.5%、30/33。
  - 讀章節 20/21。
  - 總 token 約 5,310 萬。

總結：6 條發現，第 1 到 4 條要處理，第 5、6 條是小問題；最高等級 major。
