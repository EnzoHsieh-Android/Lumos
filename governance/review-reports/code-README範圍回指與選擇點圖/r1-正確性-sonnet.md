severity: major

## C1 範圍回指「就擋下」今天實際不會擋,新計劃要 2026-12-15 起才生效
severity: major
blocking: 是
file: README.md:116(審材第 116 行)、README.en.md:16(審材第 16 行)
失敗場景:
- README 說規格閘發現範圍項沒有條款就擋下,推送前再擋一次,沒有任何限定條件。
- 程式裡只有「新計劃」才擋(`rc = 1`),舊計劃只印 ⚠ 提醒。
- 「新計劃」的生效日 `_SCOPE_COVER_SINCE = "2026-12-15"`。今天是 2026-12-02,所以現在所有計劃都算舊計劃,規格閘和推送前都不會擋。
- 讀者照 README 以為已經在擋,會誤判目前的保護力。反過來,2026-12-15 之後建立的計劃才會被擋,這個條件也沒寫。
- 推送前那一道行為相同:`_spec_gate_push_scope` 只有在 `_plan_sources_is_new(..., since=_scope_cover_since())` 為真時才回報問題。
- 建議補一句「2026-12-15 起新建的計劃才擋,舊計劃只提醒」。英文版同樣要補。
- 程式依據:``file: `scripts/lumos:15341` ``、``file: `scripts/lumos:15576-15600` ``(`new and cov["problems"]` 回 1、`elif cov["problems"]` 只印 ⚠)、``file: `scripts/lumos:15601-15632` ``。

引句:「範圍裡有哪一項沒有任何條款負責，就擋下」

## C2 「沒有任何測試經過的行，不用跑就知道沒人守」省略了前提,也有例外
severity: minor
blocking: 否
file: README.md:171、README.en.md:71、README.md:182(審材行號)
失敗場景:
- 覆蓋流程只有守的測試所在平台設定 `coverage: true`,且沒帶 `--no-cov` 才會做。README 寫成開跑前一律先量 JaCoCo 覆蓋。
- 覆蓋只算計劃綁的條款測試。
- `--cov-audit` 預設每次抽 2 行沒有條款經過的行,照樣跑全部守的測試。「沒有測試經過的行不用跑」因此不是絕對的。
- JaCoCo 行號對不回的寫法(內聯、編譯期常數、靜態初始化)會記成「不明」,改跑全部測試。
- 方向沒錯,但「已上線」寫成全部情況都成立,是措辭精度問題。
- 程式依據:``file: `scripts/lumos:86129` ``、``file: `scripts/lumos:83285` ``、``file: `scripts/lumos:81281` ``。

引句:「沒有任何測試經過的行，不用跑就知道沒人守」

## C3 中英兩版「寫法表列數」不一致,英文版沒跟上
severity: minor
blocking: 否
file: README.en.md:344、README.md:344(審材裡是未改動的前後文,行號 79 與 179 附近)
失敗場景:
- 這次兩版的標題都改成「目前進度(2026-12)」。
- 中文版寫「寫法表共 71 列」並列出第五批(2026-12-01)。
- 英文版仍是「55 rows」,沒有第五批。
- 英文讀者拿到的是過時數字。這不是這次新增的句子造成的,但同一段被重新標成 2026-12,所以該一起修。
- 我沒有去數型錄實際列數,這條只確認兩版不一致。

引句:「55 rows in the alternatives table」

## C4 新檢查只比對 data 屬性,畫面上的結論文字被改不會失敗
severity: minor
blocking: 否
file: assets/readme-diagrams/generate.py(審材第 322-329 行 `validate_choice_gap`)
我在臨時複本做了變異實驗(先重產 SVG,再跑 `--check`):
- 重產前跑 `python3 assets/readme-diagrams/generate.py --check` 回 rc=0。
- 三列順序顛倒、`block` 改 `pass`、`data-check` 改名、`gap-outcome` 改名,重產時都被斷言擋下。順序與屬性這部分守得住。
- 把「擋下」徽章的文字改成「放行」但保留 `data-verdict="block"`,重產後 `--check` 仍然通過。可見文字、需求卡和結果卡的文字都沒有被斷言。
- 把 `<` 換成 `<=`,單靠「重現比對」才會紅;如果有人同時重產 SVG,就不會被抓到。
- 這跟其他場景的檢查水準相當,只是「結論被改」沒有被斷言。

引句:「assert [(el.get("data-check"),el.get("data-verdict")) for el in rows]==[("static","pass"),("ai-review","pass"),("choice-points","block")]」

## C5 範圍回指沒說明讀得到的前提(節標題與編號格式)
severity: minor
blocking: 否
file: README.md:116、README.en.md:16
失敗場景:
- 程式只認標題剛好是 `## 範圍` 或 `## 做法` 的節,而且範圍項要是頂層 `1. 2.` 編號條列。
- 範圍寫成別的標題或沒有編號時,新計劃只印「判不了範圍覆蓋」的 ⚠,不會擋。
- 作者以為有被檢查,其實沒有。
- 程式依據:``file: `scripts/lumos:15343` ``、``file: `scripts/lumos:15565-15570` ``。

引句:「計劃的〈範圍〉列出這次要做的幾件事」

## 其餘重點(沒有發現問題)
- **spec-trace**:README 說它列出每條條款對到哪幾個範圍項。程式的 `_spec_trace_lines` 和 JSON 都有條款到範圍的對應,人讀版最後一段是範圍項到條款。兩個方向都有,這句成立。引句:「`lumos spec-trace` 會列出每條條款對到哪幾個範圍項。」(ZH 為 `lumos spec-trace` 會列出每條條款對到哪幾個範圍項)
- **choice-layer 四層與範圍提示**:四層名稱與 `_CHOICE_LAYER_NAMES` 一致,業務問題句式與 `_CHOICE_LAYER_Q_WORDS` 吻合,範圍提示的兩條路(經過的條款、家節點連結)與 `_choice_scope_hint` 一致。引句:「建議等價（仍要人確認才放行）」
- **路線目標改寫**:「目前還沒做到這一步，人工審查照樣要看」與實況相符。
- **中英一致性**:除 C3 之外,新增段落意思一致。
- **圖的例子**:`filter { it.date < cutoff }` 換成 `<=` 是不同行為(結算當天是否算入),例子成立。圖中「靜態掃描與 AI 審查放行、選擇點擋下」與 README 的推送前擋下流程一致。
- **產生器**:`generate.py --check` 在 repo 內 rc=0,輸出「28 bilingual SVGs」。場景數 14、資產 28,與 `assets/readme-diagrams/README.md` 的「Fourteen」「28」一致。

臨時目錄已刪除。

最嚴重 severity:major;blocking 共 1 條
