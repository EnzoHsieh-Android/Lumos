severity: major

### 結論摘要
這一輪修補的結構大致跟鄰居對齊,但有一處重寫了鄰居已有的功能(第二種做法)。另有一處讀 git 物件逾時的寫法是專案裡沒有的新做法,但它沒有既有寫法可對,標 ⚠ 交編排者。

### C1 查下一步(cmd_loop_next)自己重寫「舊輪快照只剩 .xz:解開、對帳上指紋」的判斷,鄰居已有同功能
severity: major
blocking: 是
引句:「_sp_xzp, _sp_xz = _evidence_xz_sibling(_sp_abs), None」
- 對照:`scripts/lumos:41787` 的 `_snapshot_read(path, want_sha)` 就是這個功能。
  - 原檔不在才看 `<p>.xz`,用共用解壓讀,照帳上指紋驗。
  - 回 ok / mismatch / unreadable,不丟例外。
  - 它的 docstring 寫「_prov_read 的快照鍵與回放的完整性檢查都叫它」,`scripts/lumos:41818` 的呼叫端也是這樣用。
- 新碼沒有叫它,在 `scripts/lumos:26865` 到 `26879` 另寫了一套。
  - 自己取帳上指紋:`_want` 用 set 收攏後 `next(iter(...))`。
  - 自己開 `.xz` 呼叫 `_evidence_xz_sha256`。
  - 自己對映出 ok / mismatch / unreadable 三態,再加 unverified。
  - 自己包一層 `except Exception` 當讀不出來。
- 同一個「快照在不在、內容驗不驗得過」的判斷,現在有 `_snapshot_read` 加上這一份兩種寫法。日後改解壓判法或指紋規則,兩處會漂移。
- 帳上指紋的取法也跟壓縮指令不同。`scripts/lumos:1707` 用 `{r.get("snapshot_sha256") ...}` 收攏,要求恰一種且是字串;新碼只對 `snapshot_path` 相符的列做,語意相近但是另一份程式。
- 可能的辯解:`_snapshot_read` 用 `_evidence_xz_decompress` 會把整份解進記憶體,新碼為了「100 MiB 實量約 0.4 秒、不累積」改用逐塊算指紋。這是想省記憶體的取捨,不是結構上必須另寫。
  - 可在 `_snapshot_read` 加參數或拆出共用的「狀態判定」小函式,讓兩邊共用。
  - 專案沒有寫明允許 loop next 這條路徑例外。
- ⚠ 判 major 是依錨「引入第二種做法」。如果編排者認為「只要共用 `_evidence_xz_sha256` 解碼器就算同一種做法」,可降成 minor。
- 歸因:未判定,但有證據偏向「有證據的修復回歸」。
  - 修前版 `git -C <repo> show 3eb2f654dcfb434427efb1693975572fc6630c30:scripts/lumos` 的這段只有 `_sp_xz = _evidence_xz_sibling(_sp_abs) is not None`,沒有自己的判斷。
  - 自寫判斷是這次修補新加的。
  - 修前是更弱的做法(只看 .xz 在不在),不是另一套驗證。
  - 沒有跑兩版的行為指令,只看了程式與差異。

### C2 回放判凍結 blob 是不是 xz:用 select 加期限讀 git 子程序,專案裡沒有這種寫法
severity: minor
blocking: 否
引句:「if left <= 0 or not select.select([fd], [], [], left)[0]:」
- 對照:同檔讀 git 物件的鄰居一律用 `subprocess.run(..., timeout=_KILL_GIT_TIMEOUT)`,例如 `scripts/lumos:28556`、`28561`、`28607`、`28723`、`29365`。
- 這支只要 6 位元組就不能整份讀進來,`run(timeout=)` 套不上,所以串流加期限有它的理由。專案裡原本就沒有「流式讀加期限」的既有做法可對。⚠ 交編排者。
- 其他小處:
  - 用了鄰居的逾時常數 `_KILL_GIT_TIMEOUT`,這是對的。但它定義在 `scripts/lumos:28625`,離使用處 `scripts/lumos:1342` 兩萬多行,名稱帶 KILL(原本是 kill-add 的鎖內逾時)。docstring 有講明來源,結構上可接受。
  - `select` 在函式內 import,跟 `scripts/lumos:40971` 的寫法一致。
  - `pr.kill(); pr.wait()` 放 finally,出錯路徑也收乾淨,跟 `with Popen` 的寫法對得上。
- 歸因:未判定。修前是無期限的 `read(6)` 加 `kill`,這輪補上期限,方向是補洞不是回歸。沒有實跑逾時案例。

### C3 常數 _EVIDENCE_XZ_MAGIC 搬位置與改名
severity: clean
blocking: 否
- `_XZ_MAGIC` 原本放在回放區 `scripts/lumos:1336` 附近,現在改成 `_EVIDENCE_XZ_MAGIC` 並移到 `scripts/lumos:41750`。位置緊貼同族的 `_EVIDENCE_XZ_SUFFIX`(`scripts/lumos:41749`)。
- 命名跟 `_EVIDENCE_XZ_*` 一族一致,專案裡沒有另一份 magic 定義(用 grep 確認過)。
- 常數在模組頂層,函式執行時才取值,所以定義在後面不會出錯。這項對齊。

### 三問
1. **分層與依賴方向:大致對齊,有一處重寫。**
   - `_replay_blob_is_xz` 還是放在回放那一層,呼叫端與傳入的 blob 格式不變。
   - `cmd_loop_next` 的 `--json` 新欄位 `reviewed_spec.xz`,跟既有的 `exists`、`compressed` 同層,只附加。離開碼與 phase 不動,離開碼對映沒變。
   - `--repo` 的處理沿用既有的 `_root = Path(repo).resolve() if repo else _vault_repo_root(env)`,`_under_root` 也是共用的。
   - 沒有跨層直呼,但見 C1:該呼叫共用的 `_snapshot_read`,卻自己重做。
2. **命名與錯誤處理:大致對齊。**
   - 新增的整段 try 包 `except Exception: _sp_xz = "unreadable"`,跟所在區塊外層的 `except Exception as _e`(降級寫進 `_sp_degraded`)是同一風格,錯誤不拖垮整個 loop next。
   - 文字輸出用字典對映 `_xzw`,印出的是固定字串,沒有拼接未消毒的路徑;路徑 `_rs['path']` 的印法跟修前相同。
   - 命名的小不一致:新碼用 `_sp_xz`、`_sp_xzp` 這種縮寫,跟周邊 `_sp_abs`、`_sp_rec` 同族,不列為發現。
   - 只有 `_replay_blob_is_xz` 的 `except (OSError, ValueError)` 比修前多了 `ValueError`(`fileno()` 在已關閉時會丟),合理。
3. **第二種做法:有一處(C1)。**
   - 讀帳與驗指紋:C1。
   - 原子寫入、路徑限制、印字消毒:這輪沒有新增。
   - 子程序逾時讀取:C2,⚠ 專案無既有做法可對。

### 已驗與未驗
- 已驗:讀了修補差異全文;grep 確認了 `_KILL_GIT_TIMEOUT` 的定義與用法、`_EVIDENCE_XZ_MAGIC` 只有一份、`_snapshot_read` 與其呼叫端;讀了 `scripts/lumos:1700` 到 `1715` 的指紋收攏做法。
- 未驗:沒有跑任何測試或兩版行為案例;沒有讀配對案例檔;C1 的記憶體取捨是讀程式推的,沒有實量。

不對齊共 2 條,其中 major 1 條。

最高等級:major
