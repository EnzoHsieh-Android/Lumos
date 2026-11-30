severity: minor

我逐項對過計劃〈範圍〉〈驗收條款〉〈預期值表〉和這批的 diff,沒找到 blocker 或 major。實驗都在我自己複製出來的 `/tmp/lumos-seat-work/code-選擇點表第五批/整合-sonnet/repo`(停在 01f2a8179),沒動被審 repo。

## 已查證的事實

- **測試與自檢**:
  - 九支新測試加上 S12 綁的 `t_choice_samples_batch3`,在 `-k batch5` 下 107 條全綠。
  - `check.py --catalog-only` 回報 0 個型錄問題,`lumos lint` 三篇筆記都 0 問題,`lumos spec-gate` 的 S1~S10、S12 全綠。
  - `-k` 掛 `choice_table`、`choice_samples`、`choice_rule_shape`、`choice_points_batch2/3`、`choice_points_stable` 都 0 失敗。
- **S7 釘值是加入前的結果**:把 scripts/lumos、api.yml、型錄換回 base(1e565ed)再跑 `t_choice_points_batch5_stable`,84 行仍全綠。
- **S12 沒被弄紅**:我把樣本的一個 HIT 標記改掉,`t_choice_samples_batch2` 與 `batch3` 照綠,只有 `batch5` 紅。
- **各條規則有被測試守住**:對規則檔做了四種改壞,`t_choice_samples_batch5` 都翻紅。
  - 拿掉 C-71 的空引數限定。
  - 拿掉 C-56 的具名引數排除。
  - C-70 的 doWork 限定放寬成任一函式。
  - C-60 不再限定在 popUpTo 裡。
- **補 import 的判法有被守住**:對 `_choice_also` 改壞三處(拿掉萬用 import 分支、拿掉上層套件排除、拿掉單獨 import 同名的分支),`t_choice_points_batch5_saveable` 都紅。
- **規格閘 WHY 的說法是真的**:改成計劃字面的判法後,`t_choice_points_batch3_api` 的三條「沒有 import → 不補」與 `t_choice_points_batch2_api` 的一條都翻紅,連 S7 也紅。
- **綁定與統計**:條款 `[test:]` 綁的測試名全部存在,而且驗的就是條款講的事。〈統計〉71 列等於表裡實際列數。
- **第四批計劃**:「接在已上線列號之後」的改法在計劃內兩處一致,沒有別處殘留「C-56」。
- **固定席節點**:
  - 這次只改 `_choice_also`、型錄、規則、樣本和測試,沒碰 guard-kill、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read、pitfalls-code-loop、reversibility-governance-ledger 這些節點的行為。
  - guard_kill_rc_precedence、bound_tests_g、reinject_preserves 三組代表測試實跑全綠。
  - `anchor-baseline.json` 的雜湊與現在的 `test_lumos.py` 一致。
  - base..head 沒動 `residual-index.json`,治理帳沒有 residual-ask 列。「問答有沒有換編號或改字重問、第二個代理是不是另一個代理」這題因此不適用。

## 發現(全部 minor)

1. 計劃〈範圍〉3 的正文與〈預期值表〉S1 仍寫字面判法,實作改成別的判法,只有〈天花板〉6 和規格閘 WHY 交代。偏離有寫明,但照〈範圍〉3 重做會讓上面那四條舊測試翻紅。
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/選擇點表Android業務寫法_計劃.md:82`(`_choice_also` 那一條)
引句:「型錄「需補的 import」欄的套件跟原寫法不同時(怎麼知道不同:原寫法名在檔頭找不到 `import <兄弟寫法套件>.<原寫法名>`,就當成不同套件),改成「檔頭還不能用兄弟寫法就補」」

2. 〈範圍〉5 要求新開一篇 Verification 並掛進 `verified_by`,diff 裡沒有。`verified_by` 清單仍停在 2026-11-22。S8、S11 兩條 manual 的實測結果也不在 diff 裡,但 C-56~C-71 已經在型錄裡拿了號,與〈範圍〉1「列號在範圍 6 過門檻後才給」的順序不合。我無法在這裡重現實測,只能標待補。
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md`(`verified_by` 區塊,diff 沒動)
引句:「新開一篇 Verification(上線前實測與上線日),掛進 Systems/kotlin規則包 的 `verified_by`」

3. 規則包 WHY 寫的「包了」後的輸出量與 S9 實跑對不上。我用 ast-grep 實跑,`inclusive` 那條是 192850 位元組,`Result.retry()` 那條是 285476 位元組。WHY 寫 184KB 與 267KB,數字過期了。正寫的 66MB 與 23MB 吻合。
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:110`
引句:「inclusive 巢狀 200 層正寫 66MB、包了 184KB;doWork 500 行正寫 23MB、包了 267KB」

4. `_choice_also` 新增了別名切除(`as`),沒有測試守它。我把那一行拿掉,`-k batch5` 仍 107 條全綠。它也順帶改了前三批列的行為:原寫法用別名 import 時,以前不補兄弟寫法的 import,現在會補,WHY 沒提。實際影響很小,因為程式碼裡用的是別名。
severity: minor
blocking: 否
file: `scripts/lumos`(`_choice_also` 內 `paths = [...]` 那一行,約 79545 行)
引句:「paths = [re.sub(r"\s+", "", re.split(r"\s+as\s+", st[len("import"):].strip(), maxsplit=1)[0]) for st in heads]」

5. `t_choice_samples_batch5` 的 `_CB5_S5_MARKS` 寫死了列號,但註解說「撤列、改號都不用改這裡」。計劃自己預告第四批可能先上線、這批要往後改號。真的改號後,`rid not in have` 會讓整串標記檢查靜默跳過。真規則掃樣本那條(用動態的 `have`)還在守,所以只剩標記字面這一層會變空。
severity: minor
blocking: 否
file: `scripts/test_lumos.py`(`_CB5_S5_MARKS` 與 `t_choice_samples_batch5` 內 `if rid not in have: continue`)
引句:「這批的列從型錄出處欄標了「Android 批」的列讀,不寫死列號(計劃 S5;撤列、改號都不用改這裡)」

6. README 的列數與批次說明沒跟著改,型錄〈統計〉卻已改成 71 列。README 的寫法是「寫法表共 55 列」,只列到第三批。這在〈範圍〉5 的清單之外,但現在是錯的。
severity: minor
blocking: 否
file: `README.md:332`
引句:「選擇點表:71 列;乾節點規則:14 列(2026-11-14 第一版 31 列,2026-11-17 第二批加 6 列,2026-11-22 第三批加 18 列,2026-12-01 Android 批加 16 列」

7. 規則包第二批 WHY 的改寫把翻案的括號插在「== 換 ===」和「(論文附錄 A.1.23 只換對應的否定)」中間,A.1.23 的理由因此接到錯的位置,讀起來像在解釋 remember。只是措辭精度。
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:103`
引句:「== 換 ===(remember 與 rememberSaveable 原本也列在這裡,理由「單元測試分不出」,2026-12-01 Android 批翻案收 rememberSaveable → remember,見 [[Projects/選擇點表Android業務寫法_計劃]])(論文附錄 A.1.23 只換對應的否定)」

最嚴重 severity:minor;blocking 共 0 條
