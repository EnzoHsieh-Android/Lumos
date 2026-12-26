severity: minor

沒有找到第二種做法或跨層直呼。有 2 條 minor,都在 `evidence check` 與其他推送閘的錯誤處理、記帳不一致。

## 三問

**1. 分層與依賴方向:一致。**
- **推送前掛鉤:** 新的「證據大小」段寫法照介面契約那一段(`scripts/hooks/pre-push` → `lumos evidence check` → 依回傳碼 1、128 以上、其他分流)。它也登記進了 `_PUSH_GATES`、`_PP_REF_GATES`、「中斷就停」清單與 `_KNOWN_GATES`。
- **設定讀取:** 沒有另寫一套。`_ss_cfg_*` 與 `_ss_settings` 加了 `key`、`name` 參數共用。
- **git 呼叫與鎖:** `scripts/evidence_sparse.py` 仍不匯入主程式,git 走注入的 `_evidence_tree` → `_lens_git`(`scripts/lumos:118847`)。讀取鎖沿用同檔的 `_Lock`,只加了共享模式。
- **雲端步驟:** 補 `origin/HEAD` 的寫法跟 `.github/workflows/ci.yml` 的 drift、reread 兩步逐字同型。
- **掛鉤:** `post-checkout` 用既有的 path-clean 與 python-launcher 共用段,再叫 lumos,分層跟其他三支相同。
- **不算 finding:** `pre-commit`、`pre-push` 的舊提交檢查是 shell 裡直接 `exit 1`,不進彙總、不記帳。它跟握手、找不到 Python 一樣屬前置條件。

**2. 命名與錯誤處理:大致一致,有兩處例外(F1、F2)。**
- 命名前綴 `_es_`、`cmd_evidence_*`、「擋下:」與「提醒(只提醒模式,不擋)」開頭、用法錯回 2、擋下回 1,都跟鄰居一致。
- `python-idioms` R5 要求外呼設逾時。會改工作區的 git 步驟刻意不設,附了理由,跟同檔既有的 `_add` 相同。

**3. 第二種做法:沒有成立的。**
- ⚠ `cmd_evidence`(`scripts/lumos:73223`)用模組的 `find_root(os.getcwd())` 找根,slim、fetch、clone 也沒有 `--repo`。鄰居指令與同組的 `evidence check` 用 `_anchor_repo_root(repo)`(`scripts/lumos:48586`)。`find_root` 是補取入口本來就在用的,所以不列 finding,交編排者判。
- `_SOURCE_ONLY_HOOKS` 是新的排除清單。`_VENDORED_TREE_DIRS` 只有卸載在逐檔走,看不到可沿用的既有機制。

## F1 `evidence check` 沒有鄰居那層最外層例外分類,模組配不起來時只提醒模式也會擋推送
severity: minor
blocking: 否
引句:「except (ValueError, _evidence_module().Unavailable) as e:    # ValueError=模組跟主程式配不起來」
依據: repro: 在暫存資料夾複製 `scripts/lumos` 與 `scripts/evidence_sparse.py`,後者尾端多加一行讓指紋不合;小 repo 設 `review_evidence.gate=warn`,跑 `lumos evidence check --diff 000…0..HEAD --push-remote origin --pushed-ref refs/heads/feat --repo <小 repo>`
```
  File ".../tool/scripts/lumos", line 73176, in _es_judge
    except (ValueError, _evidence_module().Unavailable) as e:    # ValueError=模組跟主程式配不起來
  File ".../tool/scripts/lumos", line 118840, in _evidence_module
    raw = _bundle_read(path, _EVIDENCE_DIGEST)
  File ".../tool/scripts/lumos", line 119074, in _bundle_read
    raise ValueError("配套版本不一致:" + path.name)
ValueError: 配套版本不一致:evidence_sparse.py
rc=1
```
- **問題:** `except` 的元組本身又呼叫 `_evidence_module()`,丟 `ValueError` 時這一行再丟一次,註解宣稱接得住的情況其實接不住。結果是 traceback、rc 1,掛鉤當成擋下,不管 gate 是 warn。
- **跟鄰居的差別:** `_ss_guarded`(`scripts/lumos:72589`)與 `cmd_contract_diff` 都有最外層分類。還不知道閘有沒有開就回「沒檢查」,只提醒模式不擋。
- **觸發條件:** 專案開了閘,而且模組跟主程式版本不合,較少見。
- **修法:** 先在 `try` 外取模組並單獨接 `ValueError`,照 `mode` 決定回 1 或 0;或比照鄰居加最外層分類。
- ⚠ 依共用說明「做出錯的行為」的標準,編排者可考慮升級。我照架構席的錨(錯誤處理不一致)列 minor。

## F2 放寬延後沒記治理帳,照主線設定擋下時也沒說明原因
severity: minor
blocking: 否
引句:「提醒:這次推送把{_ES_NAME}從 {cfg['relax'][0]} 改成 {cfg['relax'][1]},照改之前的判」
依據: file: `scripts/lumos:72675`
- **記帳:** 秘密掃描(`scripts/lumos:72675` 起)與介面契約差異(`scripts/lumos:73395` 起)遇到 `cfg["relax"]`,推送模式都會記一筆 `relax-deferred`。`cmd_evidence_check` 只印提醒,帳上看不到有人在同一次推送裡放寬這道閘。
- **說明:** 兩個鄰居在 `cfg["by_main"]` 時會印「這條分支自己的設定沒開(或比較鬆),這次照遠端主線的設定判」。新指令沒讀 `by_main`,分支設成 off 的人被擋下時看不出原因。
- **修法:** 補上 `relax-deferred` 記帳與 `by_main` 那一句。

## 圖譜固定席筆記

我只從 diff 的架構面判,沒有逐篇打開筆記,也沒有跑合約綁定的測試。
- **bound-tests-gate、guard-kill:** 掛鉤只加一段閘與前置檢查,`code-loop check`、`guard kill` 的回傳碼路徑沒有被改,看不到破壞合約的地方。
- **lumos-cli-read:** `search` 的過濾沒動。
- **lumos-cli-lifecycle:** re-inject 沒動;卸載多了跳過 `post-checkout`。
- **審查證據補取:** 模組仍由主程式注入 git 與開鎖,指紋已更新,分層沒變。F1 落在它的「模組配不起來」路徑。
- **pitfalls-code-loop、code-loop 守衛盲區、每支檔有家:** 相關判定段沒改,只改了掛鉤註解與閘數。
- **其餘只列名的節點:** 沒有判。

表態 `py-external na` 說讀取類 git 帶逾時、會改工作區的步驟不設逾時,跟我讀到的 `_step`、`clone`、`grown` 一致。

我的暫存資料夾 `/tmp/lumos-seat-work/code-新工作區自動瘦身/架構對齊-sonnet` 已刪,repo 沒有改動。

不對齊共 2 條,其中 major 0 條。最高等級 minor,blocking 0 條。
