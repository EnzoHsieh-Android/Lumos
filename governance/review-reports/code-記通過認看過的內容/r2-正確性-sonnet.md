severity: major

複看結論：上一輪修的主要問題，新測試在修前紅、修後綠。但這次修補新弄壞兩處，其中一處讓原本看得到的程式內容變成只列檔名，而且記通過照樣放行。

## F1
severity: major
blocking: 是
引句:「if any(big and k != "text" for k, big in (kind[o] for o in oids[f])) or not (coded or f in code or "text" in kinds):」
依據: repro: `python3.14 scripts/test_lumos.py -k t_zz_probe_utf16_pass`（我在複本臨時加的探針，輸入與輸出如下）

```
輸入:主線的 seed.sql = ("insert 1;\n"*60000).encode("utf-16")(約 1.2 MB)
      分支在尾端加一行 "DROP TABLE users;\n" → 凍結 → 記帳 → 記通過
修後 0cf9a4fa: PASS rc 0 seen ['  這些檔席只看得到「有變」(圖檔這類,或太大):seed.sql']，材料裡是 "seed.sql differ" = True
同型輸入比對(t_zz_probe_utf16_sql,新增整支 seed.sql):
修後 0cf9a4fa: DROP seen=False  Binary=True
修前 68b066de: DROP seen=True   Binary=False
```

- **位置**：`scripts/review_cover.py:237`（`_opaque`）。
- **情境一**：超過 1 MiB 的 UTF-16 程式檔。`_kinds` 讀得出它是 `"UTF-16"` 並標記為大檔。`big and k != "text"` 成立，所以只列檔名。改了哪一行，席完全看不到，判定仍當成看過。
  - .NET 專案用 SSMS 匯出的 `.sql` 預設就是 UTF-16，常超過 1 MiB。
  - 函式說明寫「很大**又不是文字**的」才只列檔名，但 UTF-16 是文字。
  - [S7] 要求「UTF-16 的檔…材料應印得出改了哪幾行」。
- **情境二（同一行，較少見）**：`any(...)` 連舊版內容也看。
  - 主線上的 `clip.ts` 是 2 MiB 影片，分支把它換成小段程式 `export const evil = …\0`。
  - 修後材料裡沒有這段新程式，記通過 rc 0；修前看得到（`evil` 在材料裡：修前 True、修後 False）。
- **緩解**：凍結與記通過都會列出檔名，UTF-16 還會附轉檔指令。但那是提示，不擋。
- **歸因**：有證據的修復回歸（兩版同一輸入，結果如上）。
- **建議**：只看新版那一邊（刪檔才看舊版），並把條件收成 `k == "bin"`。補「超過 1 MiB 的 UTF-16 程式檔」與「大二進位換成小文字檔」兩個案例。

## F2
severity: minor
blocking: 否
引句:「seen = oldest_seen(res) if res is not None and res.state in ("seen", "unseen") else None」
依據: repro: `python3.14 scripts/test_lumos.py -k t_zz_probe_from_after_records`

```
c.look(sev="major", folded=1) → c.c("只提交卷證與帳本") → loop next → 照抄它印的凍結指令
修後: 凍結要補看的內容:lumos code-loop freeze --out …/r2-snapshot.patch --repo … --from b1b71ced…
      FREEZE rc 2 「code-loop freeze:沒有任何改動要看,不用凍」
修前: 印 lumos code-loop freeze --out …/r2-snapshot.patch(不帶 --from) → rc 0,材料寫好了
```

- **位置**：`scripts/review_cover.py:625-628`（`freeze_from`），拒絕點在 `:309`。
- **情境**：看過之後只多了帳本與卷證提交，狀態是 `seen`，但 `seen != head`。於是印出 `--from`，而那段差異全是材料不印的紀錄，指令必定被拒。
- **後果**：`loop next` 要求派複看輪，印出的指令卻說「不用凍」。這違反 `_review_cover_freeze_cmd` 自己寫的「照抄就走得通」。拿掉 `--from` 可以繞過。
- **觸發面**：窄。要最後一輪是「重大問題記折入」，但沒有任何可印的改動。
- **歸因**：有證據的修復回歸。
- **建議**：`state == "seen"` 時，只有 `seen..head` 有會印進材料的檔才給 `--from`。

## 三問
**① 原問題的修復效果**：同一批新測試（測試檔固定在 0cf9a4fa），只把 `scripts/lumos` 與 `scripts/review_cover.py` 換成 68b066de 或 0cf9a4fa，各跑一次。

| 測試（`-k`） | 修前 | 修後 |
|---|---|---|
| `t_cover_two_fork_points` | 2 過 2 紅 | 4 過 0 紅 |
| `t_cover_base_root_and_given` | 27 過 4 紅 | 31 過 0 紅 |
| `t_cover_judge_code_in_bookkeeping` | 紅（`.rb`、`.zsh` 被當看過） | 17 過 0 紅 |
| `t_cover_seat_names` | 紅（6 條） | 23 過 0 紅 |
| `t_cover_split_no_empty_pack` | 0 過 1 紅 | 1 過 0 紅 |
| `t_cover_freeze_shows_hidden` | 15 過 3 紅 | 18 過 0 紅 |
| `t_cover_record_needs_spec` | 紅（`KeyError 'round'`） | 17 過 0 紅 |
| `t_cover_recheck_names_files` | 6 過 1 紅 | 7 過 0 紅 |

這些只證明測試涵蓋的案例已修好。`r1-fix.json` 裡其餘沒跑的測試與路徑是**未判定**。

**② 正常、錯誤與相鄰路徑**：
- F1、F2 是兩條相鄰路徑上的退步。
- `_whole` 改用 `since(now[0])`、`_based` 改收清單、`_check_base` 的拒絕順序，我只讀過程式，加上上表的測試；沒發現放行錯誤。
- 疊分支、淺複製、舊版 git 沒有另外造歷史，未判定。

**③ 新發現在兩版的結果**：見 F1、F2 的輸出。

## 順帶一提（不列發現）
- **推送檢查口徑不同（沒有實跑）**：判簿記資料夾程式檔的 `_codeloop_bookkeeping_code_files` 沒有套新的 `_bookkeeping_odd`。所以通過之後再提交一支 `.rb` 到卷證資料夾，留痕可能仍算有效。這是原有行為。
- **切包輸出改了**：`split` 現在每包多一個結尾換行，版本仍是 v1。用舊版切的包對不上，功能還沒上線，影響只限本分支。本迴圈 r1 有席拿整份材料，不受影響。

## 證據包與表態
- `E7e13cb93ef52`：誤報。理由：該行是 `with open(...)`，離開區塊就關檔。
- `Efd5da2dd1c6e`、`Ec13ee3166176`：不適用，沒有 async 或並行。
- `E876b46d7022a`：成立，git 呼叫帶截止時間與單次上限。
- `Ef346573f6e5f`：同意表態的取捨，輪次數很小。
- `Eec3e726527a6`：分批讀仍有 32 MiB 上限，成立。

誤報: E7e13cb93ef52, Efd5da2dd1c6e, Ec13ee3166176 理由:檔案由 with 關閉，且這次改動沒有非同步或並行程式。

## 固定席節點
- **design-loop（★INVARIANT★）**：不影響。處置閘第五步管設計審，這次只改代碼審路徑與範本措辭。
- **lumos-cli-read（★INVARIANT★）**：不影響。沒碰 `search` 過濾。
- **測試假綠形態（★INVARIANT★）**：上表顯示新測試在修前會紅。缺口是沒測到 F1 的大 UTF-16 檔。
- **loop-convergence-recording、pitfalls-code-loop**：記帳路徑只影響 `code-` 迴圈，補看輪範本的 `--round` 改成跟著帳上寫法。沒發現破壞。
- **兩篇事故筆記與其餘只列名節點**：改到的只是測試與本功能接線，沒碰提交前掛鉤或寫帳原子性。只依清單判斷，沒逐篇開讀。

## 角色卡
- **be-api-compat**：`freeze --json` 的 `wide` 仍是檔名字串清單。`written_at` 改成本機時區加微秒，仍是 ISO 格式。沒發現問題。
- **be-authz**：這是本機命令列工具，沒有端點，不適用。

## 清理
我的席位目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/正確性-sonnet` 已刪，原 repo 沒有改動。

測試紅的時候，執行器在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下留了現場。派工詞只准我刪自己那一層，所以沒刪，請編排者處理：
- `gctl-run-zdh6nasm`
- `gctl-run-yf1n2qu4`
- `gctl-run-u5r2drvk`
- `gctl-run-ej2r2v5v`
- `gctl-run-s80th64y`
- `gctl-run-c3dg33rk`
- `gctl-run-8dxh___a`
- `gctl-run-s4yk7uo6`
- `gctl-run-ul9ul7hs`
- `gctl-run-1xun759g`

另有幾個探針現場的目錄名被輸出截掉，沒記到。
