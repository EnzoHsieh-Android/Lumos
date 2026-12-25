severity: minor

## F1 補取被中斷後照提示「全部取回」,半截的證據檔會留下,之後沒人再清

severity: minor
blocking: 否
引句:「if not self._locked and os.path.lexists(self._git_dir / PENDING_NAME):」
file: `scripts/evidence_sparse.py:83`
依據: 本席實驗(見下);相關錯誤訊息在 `_why`,內容是叫人跑 `sparse-checkout disable`
歸因:有證據的原有漏查(這次修補只蓋到「仍在瘦身狀態」的情況)

攻擊路徑(③類,非刻意):
- **誰**:使用者本人,或照常操作的 AI。
- **從哪**:補取途中按 Ctrl-C(或程序被終止),接著手動跑 `git sparse-checkout disable`。
- **送什麼**:上一步留下的半截檔,加上 `.git/lumos-evidence.pending`。
- **拿到什麼**:「半截檔不能當成完整證據」這道守衛被走過。

1. `fetch` 先寫 pending 再跑 `_add`。`KeyboardInterrupt` 直接穿出去,不會走 `_undo_half`,要靠下一支指令清。
2. 下一支指令的清理寫在 `hidden()` 裡,而且排在 `if not self.sparse: return frozenset()` 之後。
3. 使用者若先全部取回,git 不會覆蓋磁碟上已存在的半截檔。之後 `sparse` 為假,pending 永遠沒人看,指令照讀殘缺內容,不出任何提示。
4. 緩解因素:`git status` 會顯示 `M`,看得到,所以只列 minor。

重現(在臨時小 repo;半截檔與 pending 是手工模擬中斷後的狀態,沒有真的按 Ctrl-C):

```
git sparse-checkout set --no-cone '/*' '!/governance/review-reports/'
printf 'line1\n' > governance/review-reports/L/a.md      # 版本庫那份是 3 行
printf '["governance/review-reports/L/a.md"]' > .git/lumos-evidence.pending
git sparse-checkout disable
--- after disable
line1
 M governance/review-reports/L/a.md
.git/lumos-evidence.pending 仍在
Tree(...):sparse False hidden set() fetch 0
```

同一案例的兩版結果:
- **修後(77e6006f)**:如上,半截檔留著。
- **修前(2a4f9855)**:舊模組沒有 pending 機制(`git show 2a4f…:scripts/evidence_sparse.py | grep -c pending` 得 0),留下半截檔的 git 步驟相同。這是由程式碼推得,沒有另外用舊模組跑這個情境。

建議:pending 的清理挪到 `sparse` 判斷之前(只看 pending 在不在);或讓錯誤訊息要人先跑一支 lumos 指令再 disable。

## 複看三問

**① 上一輪重大問題修好了嗎**

我沒讀上輪席報告,只照 `r2-behavior-cases.json` 抽驗。修後版本在我的瘦身複本裡跑。修前那次是把原始碼切回 2a4f9855、套上修後的測試檔。

| 案例 | 測試(`-k`) | 修前 | 修後 |
|---|---|---|---|
| a1、a2 | `evsp_dispatch_materials` | 2 過 2 紅(seat-check、canary 兩版結果不同) | 4 過 |
| a4 | `evsp_presence_uses_index` | 11 過 1 紅(drift scan) | 12 過 |
| a8 | `evsp_hook_says` | 紅 | 2 過 |
| a12 | `evsp_half_written` | 紅(UnicodeDecodeError) | 6 過 |
| a16 | `evsp_git_dir_with_space` | 紅 | 1 過 |

- 這五組在上表的案例範圍內有修復行為證據。
- a12 有上面 F1 的缺口。
- a3、a5、a10、a11、a15 我沒跑,未判定。

**② 修補有沒有弄壞別的行為**

- `evsp_unfetchable`(補不到就擋下):修前、修後都是 25 過。
- `evsp_deleted`(被人刪的檔不去補):修前、修後都是 2 過。
- 這兩次的「修前」用的是舊版自己的測試檔。
- 其他保留案例(兩版輸出相同、平行補取、舊版主程式退路、精簡版產生器)沒跑,未判定。
- 沒跑全套,不主張整體無回歸。

**③ 同一案例的前後結果**

F1 的結果寫在該條內。

## 資安三類逐項(只看修補那段)

**① 提示注入:已看,沒發現。**
- 掛鉤的重叫只把 stderr 寫進除錯紀錄,不接進派工詞。
- 代用的證據路徑是寫死的常數。

**② 讀寫與執行越界:已看,沒發現可利用的路徑。**
- `_undo_half` 只刪「索引裡列名、位在證據根目錄下、不是捷徑、內容是索引版本開頭一段」的檔,刪掉的位元組都能從 git 拿回。
- 它只檢查最末層是不是捷徑,中間資料夾是捷徑的情況我沒實驗。這是推論,刪到的也只會是版本庫內容的複本。
- 補取模組改用 `module_from_spec`,仍然只執行通過指紋核對的那份位元組,沒有走一般匯入。
- 控制字元擋寫取出規則的那道仍在(讀程式判斷,沒另跑)。
- 新增行裡掃密鑰、信箱的樣式,只命中一個公開郵件列表網址。證據包的 secret-scan 是「沒檢查」,這個樣式掃描不能取代它。

**③ 一步可繞的守衛:** 只有 F1。

## 其他

- **證據包**:E367ae32cb0db(併發)照本 repo 規矩判範圍外、標誤報。Ee95af1fd280d(效能)與 py-* 五題不是本席範圍,未審。
- **角色卡**:be-authz 不適用,這是單人本機命令列工具,沒有端點。be-api-compat 那部分只看了掛鉤的舊版退路,仍保留;沒跑舊版主程式。
- **殘留問答**:派工鏡頭說殘留清單算不出來。我查了快照,差異沒有改到 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`,所以沒有可逐條回答的殘留合約。這個檢查只看差異的檔頭。
- **清理**:`/tmp/lumos-seat-work/code-審查證據補取/資安-sonnet` 已照指定指令刪掉。被審的工作樹我沒改任何檔。

結束
