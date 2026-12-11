severity: major

審查範圍:`scripts/lumos`、`.gitignore`、`scripts/test_lumos.py` 與技能文件(分支 evidence-xz,提交 bb3fa69b8)。只找到一個必須修的洞(C1),壓縮指令本身的正確性我沒能打穿。

### C1 壓縮指令寫進治理帳的事件種類沒歸類,第一次真用就讓守衛測試翻紅
severity: major
blocking: 是
引句:「_loop_gov_mark(env, lp, "evidence-xz", rel)」

- **哪個輸入、走到哪一行**
  - 輸入:在含治理帳 `docs/.governance-log.jsonl` 的真實 repo 跑一次成功的 `lumos loop evidence-xz <舊輪快照>`。
  - 走到 `_evidence_xz_one` 刪完原檔後的 `_loop_gov_mark`,它寫入 `gate=design-loop`、`kind=evidence-xz`。
- **壞在哪**
  - `scripts/lumos:22574` 起的 `LOOP_CLOSE_EVENTS`、`LOOP_NOT_CLOSE_EVENTS` 兩張表,規定審查迴圈的每一種 (gate, kind) 都要歸類。
  - 這個差異沒把 `("design-loop","evidence-xz")` 加進任何一張表。
  - 守衛 `t_loop_close_kinds_classified`(`scripts/test_lumos.py:69492`)讀真實治理帳,所以帳上一出現這個事件就紅。
- **重現**
  - 我在暫存副本把 scripts 與治理帳複製過去,在副本帳尾補一行 `{"gate":"design-loop","kind":"evidence-xz","nodes":["code-x"],…}`。
  - 跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_loop_close_kinds_classified`。
  - 輸出:`✗ ★每一種審查迴圈事件都被歸類過(算關門 / 明確不算)★ 沒歸類的: [('design-loop', 'evidence-xz')]`,結果 `1 failed`。
- **為什麼 106 支新測試都綠**
  - 新測試都用臨時 repo 的治理帳,碰不到真實帳。
  - 我在本分支原樣跑 `-k evidence_xz`,106 passed、0 failed。
  - 本分支的治理帳目前只有 `spec-gate-record`,沒有真的 `design-loop`/`evidence-xz` 事件,所以現在不紅。
- **後果**
  - 照技能文件〈舊輪快照怎麼壓〉真壓一次,之後全套測試與 CI 就紅,pre-push 與 CI 會擋下。
  - 修法:把 `("design-loop","evidence-xz")` 歸進 `LOOP_NOT_CLOSE_EVENTS`(它是陳述,不是關門),並補一條讓守衛看得到這個事件的測試。

### C2 壓縮事件會灌高治理帳統計「審查迴圈結案方式」的分母
severity: minor
blocking: 否
引句:「_loop_gov_mark(env, lp, "evidence-xz", rel)」

- 位置:`scripts/lumos:19799` 起,`by` 只要迴圈編號在任何 `gate=design-loop` 事件的 `nodes` 裡就算一個。
- 結果:只壓過快照、還沒收斂的進行中迴圈,也進了 `len(by)`,「人裁放行率」被壓低。
- 屬統計精度。修 C1 時可一併決定是否排除非結案種類。

### 其餘審查結果
- **實跑**
  - 在臨時 repo 實跑壓縮:路徑帶空白與中文、相對路徑從子資料夾給、同一檔給兩次、一次給三個檔其中一個被拒。
  - 結果都符合條款:第二次是「已壓過」rc0,被拒的是 rc2,有任何 rc2 時總離開碼為 2。
- **寫入與刪除順序**
  - 原檔只在「記憶體驗過、原子寫入、落盤、從磁碟讀回指紋相符」之後才刪。
  - 每條失敗路徑留下的是「原檔在、.xz 已刪或本來就有」,沒有兩個都沒有的路徑。
  - 刪原檔失敗時兩份都在,錯誤訊息教的「重跑只刪原檔」成立。
  - 暫存檔的清理走 `_write_bytes_atomic` 原有流程。
- **解壓守衛**
  - `_evidence_xz_decompress` 對空檔、截斷、補零、第二個串流、輸出上限、解碼器記憶體上限,我逐一核對程式路徑,都回 None 不丟例外。
- **讀側改動**
  - 讀側都只改快照鍵。
  - 我 grep 過 `snapshot_path`、`snapshot_sha256`、`_prov_read`、`_prov_check`,沒找到漏改的讀快照處;判定輪那段 `read_text`(`scripts/lumos:41767`)只讀判定輪,而判定輪與最新一輪都被壓縮指令拒收。
- **回放與凍結**
  - `_replay_git_blob(snapshot=True)` 與 `_replay_file_integrity` 對 xz 的處理符合 S7、S8。
  - 斷掉的符號連結不會改問 `.xz`。
- **新舊互讀**
  - 舊版讀只剩 .xz 的卷證會判「讀不到」,計劃〈回退〉與技能文件都已明講。
  - 回退腳本逐行看過,沒有邏輯洞。
- **`lumos pitfalls --diff`**
  - `pitfalls-builtin` 共 4 條,全是「檔案 handle 有沒有 with/確定 close」,位置在 `scripts/lumos` 約 1599、1606、1744、41649。
  - 這 4 條都判誤報:`os.open` 與 `open` 都在 `try/finally` 或 `with` 裡。
  - 4304 條 `lint:ruff` 多是既有程式的複雜度與命名告警,不針對本次新增邏輯。
- **圖譜鏡頭固定席**
  - 對這 7 組都判不影響:`lumos-cli-read`(search 過濾)、`design-loop` 處置閘第五步、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`canary-record未落盤事件`。
  - 理由:新增的程式只碰快照讀取、壓縮指令與 `canary record` 的提醒,沒動它們宣稱的行為。
  - 「這次新增的殘留」那段在派工詞裡寫「算不出來」,我的判斷依據是差異內容:本差異沒動殘留索引與問答列,沒有換編號或重問的證據。
  - `loop-convergence-recording`(`★RISK★`)有牽連,C1 就落在它的收斂事件表。
- **測試品質**
  - 關鍵守衛(判定輪拒收、`_snapshot_read` 的 lexists 分支、兩道刪除前驗證)都有對應的失敗注入或對照案例。
  - 缺口只有 `canary record` 對 `--snapshot` 與 `--intake` 的大檔提醒文字沒被測到,S12 只測 `--report`。講不出會讓必要行為出錯的具體改壞,不列為發現。
- **跳過開關**:沒有實際帶任何 `LUMOS_SKIP_*` 執行。
- **角色鏡頭**:派工詞標了 `LUMOS-ROLE-CARDS: on`,但這次沒有附任何角色卡,這一點略過。

最高等級:major(C1)。
