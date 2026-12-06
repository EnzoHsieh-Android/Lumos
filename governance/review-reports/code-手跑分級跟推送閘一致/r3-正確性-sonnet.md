severity: minor

## F1 提示說「擋不擋這些告警由新增告警閘判」,但閘根本不掃的檔也印這句,測試用字面黑名單放過
severity: minor
blocking: 否
引句:「推送前擋不擋這些告警由新增告警閘判,跑 lumos lint-new --diff " + _kill_esc(diff_range) + " 看它怎麼判」
審材外佐證:``file: `/Users/enzo/harness/lumos-tier-sync/scripts/test_lumos.py:17250` ``(同檔 `t_tier_lint_only_matches_codeloop_check` 的黑名單,新增行在 `scripts/test_lumos.py` 的 `one()` 內)

失敗場景:
- 本輪修補要消掉的是「提示替閘講它會判」。新句子換了措辭,語意還是「這些告警歸閘判」。
- 只改測試檔,或只改 `governance/review-reports/` 底下的檔(閘不掃),手跑 pitfalls 仍印這句。
- 照句子跑 `lumos lint-new --diff HEAD~1..HEAD`,閘回「這次沒有檢查,是刻意的:這次改動沒有要掃的程式碼檔或依賴宣告檔(狀態 no-files)」,rc0。
- 讀的人會以為有人判了,實際沒有。
- 測試用 `not any(w in out for w in ("另外判","只提醒","沒有人判","原有的告警"))` 擋這類話。
- 現在的句子剛好不含這四個詞,所以通過。把句尾改成「推送前一律由新增告警閘擋下」,黑名單照樣不紅。
- 這個說法算輕微:「擋不擋由閘判」字面成立,因為閘判了不掃。但它仍給人「閘有看這些告警」的印象。

重現(臨時 repo,假檢查工具對新增行報 1 條,宣告帶 `{LINT_FILES}`,只改 `tests/test_a.py`):
```
pitfalls --diff HEAD~1..HEAD  → 檢查工具報的 1 條不算進分級(…);推送前擋不擋這些告警由新增告警閘判,跑 lumos lint-new --diff HEAD~1..HEAD 看它怎麼判
lint-new --diff HEAD~1..HEAD  → 這次沒有檢查,是刻意的:…沒有要掃的程式碼檔或依賴宣告檔(狀態 no-files) rc=0
```
`governance/review-reports/x/helper.py` 的情況輸出相同。

歸因:有證據的原有漏查,不是修補造成的。
- 修前 5b762056 的措辭是「另外判」,同樣會誤導。
- 這輪把措辭換成不含黑名單字的版本,語意沒變。
- 兩版查證:對 5b762056 版與修後版跑同一個臨時 repo(`pitfalls --diff HEAD~1..HEAD`),都印出「由…閘判」類句子。修前版後半句依模式切換,但預設 block 模式下兩版對測試檔的說法等價。

## 配對案例(repair 與 preserve 分開報)
所有結果都在臨時 git repo 用假檢查工具實跑,對照三版:原始 2263c81cf(orig)、修前 5b762056、修後 48b27b24(new)。

- repair-1:大致成立,留 F1 殘餘。
  - 測試檔與 `governance/review-reports/` 的現場,hint 已不含「另外判」「只提醒」「沒有人判」。
  - 句尾仍有 F1 的語意問題。
- repair-2:成立。
  - 程式碼裡已經沒有讀閘模式的路徑(`_lint_new_config`、環境變數都拿掉)。
  - 提示與閘的模式無關,不會說反話。
- repair-3:成立。
  - 在 m7 臨時副本把 `" + _kill_esc(diff_range) + "` 拿掉,測試的 ①②③「人讀輸出…指向 lumos lint-new」三條紅。
  - 在 `/tmp/.../exp/r1` 與 `r3` 照抄 hint 的指令跑得動:r1 回「擋下 … 1 條新增告警」rc1;r3 回 no-files rc0。
- repair-4:未判定。
  - 單跑量到 61.8s 與 70.3s,輸出仍印「餘裕 3x ⚠ 餘裕不足 3 倍」。
  - 當時機器 load average 約 10 到 12(別的會談在跑),不是安靜環境,不能證明修補沒達標。
  - 判定由 `scripts/test_lumos.py:51590` 的 ratio<3 觸發,只是警告,不擋。
- repair-5:成立。
  - 回傳 list,呼叫端 `for _ln in _pitfall_lint_not_in_tier_lines(...)` 逐行印,與 `_pitfall_tier_review_lines` 一致。
- preserve-1:成立。
  - 只有未帶佔位的宣告時,新版 pitfalls 仍判 high,`lint_not_in_tier=0`,人讀輸出沒有「不算進分級」行。
  - 一條帶佔位、一條不帶的混合宣告,判 high、`n=1`。
- preserve-2:成立。
  - ① 產品碼 `{LINT_FILES}`:orig=high,new=standard,`--no-lint`=standard,check=standard。
  - ② 只改測試檔:orig=high,new=light,`--no-lint`=light,check=light。
  - ③ 逗號佔位 `{LINT_FILES_CSV}`,另造含 merge 的歷史,範圍用 `feat...main`、`HEAD~2..HEAD`、sha..sha:new 都是 standard,與 check 一致。
- preserve-3:成立。
  - 對不齊(工作目錄多一個未追蹤檔 junk.txt):印出「含改到的檔裡原有的告警」。
  - `--json` 只輸出一行,可解析,`filtered=false`。

## 三問
1. 原問題修復效果:有行為證據。
   - 同一段改動,orig 手跑 high、check standard。new 手跑 standard、check standard。
   - 三種形狀都是這樣(見 preserve-2)。
   - 帶 `--no-lint` 的 check 路徑沒動。
2. 正常、錯誤與相鄰呼叫路徑是否仍成立:成立。
   - 所有推送閘呼叫端(`scripts/hooks/pre-push:592`、`:604`、`:751` 與 `scripts/lumos:88207`、`:88362`)都帶 `--no-lint`,所以不受影響。
   - `loop capture-counts`(`scripts/lumos:21837`)用 `no_lint=False` 收割命中,claims 仍完整列出,不受影響。
   - 閘仍把重複的同規則告警當新增(造 BAD 行加一行,lint-new 擋下),沒有因為計數退化而把真問題放掉。
   - 現有測試 `t_pitfalls_lint_integration`(15 passed)、`t_pitfalls_lint_gets_the_changed_files`(12 passed)、`t_pitfalls_no_lint`(3 passed)全過。
3. 新發現同一案例在修前、修後各是什麼結果:F1 在 5b762056 與 48b27b24 都印「閘判」類句子,語意一樣。
   - 修前版的是「另外判」,修後版的是「擋不擋由閘判」。
   - 兩版對測試檔與簿記目錄的現場,閘都回 no-files。

## 重點審查項結果
- A:未發現本來會擋或本來會升 high 的情況被靜默放行。
  - 推送閘的行為沒有變,pre-push 與 check 都帶 `--no-lint`。
  - 手跑從 high 降成 standard 或 light 的,只限推送閘接得住的宣告。
  - 這是作者在 Issue 與 WHY 裡寫明的代價:閘設 warn 或 off,或改動檔落在測試路徑、簿記目錄、文件檔。
  - 宣告檔解析失敗或工具沒裝時,兩版都沒有 lint 命中,結果相同。
- B:手跑、`--no-lint`、check 一致,範圍包含三點、sha 對 sha、merge 歷史。
  - 唯一還不一致的是沒帶佔位的宣告,作者已記 REVISIT。
- C:計數與提示正確。
  - 對齊時只算新增行上的命中。
  - 對不齊時計入原有告警並照實講。
  - JSON 的其他讀者都用 `.get`。`--no-lint` 路徑本來就沒有 `lint_ran`,所以 `lint_not_in_tier` 缺席是一致的。
- D:逐分支改壞,測試都會紅:
  - 恢復「全算」:4 條紅。
  - 計數歸零:7 條紅。
  - 只認 `{LINT_FILES}`:3 條紅(③)。
  - 分級全部不算 lint:2 條紅(④)。
  - 拿掉對不齊句:1 條紅。
  - 永遠印提示行:1 條紅。
  - 拿掉 `--diff <範圍>`:3 條紅。
  - 前置斷言有成立,現場確實走到被測分支。
  - 測試拿 ① 的 check 分級比 ③ 是成立的:check 帶 `--no-lint`,不讀宣告,同一段改動只換佔位形狀。
  - 唯一抓不住的是 F1 的措辭改寫,因為測試用字面黑名單。
- 固定席筆記:
  - `Systems/pitfalls-code-loop`(含 d7、新增 WHY、改寫的 2026-09-18 KEY、REVISIT)與 `Issues/pitfalls與code-loop-check分級不一致` 的說法跟程式一致。
  - d7 明寫分級維持 `--no-lint`。
  - 測試檔與簿記目錄閘不掃,已由 no-files 實測印證。
  - 其他固定席節點(`bound-tests-gate`、`guard-kill`、`lumos-cli-read` 等)牽連的是檔案,沒有觸及它們的合約行為,判不影響。
- 角色卡:這份改動是 Python CLI 與測試,沒有前端或後端角色卡題適用,略過。

未驗範圍:
- repair-4 的安靜環境單跑時間。
- `LUMOS_SKIP_LINT_NEW=1`、`lint_new.gate=warn/off` 的實際閘輸出(作者刻意不講,我沒另造)。
- 超大檔案清單(逗號佔位批次切分)。

我沒有在任何既有工作樹跑 commit/reset/restore/checkout/switch/stash/branch。對 `/Users/enzo/harness/lumos-tier-sync` 只做了唯讀的 `git show 5b762056…:scripts/lumos` 與 `git show 2263c81cf…:scripts/lumos`,並在其中跑了 `-k` 子集測試(沒有跑全套)。所有 git 的 init、commit、branch、checkout、merge 只在我的臨時目錄 `/tmp/lumos-seat-work/code-手跑分級跟推送閘一致/正確性-sonnet/` 底下的臨時 repo 做,該目錄已照指令 `rm -rf` 刪除,刪前 `lsof` 無程序開著。

總結:最高等級 minor,共 1 條
