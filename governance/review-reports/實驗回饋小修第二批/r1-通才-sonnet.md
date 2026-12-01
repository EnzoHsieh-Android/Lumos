severity: major

## G1 `seats` 裡席名完全相等的有兩席以上時,計劃沒說挑哪一席
severity: major
blocking: 是(照字面實作會靜默挑錯席的材料來判,不是 rc2)
引句:「①有給 `--seat` 就用席名完全相等的那一席,沒有就 rc2」

1. 計劃只規定「最長的不只一席」才算對不上,沒規定「完全相等的不只一席」。①(`--seat`)和②(`<round>-<席名>`)的完全相等都沒有重複時的處置。
2. 實測本 repo 卷證:`governance/review-reports/*/r*-dispatch.json` 共 1393 份,其中 19 份的 `seats` 裡席名重複。取名規則是 `seat` 欄,沒有就取 `auditor`(計劃〈用詞〉)。`auditor` 欄也沒有時,每席都是 `auditor`,所以全部撞名。
3. 輸入:`{"round":"r2","seats":[{"seat":"資安-sonnet","materials":["a.patch"]},{"seat":"資安-sonnet","materials":["b.patch"]}]}`,報告 `r2-資安-sonnet.md`。預期:rc2 說對不上。照計劃字面,實作者很可能取第一個命中的席,用 `a.patch` 判。
4. 後果是 `unreported` 和 `out_of_scope` 判錯,帶 `--ledger` 時還會把錯的越界紀錄寫進帳。
5. 預期值表和驗收條款都沒有重複席名的列,S4、S5 守不住這條。

## G2 規則③的「最長後綴」會挑到名字更短的另一席,不報對不上
severity: major
blocking: 是(挑錯席,而且不是 rc2)
引句:「③沒有完全相等的,取檔名以 `-<席名>` 結尾的席裡席名最長的那一席,最長的不只一席就算對不上」

1. 輸入:`seats` 是 `[{"seat":"sonnet","materials":["a.patch"]},{"seat":"資安-sonnet","materials":["b.patch"]}]`,報告 `r2-正確性-sonnet.md`(派工單裡沒有 `正確性-sonnet` 這一席)。
2. ①沒給 `--seat`,②沒有完全相等的。③只有 `sonnet` 這一席的名字是檔名的後綴,所以唯一最長。
3. 結果是用 `sonnet` 那席的 `a.patch` 判,回 `seat_used: "sonnet"`。預期是 S5 那種 rc2 並列出席名。
4. 席名是「模型名」、報告檔名是「角度-模型名」,這在本 repo 很常見。實測卷證裡 `seat` 值就有 `sonnet`、`claude-sonnet` 這類。
5. 預期值表的 S5 只測「兩席都不是後綴」,守不住這個形狀。③的後綴比對放過了「完全沒有這一席」的報告。

## G3 `seat-check` 讀材料是相對 CWD,不是相對派工單所在目錄,新增的真查會大量誤報越界
severity: major
blocking: 是(派工單檢查判錯,而且會污染越界帳)
引句:「第 2 項把原本 vacuous 的派工單變成真的去查」

1. 程式:`scripts/lumos:39811` 起的 `cmd_seat_check` 用 `Path(mp).read_text()` 讀材料,沒有以派工單目錄為基準。材料讀不到時 `mat_texts[mp]=None`,引句就錨不進任何材料,每句引句都記成 `out_of_scope`。
2. 實測本 repo 卷證 `seats[].materials` 的路徑,多半是 `r1-snapshot.patch` 這種相對檔名:
   - 相對路徑約 8200 條,其中只有 514 條相對派工單目錄解得到;
   - 在 repo 根或其他 CWD 下,這 514 條都解不到;
   - 絕對路徑 61 條解得到,其餘約 9200 條兩邊都不存在。
3. 所以照計劃做完,在 repo 根對一份平常的派工單跑 `seat-check`,會得到「全部引句出界」。帶 `--ledger` 時還會把一堆假的越界紀錄寫進帳。
4. 驗收條款 S4 的測試夾具只要 `a.patch` 在 CWD 解得到就綠,守不住真實路徑形狀。計劃〈實務隱患〉只承認「紀錄會多」,沒發現多的是誤報。

## G4 拿掉 `@Config(sdk` 之後,既有測試會翻紅,計劃沒列要改
severity: minor
blocking: 否(實作者跑測試就會看到,只是計劃漏列)
引句:「改成 `@Config(` 括號裡(同一行)出現 `minSdk` 或 `maxSdk` 參數才算。」

1. `scripts/test_lumos.py:123880` 的 `t_tq_guard_skip_added` 有 `("Config sdk", "@Config(sdk = [28])")` 列,斷言「要列」。
2. `scripts/test_lumos.py:123911` 的 `@org.robolectric.annotation.Config(sdk = [28])` 同樣斷言「要列」。
3. 改完正則後這兩處翻紅。計劃的驗收條款和〈範圍〉3 沒說這兩處要改成不列,也沒說改測試檔要走專案的簽名。
4. S6 的新測試 `t_tq_config_sdk_not_skip` 只加了新檔,舊斷言沒有被拿掉。

## G5 工具副本的指紋清單專案自己能改,少看的檔可能超出計劃宣稱的範圍
severity: minor
blocking: 否(要專案自己改指紋清單,屬少見的蓄意情境)
引句:「專案改過工具檔、或把自己的程式放成工具的檔名,指紋對不上,照樣進兩道閘」

1. `_vendored_state` 拿終點版本的 `.lumos/vendored.json` 比對檔案內容。同一次推送若改了 `scripts/hooks/pre-push`,並把 `.lumos/vendored.json` 裡的指紋一起更新,這支就被判「原封不動」,小改動閘的「碰到裁判檔(hook/錨點)」不會點名。
2. 這跟 `lumos update` 同時改檔與指紋的正常形狀在這道閘看不出差別。
3. 預期值表 S2 只測「指紋清單沒動、檔改了」,沒測「檔和清單一起改」。

已讀,無 finding:範圍 1 的改名只看新路徑與刪除列(`_sc_changed_files` 的 -z 解析會給出新舊路徑),範圍 3 的單行判斷,範圍 4 的空樹收成與 `_choice_range` 提示參數(下游 `_choice_skip_dirs_at` 等對空樹早有處理),四項之間互相影響。
