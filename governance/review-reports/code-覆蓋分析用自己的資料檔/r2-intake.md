# r2 收貨紀錄(code-覆蓋分析用自己的資料檔)

分級 standard,兩席都是 claude-sonnet-5-6(用 claude -p 指定型號):正確性 1 major 2 minor、架構對齊 1 major 1 minor。兩條 major 都是上一輪修補造成的。

## 逐條處置

| 編號 | 哪一席 | 席位判 | 重現 | 處置 | 理由 |
|---|---|---|---|---|---|
| code-c1 | 正確性-sonnet F1 | major | HIT | 折入 | 「再跑一次會接著量」原本看手上幾份,存不進快取也算;改看真的留進快取(覆蓋資料與基準都存好)的支數 |
| code-c2 | 正確性-sonnet F2 | minor | HIT | 折入 | 八種寫法逐一重現、逐一補測試 |
| code-c3 | 正確性-sonnet F3 | minor | HIT | 放行 | 四例修了兩例(單獨一兩個標點、null/true/false 照印)。另外兩例刻意不改:「expected token: <abc>」分不出 abc 是不是真權杖,「Missing authorization: see …」跟真的認證標頭同形;漏印憑證比少看幾個字嚴重 |
| code-d1 | 架構對齊-sonnet F1 | major | HIT | 折入 | 存快取函式還原成原本的參數與回傳值,舊測試一字不改就綠 |
| code-d2 | 架構對齊-sonnet F2 | minor | HIT | 放行 | 上一輪已放行的同一件事,延後到 [[Issues/殺傷力驗證印的建置輸出沒遮憑證]] |

歸因:c1、d1 是上一輪修補造成的回歸(兩席各跑兩版,修前綠、修後紅;這邊重現一致)。c2、c3 原本就漏:遮憑證是這條分支新加的,上一輪沒列全。d2 原本就在。

## 先列出處清單

- 讀「手上幾份覆蓋資料」當「留在快取幾份」用的地方:只有 _short_note 一處(搜 cb.got);settle、_analyze 用的是「手上有沒有」,語意本來就對。
- 呼叫存快取函式的地方:after 一處,測試 t_choice_cov_base_read_rejects 一處。
- 遮憑證規則:只有 _KILL_CRED_RES 一組,呼叫端一處。

## 先查世界

PRIOR-ART:遮憑證的取捨——泛用的「名稱=值」規則最容易誤報,同類掃描工具先排除明顯不是憑證的值(佔位字、null)再報(https://docs.gitlab.com/user/application_security/secret_detection/gitlab_secret_scanner/false_positive_reduction/ ;https://github.com/IBM/detect-secrets ;搜尋摘要所見,沒逐頁打開)。採用:排除 null、true、false 與單獨標點。不採:排除 example、test 這類字(我們是遮蔽不是報告,多遮的代價小)。
PRIOR-ART:「=>」與 Gradle 不帶等號的寫法——查了 redaction regex、gradle storePassword、"=>",沒查到直接對應的來源;照兩種語言的語法自己寫,用測試釘住。
PRIOR-ART:續跑提示與介面還原兩條是把上一輪弄壞的行為接回既有約定(計劃〈做法〉的判斷順序、舊測試),不是新機制,沒另外上網查。

機檢:test-gap 架構對齊-sonnet#F1

## 修了什麼

- 先寫會紅的測試:遮憑證 10 條、存進快取的支數 1 條、舊測試 1 條紅;修後全綠。
- 改壞 11 種(9 條遮蔽規則、支數不看基準有沒有存好、壞資料也存)各自至少一條測試紅;另把支數改回看手上幾份也紅。
- 遮蔽規則對 256 KB 的 23 種惡劣輸入,最慢 0.21 秒。
- 相關子集:choice_cov 205 條、choice_kill_parallel 190 條全綠。

## 機械檢查

- 引句全部錨得到、引用的檔與行都存在。派工單列的四份材料報告沒逐一點名(只提醒);兩份都有引句出自快照、有兩版對照。
- 上一輪修正紀錄的關卡沒過:位置寫成「類別.方法」查不到,改成只寫方法名,跟這一輪的一起重跑。所以 r2-repair-binding.json 記的那份指紋是改寫法之前的;內容只差位置寫法。
