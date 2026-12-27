severity: minor

本輪 4 條發現,全部是 minor、不擋。我沒找到會讓沒放行的命中變成放行、或讓狀態檔把沒掃完的頂端記成掃完的輸入。

## F1 命中全部放行過、補掃又回「不認得旗標」時,從放行變成擋
severity: minor
blocking: 否
依據: repro: `TMPDIR=<臨時目錄> python3.14 probe.py <版本目錄>`。用測試檔的假工具與假倉庫:造一筆命中,把它的指紋塞進放行表,再讓 `_ss_multiline` 丟 `_SsUnchecked(kind="too-old")`。
```
修前 8b52e02d:A0 放行過、正常掃 rc=0;A1 放行過+不認得旗標 rc=3「沒檢查…不擋」;A2 沒命中+不認得旗標 rc=3
修後 f903249e:A0 rc=0;A1 rc=1「擋下…1 筆命中還沒放行」「這次沒有一筆算得出指紋」;A2 rc=3
```
引句:「if isinstance(e, _SsUnchecked) and not hits:」

1. 位置:`scripts/lumos` 的 `_ss_scan`,外層的 `except Exception`。
2. `not hits` 把放行過的命中也算成有命中。`_SsUnchecked` 不被內層的 `except _SsNotScanned` 接住,所以算指紋整段跳過,放行過的那筆認不出來,被列成「還沒放行」。
3. 後果:
   - 專案沒開 `require_tool` 時,本來放行的推送會被擋。
   - 重推仍是同一個錯,畫面那句「處理好再推一次就認得」要先換工具才成立。
   - `_SS_INSTALL_NOTE` 那行安裝說明也不再印。
4. 觸發條件很窄:工具版本要過 8.21.0 的檢查,資料夾模式卻回 126。我不知道現在有哪個版本會這樣,所以列 minor。
5. 建議:內層也接 `_SsUnchecked`,照常算指紋;全部放行就把原本的例外往外丟。
6. `t_secret_scan_hit_then_unchecked` 只測「有未放行命中」與「零命中」兩種,沒測全部放行過。
7. 歸因:有證據的修復回歸(上面兩版輸出)。

## F2 同檔同行的命中,清單先後與提交順序仍然照工具回報順序
severity: minor
blocking: 否
依據: repro: 同一支 probe。兩筆提交各在 `conf/app.env` 第 1 行放不同的假權杖,命中順序正反各跑一次;另一組放同一個值。
```
修前 8b52e02d 與修後 f903249e 都是:
不同值:兩次清單先後對調(B same list? False)
同一值:「提交 545367ad、11d32761」對上「提交 11d32761、545367ad」(修後輸出)
```
引句:「return sorted(out, key=lambda g: (g["file"], g["start"], g["end"], g["rule"]))」

1. 修補要求 6「命中清單每次順序相同」只做到一半。
2. 排序鍵四欄全相同時(同一行的鑰匙在不同提交換過值),穩定排序會保留工具回報的先後。這種組合超過 20 筆時,每次列出的仍是不同幾筆。
3. 組內的 `commits` 沒排序,所以畫面的前 5 筆、`--json` 的 `commit`(取第一筆,證據包也用它)每次可能不同。
4. `t_secret_scan_hits_sorted` 只用一筆提交、三個不同位置,抓不到。
5. 不影響擋或放行,指紋集合不變。
6. 歸因:有證據的原有漏查(兩版同樣結果)。

## F3 接主線後,證據大小上限那段設定也開始驗 require_tool(be-api-compat)
severity: minor
blocking: 否
依據: repro: `m._ss_cfg_parse(raw, "review_evidence", "證據大小上限")`,分別在主線與合併結果跑。
```
raw = {"review_evidence":{"gate":"block","require_tool":"no"}}
  主線 26da1c538:('block', None, None, None)
  f903249e:(None, None, 'review_evidence.require_tool 要是 true 或 false', None, False)
raw = {"review_evidence":{"gate":"block","require":true}}
  主線 26da1c538:('block', None, None, None)
  f903249e:('block', …, '提醒:… review_evidence 段裡有 require(是不是要寫 require_tool?);寫錯的鍵不算數', False)
```
引句:「require = blk.get("require_tool", False)」

1. 主線的共用讀法原本給 `_es_settings` 用,不認 `require_tool`。合併後它也套到 `review_evidence` 段。
2. 後果:
   - 那一段寫了非布林的 `require_tool`,整版變成讀不懂。若其他版本都沒開,推送會以「讀不懂」被擋。
   - 寫了相近的鍵,會建議使用者改成一個這道閘根本不用的鍵。
3. 需要有人在那一段寫這種鍵才會發生,所以列 minor。
4. 建議:只在 `key == _SS_CFG_KEY` 時驗與提示 `require_tool`。
5. 歸因:有證據的修復回歸(接主線解衝突造成)。

## F4 Windows 檔名防護的測試沒守住實際呼叫用的預設值
severity: minor
blocking: 否
依據: rule:Projects/Lumos自己打開秘密掃描_計劃#S45
引句:「def _ss_rel_ok(rel, sep=os.sep):」

1. 把預設值改成 `sep="/"`,`t_secret_scan_rel_ok_windows` 照綠,因為它兩種 `sep` 都明寫傳入。
2. 實際兩個呼叫端 `_ss_ml_rel`、`_ss_put_probes` 都用預設值,改壞後 Windows 上的防護就沒了。
3. 這條是讀碼判定,沒有實跑變異。
4. ⚠ 照分級表字面,「修補宣稱要擋的錯沒被測試守住」可算 major。我判 minor,理由是這個改壞在有測的平台上行為完全相同,不像順手會改出來的。收貨端可改判。
5. 建議:加一行斷言 `_ss_rel_ok.__defaults__ == (os.sep,)`。
6. 歸因:未判定(修前沒有 `sep` 參數)。

## 固定席、證據與角色卡
1. 固定席節點:派工附註寫這次沒附,沒有可逐條回答的。
2. pitfalls 六筆:
   - 誤報: E85adb2447aae, E407ece2247d2, Ea9c8597a6213, E3aca3ab1d6b4 理由:開檔都在 `with` 裡。
   - 誤報: E9e5aef09c6f0 理由:`_ss_git_stream` 的輸入檔同樣在 `with` 裡。
   - 誤報: E47d03a0f6c36 理由:`_SS_PUBLIC` 是單一程序進出時設回的開關,併發不在範圍。
3. 已放行的密鑰命中:沒有逐筆開檔核,不下判斷。
4. be-api-compat:`_ss_cfg_parse` 回傳改成 5 欄,我 grep 到的呼叫端都對得上;段落參數的副作用見 F3。
5. be-authz:這次沒有端點或資料授權路徑,不適用。

## 三問

**① 原問題的修復有何行為證據?**

版本以 `git rev-parse HEAD` 核過:修前 8b52e02d、修後 f903249e。兩版跑同一支 probe,程序都正常結束,下表的 rc 是掃描回傳值。工具是測試檔的假 gitleaks。expected 出自修補鏡頭的要修清單。

| claim | input | expected | 修前 | 修後 |
|---|---|---|---|---|
| 1 命中後出錯仍列出 | `_ss_read_big` 丟 OSError(28) | rc=1、有清單 | rc=1、只有內部錯誤、無清單 | rc=1、有清單 |
| 1 部分指紋 | 兩筆命中,算第二筆時丟 OSError | 兩筆列出、一個指紋 | 無清單 | 有清單、1 個指紋 |
| 2 證據包開頭 | hits 1 筆、`unfinished=1` | 不寫掃完 | 「掃完,1 筆命中」 | 「沒掃完,已抓到 1 筆命中」 |
| 3 看開頭時 git 失敗、無命中 | `_ss_stream_picks` 對非空清單丟非逾時錯 | rc=1 | rc=0、「還沒看」 | rc=1、「git 失敗」 |
| 3 看開頭時 git 失敗、有命中 | 同上,一筆命中 | 列命中並講 git 失敗 | rc=1、沒講 git 失敗 | rc=1、有指紋、講 git 失敗 |
| 3 時間到、無命中 | 同上但 `timed_out=True` | rc=0、還沒看 | 相同 | 相同 |
| 3 時間到、有命中 | 同上 | rc=1、有指紋、不算逾時 | 相同 | 相同 |
| 5 反斜線與冒號 | `_ss_rel_ok`,`sep` 傳反斜線 | 拒、拒、收 | 沒有 `sep` 參數 | False、False、True |
| 6 順序 | 同檔同行兩筆 | 兩次相同 | 不同 | 仍不同(F2) |

case_source 是我的臨時 probe,跑完已隨臨時目錄刪除。要修 4(沒指紋時的出路)在 F1 的 A1 輸出看到文字,修前沒有對照。要修 7 只驗了讀法與呼叫端,結果見 F3。

**② 正常、錯誤與相鄰路徑是否仍成立?**

1. 放行過、掃得完仍是 rc=0;零命中加不認得旗標仍是 rc=3(F1 的 A0、A2,兩版相同)。
2. 以下是讀碼結論,沒有實跑:
   - 有未放行命中但沒掃完時,狀態檔傳 `tip=None`,不記為掃完。
   - 沒有未放行命中時直接往外丟,同樣不記。
3. `wide` 改成 `stale and not rest`:我在過期參照加「前面掃過一個頂端」的案例看到 `wide=False`,提示裡仍帶 `git fetch --prune`。這種情況逾時時不再附那句整段歷史的解法;我不另列發現。
4. `_ss_main_requires` 與 `_ss_settings` 三版合併:參數與欄位索引讀碼對得上,`cand` 改名後不再蓋掉 `name`。
5. 介面契約閘:它用自己的設定讀法,只讀碼與 grep,沒實跑。

**③ 新發現的案例修前、修後各是什麼結果?**

- F1:修前 rc=3,修後 rc=1。
- F2:兩版都不穩定。
- F3:主線忽略該鍵,合併後判讀不懂。
- F4:修前沒有對應的參數。

**未驗範圍:** 沒跑任何測試、沒跑真 gitleaks、沒有 Windows 機器、沒跑 `--ci` 路徑,文件與圖譜改動沒逐句核。不保證整體沒有回歸。

自己那層臨時目錄已用指定的字面指令刪除,沒在 repo 根做任何寫入的 git 操作。

模型識別:claude-sonnet-5-6
