severity: minor

原問題已修好:在附加工作樹的掛鉤裡讀別的 repo 的帳,修前誤擋,修後讀得正確。另有兩條 minor,都不擋推送:一條是這次修補造成的少見退步,一條是同類情況裡沒修到的地方。

## F1 只靠環境變數找得到儲存庫時,少分段不再被發現

severity: minor
blocking: 否
引句:「return tuple({"GIT_INDEX_FILE", *(k for k in os.environ if k not in keep)})」

依據與重現:
- **配置**:臨時 repo 啟用分段帳並提交一個分段,把 `.git` 搬到工作目錄外,只用 `GIT_DIR` 和 `GIT_WORK_TREE` 指它,再刪掉那個分段。
- **指令**:帶著這兩個變數跑 `lumos ledger cat canary --repo <該目錄>`。
- **結果**:修前 rc 2,報「git 裡有、磁碟上沒有 1 個分段」;修後 rc 0,什麼都不說。
- **原因**:兩個變數被拿掉後,`_ledger_index` 回 `"nogit"`(該目錄沒有 `.git`),缺檔比對整個跳過。`_ledgers_damage` 只擋 `None`,所以處置閘這類會放行的入口也不會擋。這一段是讀碼推得的,我實跑的只有 `ledger cat`。

攻擊路徑:
- **誰**:使用這種「工作目錄沒有 `.git`」配置的人,或照常操作的 AI。
- **從哪**:帶著這兩個變數的 shell 或掛鉤裡讀帳。
- **送什麼**:一次誤刪分段。
- **拿到什麼**:缺分段檢查被意外走過。

影響面很窄:`git init --separate-git-dir` 會留下 `.git` 檔,不受影響。這種配置下 `ledger enable` 也會說不在 git 裡,所以只有先啟用、後改配置才遇得到。

歸因:有證據的修復回歸。

## F2 `ledger check` 在別的 repo 的掛鉤環境裡,比到掛鉤那個 repo 並回報沒事

severity: minor
blocking: 否
引句:「sa, sb = (_range_start_sha(root, a) if a else None), _lens_full_sha(root, b or "HEAD")」

依據與重現:
- **配置**:repo b 的最後一個提交刪掉一個分段。
- **指令**:`lumos ledger check --repo b --diff HEAD~1..HEAD`。
- **不帶變數**:修前、修後都是 rc 1,列出少掉的分段。
- **帶 a 的 `GIT_DIR` 和 `GIT_INDEX_FILE`**:修前、修後都是 rc 0,印「✓ 這段範圍裡沒有動到已經寫好的紀錄」。
- **原因**:`_range_start_sha`、`_lens_full_sha`、`_ledger_tree`、`_nodehome_cat_blobs` 沒有清掉繼承來的變數,`HEAD` 在 a 裡解析。
- **筆記有誤**:`Systems/分段帳` 新增的 PITFALL 寫「[不適用:拿提交編號讀帳的那條路,版本與儲存庫由呼叫端一起給]」。用 `HEAD~1` 這種符號版本時,這句不成立。

攻擊路徑:
- **誰**:照常操作的 AI 或使用者。
- **從哪**:repo a 的掛鉤裡呼叫 `lumos ledger check --repo b`。
- **送什麼**:git 自動帶給掛鉤的 `GIT_DIR`。
- **拿到什麼**:竄改比對假性通過。

`ledger check` 是手動指令,只給人看。推送前走的 `code-loop check` 是同一個 repo,不受影響。

歸因:有證據的原有漏查(修前、修後結果相同;指令本身是這條分支新增的)。

## 逐類

- **①提示注入:已看,無。** 新訊息裡回顯的分段檔名受格式正規式限制;`ledger check` 印的路徑有清洗與引號處理。
- **②讀寫與執行越界:已看,無。**
  - `docs/.ledger` 是捷徑時,`enable` 和寫入會先被 `_format` 擋下;`cat` 不跟捷徑。
  - `governance/` 腳本用清單參數起子程序,沒有 shell 插值。
  - 凍結 patch 的新增行掃過密鑰與信箱,只有測試裡的假帳密(`example.invalid`)。
- **③非刻意繞過:** 見 F1、F2。

## 三問

**① 原問題修好了嗎?有。**
- 在 repo a 與它的附加工作樹裝 `pre-commit`,掛鉤裡讀 repo b 的帳,並用 `git commit -- <路徑>` 提交。
- 附加工作樹(掛鉤帶 `GIT_DIR`):修前報少了 a 的分段並擋下;修後 rc=0,印出 b 的舊帳與分段。
- 主工作樹(只帶 `GIT_INDEX_FILE`):兩版都正確。
- 修後版跑 `python3.14 scripts/test_lumos.py -k t_lsplit`:256 passed, 0 failed。
- 我只實跑了提交掛鉤,沒有實跑推送。

**② 正常、錯誤與相鄰路徑仍成立嗎?除 F1 外成立。**
- 修後在 `GIT_DIR` 加 `GIT_INDEX_FILE`、加 `GIT_WORK_TREE`、加 `GIT_COMMON_DIR`、不存在的 `GIT_DIR`、`GIT_CONFIG_COUNT` 這幾組下,`ledger cat` 都 rc 0 且讀得到分段。`GIT_CONFIG_COUNT` 這項只證明沒弄壞,沒有驗設定值確實生效。
- 「真的少分段照樣擋」與「不在 git 裡的資料夾」由 `-k t_lsplit` 裡的案例涵蓋,全過。
- 沒有 `GIT_` 變數時不多開 git。有任何一個(例如 `GIT_EDITOR`)時,每次問 git 前多開一次 `rev-parse`;速度我沒量。
- 寫帳、忽略規則、頂端紀錄、`enable` 這幾處 git 呼叫都已帶清單。沒帶的是提交版那條路(見 F2),以及 doctor 裡兩處只印提醒的 `_gov_ledger_ignored`。

**③ 同一案例修前、修後:** F1 是修前 rc 2、修後 rc 0;F2 兩版都是 rc 0。

## 固定席節點

我只用關鍵字抽看了這些節點的 `★INVARIANT★` 與 `RULE:` 行,沒有逐篇讀全文。修補只改讀寫帳問 git 時帶的環境變數,我判斷下列各篇都不會被破壞。

- **Issues**:`code-loop守衛main-direct盲區`。
- **Systems(一)**:`autonomous-iteration-loop`、`bound-tests-gate`、`審查帳離線統計`、`lumos-cli-read`、`guard-kill`、`pitfalls-code-loop`、`cross-family-audit`、`測試假綠形態`、`loop-convergence-recording`、`design-loop`、`lumos-cli-lifecycle`、`授權與歸屬`。
- **Systems(二)**:`reversibility-governance-ledger`、`測試執行器`、`risk-tiered-review`、`arch-alignment-lens`、`test-quality-handbook`、`anchor-integrity`、`lumos-refcheck`、`cochange-guard`、`check-r-guard`、`lumos-deinit`、`check-t-sentinel`、`節點範圍與索引守衛`。
- **Systems(三)**:`doctor-irreversible-hint`、`canary-audit`、`slim-get-一行安裝`、`slim-install-安裝器`、`slim-uninstall-一行卸載`、`core-invariant-baseline`、`judge-severity-gate`、`規格閘`。
- **Projects(一)**:`推送前一次列出全部擋下原因`、`回頭重讀指紋不因主線前進失效`、`逃逸自動記`、`派工鏡頭可指定目標repo`、`規格閘不把不做節的詞算進風險`、`審查收斂規則`、`雙向門放行`、`前端知識與風險詞`、`規格落成可驗收條件`、`末輪修補複看`。
- **Projects(二)**:`撤掉不做清單不算風險`、`推播附一句重點`、`引用座標依實際換行`、`異常派工單回報輸入錯誤`、`公開精簡版_實作計畫`、`帳本拆成分段檔`、`code側刪除傳播守衛_實作計畫`、`CSharp誠實層_沒檢查要講`、`卷證壓縮存放與凍結排除卷證`、`test-layers軟提醒_實作計畫`、`治理帳例行紀錄分流`。

## 讀到什麼程度

- **修補差異**:全部讀完。
- **`scripts/lumos`**:讀了 patch 的增刪行;大部分行截到約 220 字,沒有逐段看上下文。
- **`governance/` 腳本、推送掛鉤、`test_autonomous_loop.py`**:讀完。
- **`scripts/test_lumos.py`**:新增部分沒有逐行讀,只用關鍵字搜了子程序、shell、環境變數、路徑與憑證,並看了幾處 `shell=True`。
- **筆記、手冊、架構文件**:讀了新增行,每行截到 130 字。
- **帳本 jsonl、兩份 `verdict.json`、`reread-verdicts`**:只做密鑰、信箱、注入字樣的正規式掃描,沒有通讀。

## 給編排者

- 主工作樹多了一個未追蹤檔 `docs/.ledger/kill/20261223T171954058858Z-4a33d723.jsonl`(01:19 的 `guard kill` 紀錄)。我沒有在主工作樹跑過 `guard kill`,所以沒動它。
- 我自己的臨時目錄已刪。中途有一條我自己寫錯、卡在等標準輸入的背景指令,已用 TaskStop 停掉。

模型 ID:claude-sonnet-5-6
