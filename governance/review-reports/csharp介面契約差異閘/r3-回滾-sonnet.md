severity: major

審查範圍是回滾視角,審材為 r3-snapshot.md。我逐節讀完整份,並對照 `scripts/lumos`、`scripts/hooks/pre-push`、`scripts/test_lumos.py` 查證。引用的函式、常數、指令參數都找得到,簽名也大致對得上。差異另列在 W7。

## 固定席節點判讀
- `Systems/bound-tests-gate`(KEY:★INVARIANT★ 對 impact 固定席上合約綁的測試逐支真跑):**不影響**。這份設計只在它管的掛鉤清單與 CI 步驟上多加一道,沒動「綁定測試逐支跑、紅或懸空就擋」的判定。但 W1 的停用版會讓大量綁定測試變紅,等於間接碰到這條合約,見 W1。
- `Systems/secret-scan`、`Systems/room-guard`、`Systems/test-guard`、`Systems/pitfalls-lint-adapter`、`Systems/reversibility-governance-ledger`、`Systems/csharp規則包`、`Systems/每輪修補差異派工`:不影響。計劃只重用函式、不改它們的行為,新增的只有各自一句連結與一個登記項。
- 計劃連結的 `Issues/推送前其他閘的範圍在合過主線時會多算`:不影響。舊版取法直接叫 `_push_range_start`,它的行為與該 Issue 描述的收斂路一致。

---

## W1
severity: major
blocking: 是——照〈回退〉①字面做出來的「停用版」,綁定的條款測試會整批變紅,緊急時推不出去,實作者會做出用不了的回退路徑。

〈回退〉工具鏈層①。

引句:「停用版:`lumos contract-diff` 照常走判定順序前四步,開了的專案印一行「介面契約差異閘在這一版工具鏈停用了」、離開碼 3、記本機帳 `skipped`,沒開的照舊不印(S32)」

問題:
- 停用版會讓 S1 到 S31、S33 到 S52 的行為整個變掉。S1 是離開碼 1,停用版是離開碼 3。
- 這些條款都綁了測試,分別列在〈驗收條款〉的 `[test:t_contract_diff_*]`。
- 同一節最後寫「測試總檔與掛鉤是簽過名的檔,實作與還原都要 `lumos anchor approve`」。
- 但 spec 沒講停用版怎麼處理這批測試。
- 推 main 會在本機跑全套,再加上 CI,都會讓停用版推不出去。
- 停用版的唯一驗收是 S32,而 S32 是 `[manual:]`。
- 照字面做,緊急停用變成「改約 45 支測試加簽章」。這不是回退節想給的快路徑。
- 實作者至少要決定兩件事:停用做成可被測試切換的開關,還是把條款測試整批標跳過。spec 兩者都沒寫。

## W2
severity: minor
blocking: 否——只是回退說明不完整,不會讓閘做錯事。

〈回退〉專案層與〈要人裁〉第 3 項。

引句:「`contract_diff.gate` 設成 `off` 或拿掉;三版取最嚴,要等改動上了遠端主線才算數,當下用 `LUMOS_SKIP_CONTRACT_DIFF=1 git push`(留帳)。」

問題:
- 三版取最嚴把「被推那一版」也算進去。
- 主線改成 `warn` 或 `off` 之後,所有在改動前切出、自己設定還寫 `block` 的在途分支,被推那一版仍是 `block`,仍然照 `block` 判。
- 這些分支正是被誤擋的那批。要等它們各自併入主線的設定才解除。
- 〈回退〉與推送前出路清單都只寫「要上主線才算數」,沒寫在途分支要先併入主線設定。
- 使用者會以為把主線改成 `warn` 就能一次救全部誤擋的分支。

## W3
severity: minor
blocking: 否——兩邊的描述不一致,實作者拿不到逐字文案。

〈回退〉工具鏈層。

引句:「機器上兩支分開更新時,新掛鉤配拿掉指令的 lumos 找不到註冊字樣、設定還有 `contract_diff` 就每個 ref 印既有那句「太舊,或這一版工具鏈把它拿掉了」」

問題:
- 方向寫反。第②段拆除時掛鉤那一段已經一起拿掉(〈連帶〉第 1 項反向),拆除版的「新掛鉤」不會再印任何契約閘的字。
- 會印那句的是「舊掛鉤(還帶這一段)配新 lumos(已拿掉指令)」。
- 另一個方向,新掛鉤配還有指令的舊 lumos,閘靜默不跑,〈回退〉沒講,限制⑲③才有。
- 「既有那句」是秘密掃描專用文案。
- 範圍 6 只寫「提醒一行」,沒給逐字文案,所以舊掛鉤印什麼沒定。

佐證:
file: `/Users/enzo/harness/lumos-csharp-arch-flow/scripts/hooks/pre-push:827` 實際字串是「這台機器的 lumos 沒有 secret-scan(太舊,或這一版工具鏈把它拿掉了),這次沒掃秘密。」

## W4
severity: minor
blocking: 否——記帳缺口,不影響判定。

〈範圍〉6 與〈結果種類〉的「用法錯」列。

引句:「其他非零 → 印一行「介面契約差異閘這次沒檢查」放行」

問題:
- 離開碼 2(用法錯)在〈結果種類〉記為「不記」,hook 只 echo 一行就放行。
- 新舊 lumos 與 hook 的參數不一致(例如舊 lumos 有指令但不認 `--push-state`)時,argparse 會回 2。每次推送都靜默放行,治理帳與本機帳都沒有痕跡。
- 限制⑲列了三條無聲放行,這是第四條,REVISIT 的三個檢查動作(`command -v`、帳內 `skipped` 與 `no-base` 筆數、`grep pre-push`)都抓不到它。

佐證:
file: `/Users/enzo/harness/lumos-csharp-arch-flow/scripts/hooks/pre-push:828` 起 secret-scan 段的 `elif [[ "$ss_rc" -ne 0 ]]` 只印一行,不記帳。

## W5
severity: minor
blocking: 否——拆除清單不完整,後果是 doctor 到期提醒。

〈回退〉與〈連帶要改的既有守衛與文件〉。

引句:「照〈連帶要改的既有守衛與文件〉十三項逐項反向拆」

問題:
- 十三項反向拆完,計劃本身仍有 `lands_in: Systems/contract-diff`,而那一篇已被刪,連結懸空。
- 計劃裡的多條 `REVISIT:2027-03-31` 與 `REVISIT:2027-06-30` 還活著,doctor 到期會對一個已不存在的功能唸。
- 這兩件事都不在拆除清單內,〈回退〉也沒說計劃要標成撤案或改狀態。

## W6
severity: minor
blocking: 否——限制⑬已承認這個洞,缺的是能量到洞的度量。

限制⑬與其 REVISIT。

引句:「放行綁指紋、不綁版本(沿用新增告警閘的既有性質,`cmd_lint_waive` 寫明「放行綁指紋不綁版本」):欄位刪掉 → 放行 → 補回 → 之後再刪,指紋相同、不再報」

問題:
- 同一筆破壞放行後再出現就永久不擋,這點 spec 已寫明。
- 但回頭條件只數 `contract:` 條目數是否超過 20,量的是放行量,不是「已放行的指紋後來又真的出現」這件事,數字抓不到永久洞實際被踩的次數。
- 這不影響閘的判定,但承認風險的回頭條件跟風險本身不對題。

## W7
severity: minor
blocking: 否——只影響實作者怎麼接線,不會做出錯行為。

〈範圍〉5、〈重用〉表。

引句:「`lumos contract-diff` 自己印「AI 放的、還沒人看過」幾筆(照秘密掃描的 `_ss_ai_note`,取第五桶)」

問題:
- `_ss_ai_note` 寫死 `[3]` 與「秘密掃描」字樣,不能原樣叫。
- 〈重用〉表既沒列它「原樣叫」,也沒列它「不叫、另寫 `_cd_` 同名一支」。
- `_ss_spent(ctx)` 也需要帶 `t_tool` 的 ctx 字典才算得出秒數。這支原樣叫是可行的,但〈範圍〉1 只寫「照 `_ss_spent`」,沒提 ctx。

佐證:
file: `/Users/enzo/harness/lumos-csharp-arch-flow/scripts/lumos:60905` 起 `_ss_ai_note` 內 `_lint_waivers_split(cur)[3]`。
file: `/Users/enzo/harness/lumos-csharp-arch-flow/scripts/lumos:61067` `_ss_spent(ctx)`。

---

## 已讀、無 finding(逐項對照回滾視角)
- **誤擋時的出路**:改回、逐筆放行、單次略過、`warn` 這四條,字面都做得出來。單次略過在判定順序④,在⑥以後所有會擋人的步驟之前,設定讀不懂或沒比到也救得了。最外層例外處理也照 `cmd_secret_scan` 的三種分法。
- **舊 lumos 讀新放行檔**:`_lint_waivers_load` 只要鍵是字串就收,不崩。`contract:` 條目會落進新增告警那一桶,後果是計數與 `--ack --all`,spec 限制⑳與〈回退〉已寫到。
- **治理帳舊事件**:`_gate_event` 對不在 `_KNOWN_GATES` 的閘名只有「寫入時」才拒,讀側的 `gov --stats` 對未知閘名照列,不崩。〈回退〉「事件留著」成立。
- **撤除條件的度量文法**:`度量 contract-diff.skipped-env >= 10 近8週` 逐項對過 `_SLOT_METRIC_RE`、`_SLOT_METRIC_KINDS`(含 `skipped-env`)、`_SLOT_METRIC_MAX_WEEKS`(8),文法收得進;`skipped-env` 不在 `_GOV_LOCAL_PAIRS`,記在版控帳,方向與單位合理。但它只活在計劃散文裡,沒有 `[retire:度量 …]` 的 RULE 行,doctor 的 S18 不會算它,實際只靠 REVISIT 日期人工數。spec 已明講,不重複報。
- **CI 守衛數字**:`_CI_TEST_TOOL_STEPS` 目前四支、`gh release download` 目前 6 個,與 spec 的 4→5、6→8 對得上。
- **〈連帶〉十三項的反向拆**:數字(12/11 道閘、107/106、五支/四支、8/6)互相一致。
- **沒比到的累積**:會擋,使用者看得見。沒檢查只進本機帳,只有 REVISIT:2027-03-31 一次人工翻;限制⑲已承認,W4 補一條漏的。

## 實務隱患(此功能碰到的風險類)
- **可逆性/回退**:W1、W2、W3、W5。
- **新舊版本混用**:W3、W4,以及已讀的放行檔相容。
- **對外送出**:無新增隱患。`--open` 與外部參照都已被隔離,與回滾無關。
- **資源**:無新增。暫存資料夾與狀態檔的收尾照秘密掃描,回滾不留殘存。
- **個資**:無。只比文件形狀,不碰使用者資料。

最高等級:major;blocking 共 1 條
