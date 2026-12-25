severity: major

## F1 舊版 git 加目錄模式時,證據明明都在磁碟上,寫入類指令卻整支擋下
severity: major
blocking: 是
引句:「git 2.41 以前沒有 check-rules:看規則檔有沒有指名這個資料夾(沒指名就加,加了就會有)」
file: `scripts/evidence_sparse.py:152`
依據: repro: `python3.14 -I old.py`(臨時 repo 做 `git sparse-checkout set --cone governance`,只排除 `assets/`;傳入的 git 包裝讓 `check-rules` 回 129,模擬 2.41 以前)
```
hidden set()
Unavailable: loopA 的審查證據沒取出,補不到(還缺 0 份)。
  先排除上面的原因再跑一次;要全部取回:git -C …/old sparse-checkout disable
--- .git/info/sparse-checkout(跑完之後)
/*
!/*/
/governance/
```
1. 輸入:目錄模式取出了 `governance`(或 `governance/review-reports`),另外排除別的資料夾;git 版本低於 2.41,例如 Ubuntu 22.04 的 2.34,或舊版 Apple Git 2.39。
2. 走到哪:`loop status`、`loop next`、`canary record` 對任何現有迴圈,都會因 `(base / loop).is_dir()` 把它放進 `writes`。`_outside` 走舊版退路,只找 `/governance/review-reports/<名>` 這一行。
3. 壞在哪:`git sparse-checkout add` 在目錄模式下發現父目錄已涵蓋,不會寫入子目錄那一行。補完再查仍然找不到,於是丟 `Unavailable`。結果是一份檔都沒缺,指令卻每次都擋,訊息還寫「還缺 0 份」。
4. 這違反 S22「git 沒有範圍查詢指令時,稀疏工作樹也寫得成」。現有 S22 測試只造了「證據整包排除」的形狀。
5. 限制:本機是 git 2.54,舊版行為靠假的 git 回錯來模擬;目錄模式併掉子目錄這段是真 git 跑出來的。
6. 修法方向:舊版退路要認祖先目錄已涵蓋的情形;或 `_add` 之後沒有缺檔時,不因為「沒指名」判失敗。

## F2 完整工作樹上,每支指令現在都多開一次 git
severity: major
blocking: 是
引句:「unset = _ledger_inherited(root)」
file: `scripts/lumos:117041`
依據: repro: 在完整臨時 repo,PATH 前面放一支會記錄參數的 git 包裝,分別跑本版與起點 385eaa98 的 `lumos search foo`
```
--- 本版的 git 呼叫:
rev-parse --local-env-vars
--- 起點版 git 呼叫:
(空)
```
1. `main()` 一開頭就自己設了 `GIT_NO_REPLACE_OBJECTS` 與 `GIT_GRAFT_FILE`(約 117283 行)。
2. 所以 `_ledger_inherited` 裡「沒有 GIT_ 開頭的變數就不問」這條捷徑永遠不成立。
3. `_evidence_gate` 對每個找到的工作樹根都呼叫 `_evidence_tree`,它在判斷是否稀疏之前就先算 `unset`。於是每支指令、完整工作樹也一樣,都跑一次 `git rev-parse --local-env-vars`,而且沒有時間上限。
4. 這違反 S1「系統應不開任何 git 程序就判定沒有東西要補」。新筆記 [[Systems/審查證據補取]] 寫的「完整的工作樹不會多開任何 git」也不成立。
5. `t_evsp_full_tree_no_git` 只直接測 `Tree`,沒走入口,所以照樣綠。
6. 實際代價很小,每支指令多一個子程序;等級依「破壞驗收條款」判。修法:`unset` 延到 git 包裝第一次真的被叫時才算。

## F3 S13 的守衛擋不住「新指令透過既有讀取函式讀證據,卻登記成不需要」
severity: major
blocking: 是
引句:「EVIDENCE_FREE = frozenset(f"{head.strip()} {name}".strip()」
file: `scripts/lumos:116969`
依據: repro: 在複本加一支 `loop peek`(呼叫既有的 `_fr_loop_dirs`),登記進 `EVIDENCE_FREE`,跑 `python3.14 scripts/test_lumos.py -k evsp_registry_guard`,再實跑新指令
```
10 passed, 0 failed
$ python3.14 scripts/lumos loop peek
rc=0          (沒有任何輸出;版本庫裡有 550 個 code- 迴圈資料夾)
```
1. S13 寫「把會讀證據的指令登記成不需要,系統應讓測試變紅」。
2. 函式名單只認函式本體裡的字面字串。新指令只要呼叫 `_fr_loop_dirs`、`_retro_dir`、`_report_reader` 這類已在名單上的函式,名單就不變。
3. 登記對照只看「有沒有登記」。`ran == set(needs)` 只管 `EVIDENCE_NEEDS` 裡的指令,兩版比對清單也不會包含新指令。
4. 結果是測試全綠,稀疏工作樹上新指令安靜回空答案、離開碼 0。這正是本功能要擋的事。
5. 計劃寫明「不用呼叫圖自動推」,是知情的取捨;但 S13 的字面承諾比實作能做到的大。要嘛收窄條款並寫明這個缺口,要嘛讓守衛多查一層:`EVIDENCE_FREE` 指令的處理函式不得直接呼叫名單上「靠迴圈編號登記」的讀取函式。

## F4 精簡版帶著入口把關,卻沒帶補取模組
severity: minor
blocking: 否
引句:「跑 lumos update 把工具檔更新成同一版;從還沒有這個模組的舊版更新上來要跑兩次。」
file: `scripts/lumos:117165`
依據: repro: `python3.14 scripts/slim-gen.py --outfile …/slim/scripts/lumos`,再用不含 git 的 PATH 跑產物的 `search foo`
```
擋下:…/nog 問不到有沒有審查證據沒取出,負責補取的模組卻用不了(配套檔缺少或不是一般檔案:evidence_sparse.py)。
  跑 lumos update 把工具檔更新成同一版;從還沒有這個模組的舊版更新上來要跑兩次。
rc=2
```
1. 產物保留了 `_evidence_gate`,但交付包的 `scripts/` 只有 `lumos`,所以永遠走 `_evidence_gate_no_module`。
2. 精簡版每支指令都會多跑一次 `git ls-files`。
3. 找不到 git,或 git 超過 20 秒時,連唯讀的 `search` 都擋下。在有證據沒取出的工作樹上也一律擋下。
4. 訊息叫人跑 `lumos update`,但精簡版的更新拿不到這支模組,沒有出路。實際會遇到的人應該很少。

## 證據包逐筆判讀
- 誤報: E3506760ea913 理由:`time.sleep(0.1)` 是一次性命令列工具等檔案鎖的輪詢,有 60 秒上限。
- 誤報: E0b6483d54831 理由:併發類在本 repo 判範圍外,每支指令一個程序,模組層狀態在入口清掉。
- Eb67ca222e0db:複雜度警告屬實(位置在 `_evidence_fetch` 一帶),沒有行為問題,不另立發現。
- Efd5da2dd1c6e(事件迴圈不適用):同意。
- E876b46d7022a(外呼不適用):大致同意。部分複製的版本庫補取時 git 會連遠端,而且沒有時間上限;計劃已寫明,不立發現。

## 固定席筆記逐條
- lumos-cli-read(search 濾掉 superseded 的合約):不影響。搜尋邏輯沒改,入口只在標準錯誤多印字或提早擋下。
- design-loop(處置閘第五步):不影響。條款綁定讀計劃與測試索引,不讀證據,`loop status` 與 `loop next` 有登記。
- guard-kill(離開碼優先序、`--json` 單行):不影響成功路徑。補取訊息只走標準錯誤。
- bound-tests-gate:不影響。`code-loop check` 在掛鉤名單裡,擋下回 1。
- lumos-cli-lifecycle(重注入保留區塊外內容):不影響。只在工具檔清單多一支,重注入邏輯沒改。
- pitfalls-code-loop、loop-convergence-recording:帳本格式與寫法沒改,稀疏工作樹上多了一次讀帳。
- Issues/vendored 測試套件在消費端假紅:本次把樣本改到 `scripts/test_fixtures/`;這點我沒有在消費端實跑。
- 其餘只列名的節點:沒有逐篇打開讀。
- 尾端沒有「這次新增的殘留」段,也沒有帶殘留徽章的合約行。

## 驗證範圍
- 我只跑了 `-k evsp_registry_guard`(在改壞的複本上),沒有跑全套或其他子集。
- 自己的臨時目錄已照指定那一行刪掉。

結束
