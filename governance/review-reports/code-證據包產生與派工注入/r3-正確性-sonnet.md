severity: clean

本席沒有找到會出錯的輸入,零條 finding。審查範圍是 `a0ea8df..1509b6b` 的程式包(`scripts/lumos` 與派工掛鉤),另核對 r3 修補差異。

## 一、修補三問

**1. 原問題的修復效果有何行為證據?**
- 本輪修補差異只有 `scripts/lumos` 的一行註解,沒有行為改動。
- 文件那幾條修補(G16 到 G18)是對現況說法的修正。
- G16 的行為證據是同一條指令在修前、修後跑出不同結果:
  - 指令:`python3.14 scripts/lumos drift check --diff 17c72e58e178dd2f87d4e020c31103109a0144e8..<HEAD>`
  - 修前 `531d1bb39`:列出「`Projects/證據包產生與派工注入_計劃` 第 142 行條件成立了」。
  - 修後 `f7dc8fa0c`:沒有這一項,只剩與本案無關的「RULE 撤除條件有 1 項判不了」。
  - 歸因:有證據的修復。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 相鄰路徑 `lumos spec-trace Projects/證據包產生與派工注入_計劃`:修前、修後輸出相同,範圍項 6 的 S17、S18 照舊列為預期缺口。
- 我沒有另跑 `doctor`,這一項未判定。
- G17 的文件措辭(`secret-scan` 排在範圍 6)與 `scripts/lumos:81862`、`Systems/證據包.md:42`、計劃第 142 行互相一致。
- G18 的 `t_docs_enumeration_drift`、`t_command_index_complete` 在 `-k evidence_pack` 子集裡沒有被選到,我沒單獨跑,所以也是未判定。

**3. 新發現的同一案例在修前、修後各是什麼結果?** 沒有新發現,不適用。

## 二、本輪正向主張(已驗)

以 `python3.14 scripts/test_lumos.py -k evidence_pack` 跑完 **181 passed, 0 failed**,涵蓋 S1 到 S19 中本次有實作的條款。另外自己造輸入實跑了以下幾項。

- **編號與重跑相同(S1)**
  - 輸入:`main..HEAD`、全 40 碼的 `a0ea8df..HEAD` 各跑一次。
  - 預期:兩份證據包逐位元相同。
  - 結果:兩次 sha256 都是 `fb284b84…8678`。
  - 屬正常路徑,無修前版本可比,歸因:未判定(無回歸)。
- **範圍檢查(S3)**
  - `main..main` 回 `pack_fail: empty_range`。
  - `HEAD..HEAD~1`(base 不在主線)回 `base_not_mainline`。
  - `main...HEAD` 回 `bad_range`。
  - 順序先判 base 不在主線,再判空範圍,與 `dispatch-lens` 一致。
- **截斷(S5)**,用模組直接呼叫 `_evidence_pack_build`:
  - 2 萬筆 lint、2 萬筆 pitfalls、3 筆密鑰:輸出 910605 位元組(≤ 1 MB),3 筆密鑰全留,lint 全刪(omitted 20000),pitfalls 刪到 12531 筆。
  - 密鑰 2000、2001、3000 筆:各留 2000 筆,omitted 為 0、1、1000。
  - 2000 筆中文 300 字檔名加 100 筆 lint:1039437 位元組(< 1048576),lint 刪光,密鑰留 1341 筆加另有 659 筆,等於 2000。
  - 容量剛好等於實際大小時不刪、少 1 位元組時刪 1 筆;容量小到連狀態列都放不下時丟 `ValueError`,由呼叫端記為 internal。
  - 檔名含孤立代理字元、`U+2028`、NUL、引號反斜線都能寫出並讀回原值。
- **派工注入(S12)**
  - `dispatch-lens <範圍> --json --evidence=…`:`text` 開頭是證據包段,後接圖譜段;同時帶 `--role-cards` 也成立。
- **開關關閉(S19)**
  - `evidence_pack.gate: off` 加 `--evidence` 與不帶 `--evidence`,輸出只差一句殘留算不出來的原因描述(時間預算耗盡的措辭),與證據包無關。
  - 這句差異是兩個同時跑的程序搶時間造成的,不是證據包造成的。
- **`_lint_new_tools` 新增的暫存目錄登記**
  - 只在 `_LINT_WT_REG is not None` 時生效。
  - 工作樹模式是另一個函式(`scripts/lumos:47536`、`47573`),與它互不覆蓋。
  - 推送前閘走的路徑沒有登記表,行為不變。

**未驗範圍**
- 真的送 SIGTERM、SIGHUP、SIGINT 給正在跑的 evidence-pack(S8):測試套件有跑過並通過,我沒有另外手動打訊號。
- 掛鉤的舊版 `lumos` 退路(S11):我只讀碼比對 `argv` 重組邏輯,沒有在真掛鉤上跑假舊版。
- `secret-scan` 來源(範圍 6):本次明確不做。

## 三、pitfalls manifest 判定

- `scripts/lumos:81627` 的 `open(`、「檔案 handle 有沒有 with/確定 close?」:**誤報**。
  - 該處是 `_read_nofollow_capped` 裡的 `os.open`。
  - `os.fdopen` 失敗時有 `os.close(fd)`,成功後由 `with fh:` 關閉,讀取中丟例外也會關。

## 四、圖譜固定席逐條答

- `lumos-cli-read`(search 預設排除 superseded):本次沒動 `search`,不影響。
- `pitfalls-code-loop`(RISK)、`loop-convergence-recording`(RISK):新增的 `pitfalls --no-lint` 呼叫只收 claims 與棧別題,沒有改 `pitfalls` 的判法與分級,不影響。
- `design-loop`(處置閘第五步):本次沒碰處置閘,不影響。
  - 新增的 `--evidence` 對設計審 `--spec` 只印一行提醒、不理,沒有改設計審鏡頭的輸出。
- `bound-tests-gate`(綁定測試逐支真跑):沒動 `code-loop check` 與綁定測試邏輯,不影響。
- `guard-kill`(rc 優先序與 `--json` 純淨):沒動 `guard kill`,不影響。
  - 借用的 `_situation_rule_signals` 只新增選用回呼 `on_force`,不設時行為不變。
  - 現有呼叫端沒有設它,由測試套件通過佐證。
- `lumos-cli-lifecycle`(「還原翻紅釘需要前置斷言」):與本次無關,不影響。
- 其餘 20 多篇只列名,沒有逐條合約行要答。
- 「這次新增的殘留算不出來」段:派工鏡頭時間預算用完。
  - 本次 diff 沒有改 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`。
  - 殘留問答的編號、判定、checker、ts 沒有被換號或改字重問,也沒有第二個代理改判。

## 五、角色鏡頭

- **be-api-compat**:
  - 新增的 `--evidence=` 是新旗標,舊呼叫端不帶就沒有任何變化。
  - 新掛鉤配舊 `lumos`(不認 `--evidence`)會得到 rc2 加空輸出,掛鉤拿掉 `ev_at` 那個元素重叫。
  - 新 `lumos` 讀到格式版本不是 `evidence_pack_v1` 的檔,回 `bad_version` 並只附一行說明。
- **be-authz**:
  - 沒有新增網路或登入端點。
  - 讀檔路徑嚴格限制在 `governance/review-reports/` 底下,擋空段、`.`、`..`、反斜線、NUL、`.git`,逐段 lstat 並 `O_NOFOLLOW`。
  - 寫檔沿用 `spec-freeze --out` 的位置判定,不能寫進 repo 外或符號連結目錄。

## 六、參考檔案
- `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos`:`81852` 附近到 `82300` 為證據包本體,`80285` 到 `80480` 為派工鏡頭讀端。
- `/Users/enzo/harness/lumos-evidence-first-design/scripts/hooks/claude/dispatch-lens-hook.py`:`ev_at` 與重叫邏輯在 main 的 `argv` 組裝與重叫段。

暫存目錄 `/tmp/lumos-seat-work/code-證據包產生與派工注入/正確性-sonnet` 已用字面指令刪除。

最高嚴重度:clean
