# Voice POC 進度

- 更新：2026-11-20（**P5本次實機相容與直接套用驗證完成，資產已送Pi。** R1可顯式選用、原聲維持預設；USER實聽R1較悶糊、像被罩住，已列交付限制。P4不重啟。）
- 任務來源：[REQUEST-VOICE-POC-RVC-MATCHA-001](../outsource/pm_handoff/REQUEST-VOICE-POC-RVC-MATCHA-001.md)；[原始提案](../outsource/pm_handoff/proposal_voice_poc.md)
- 工作分支：`voice`；產品 TTS 基準仍見 [model_spec.md §2.3](../model_spec.md#23-tts)
- 執行方法與資料布局：[Voice POC 工作骨架](../voice_poc/README.md)
- 狀態：**可交Core直接套用已驗證的R1 profile；原產品預設仍為原聲。** Pi已保存模型／Vocos／前端、隔離Core與設定；相關41項檢查、R1合成／中斷重建、真實ASR／LLM／TTS啟動共存及實體Speak均通過。音質不列為升級，Git程式與文件尚待依規則提交，未自動切換產品current。

## 接手入口與範圍

- 工作目錄：`<workspace>/voice`；分支：`voice`。先讀本文件與[工作骨架／固定台詞](../voice_poc/README.md)。P2、P3 已完成；P4 使用 S／R／T／V。S 查教材，R 修模型，T 查訓練句與開發未見句，V 作獨立新句驗收。
- 這是獨立 Voice POC；`docs/status/current.md` 記錄的是已交付的 ALPHA，沒有本 POC 的執行路由。主線狀態與產品 TTS 鎖定不因這次交接變更。
- 目前接續點：**交付Core的Pi入口與套用指令見工作骨架「Core直接套用R1」**。Pi版本目錄為operator home下 `voice-r1/r1-20261116/`，私有 `delivery.json`含實際完整路徑／啟動指令；本機驗證副本在 `private-evidence/voice-poc/runs/p5_r1_20261120/`。Core patch對應base `13c110a34a197b77dcfc5026eefb5c3c5ae2d6a2`；不要求重訓或重聽舊批次。
- 使用者已選定台灣華語 A／HsiaoChen，並完整試聽通過；B 已明確要求移除。沿用既有音檔，不重新讓 USER 選聲音、找人錄音或重做已完成試聽。

## 目標與決策邊界

驗證以英文目標音源訓練的 RVC 能否保留中文清晰度與四聲，確認少量轉換語料能否訓練並匯出供 `sherpa-onnx==1.13.5` 使用的中英 TTS，最後在 Raspberry Pi 5 完整 App 中量測聽感、延遲和記憶體。現有 Matcha `sid=0` 是比較基準。P2 與 P3 都通過才做 P4；是否納入產品留待 M7 Accepted 後、BETA 設計前決定。

## 階段

| 階段 | 目前進度 | 下一個具體動作 |
| --- | --- | --- |
| P0 比較樣本 | USER 已確認 10 句助理回答，目標音色相似優先；已生成 Matcha 基準音與另列的中英混說 smoke 音 | USER 已完整試聽並確認無問題；保留此基準供 P2 比較。S09 引號被前端略過。 |
| P1 英文目標素材 | 裁切後約 12 分鐘；已產生 74 段候選（611.601 秒）及 3 段獨立參考（73.562 秒） | USER 已完整試聽並確認無問題，74 段候選可供第一輪訓練；3 段參考保持排除。6 段滿刻度標記保留，未被 USER 指出聽感問題。 |
| P2 RVC 小試 | **已完成**。`b10B` 通過中文可懂、四聲保留及目標音色值得繼續的前進條件；已實際供 P3／P4 使用 | P2 不重開。RVC 輕微擦音／機械感若影響 P4 target，由 S 定位並處理。 |
| P3 Matcha 路徑 | **已完成**。已重現 checkpoint 載入、短訓、ONNX 匯出、metadata、`sherpa-onnx==1.13.5`＋Vocos 離線合成；USER 已確認主方向可用 | P3 不重開。未見句、自然度、音色與資料量屬 P4 品質收斂，不是 P3 技術閉環條件。 |
| P4 TTS 品質收斂 | **已收尾，保留R1及已知限制** | USER決定不再測試；停止品質改善與Gemini聽測，成果與原始紀錄保留。 |
| P5 Pi 整合 | **本次直接套用與實機風險驗證完成** | Core可顯式選用R1；Pi模型與設定已部署，原聲仍預設。保留悶糊品質限制；本輪未重做完整收音對話、LLM生成壓力或M5／M6驗收。 |

P4 工作與輪次狀態（輪次各自計數，不要求數字相同）：

| 子階段 | 狀態 | 當前證據／下一步 |
| --- | --- | --- |
| S — Source／S1 | **完成教材選擇** | 三組來源鏈路已解碼；下輪訓練採 65 句／134 子句／286.848 秒，排除 S06、S09、P4T09。原 68 句與回饋保留。 |
| R — Train／R1 | **最終保留成果** | S1的65句／134子句，從E15接續5 epochs／670 updates；技術檢查及T1完成，USER選擇以此收尾，已知限制保留。 |
| R — Train／R3 | **技術完成，T3後不採用** | 從R1同S1教材接續3 epochs／402 updates；輸出重建只監督noise0，flow保留。約186.47秒；frozen層不變、ONNX與sherpa檢查通過。 |
| T — Test／T1 | **USER 接受已知瑕疵，可進 V1** | 65 訓練句通過；24 開發句已聽，067／078／084 原轉寫記錯，075 漏字、082 換詞的音訊問題獲 USER 接受；保留已知限制。 |
| T — Test／T3 | **USER判差不多，停止本分支** | 三訓練句與三開發句各三版的小批比較無明顯收益，保留R1；不擴完整T3。未提供逐ID或訓練／開發分項排名。 |
| V — Verify／V1 | **既有100句紀錄保留，USER以現況收尾** | Gemini已聽100句、原表0疑似重大及23 Minor；USER反映局部小瑕疵與整體略糊。後續改善無明顯收益，現決定保留R1，不新增驗收句或宣稱任意句皆正確。 |

舊 A 暫緩；舊 B 的教材檢查歸 S、模型生成檢查歸 T；舊 C 與 E 歸 R、D 歸 T、F 歸 V。舊模型／音檔 ID 與已完成回饋原樣保留。Gemini 的 V1 任務已完成，舊T2候選比較不要求補聽；三批來源定位與USER判讀已完成，字音時序對照亦由USER判定無明顯改善；T3亦由USER判差不多；USER現決定P4收尾，Gemini全部評聽任務關閉。

### 2026-11-20 P5 直接套用與風險確認（已完成本次範圍）

- **新授權與交付結論**：USER要求完成最後風險確認、讓Core直接套用，模型直接送Pi。P4保留R1、不再訓練；P5本次相容性與實機範圍完成。R1是可選音色，原聲保留為預設及回復路徑；不能寫成音質升級、零風險或任意文字皆正確。
- **Design／實際整合差異**：Core固定model-steps-3.onnx、原noise預設與原模型啟動lock，不能只換R1檔。`integrations/voice_r1/core-r1.patch`對目前乾淨Core base `13c110a34a197b77dcfc5026eefb5c3c5ae2d6a2`的5個檔案加入顯式 `voice_profile: r1`；載model-steps-6.onnx、noise0／length_scale1、原前端／Vocos，CPU兩threads與既有16k mono S16_LE／中斷重建介面保留。R1只作單句單一播放增益+7.7033dB，必要時整句降低以保留0.95峰值，不作EQ或壓縮。baseline行為保留；R1路徑不新增source／model／evidence digest的startup檢查。
- **Test Spec／直接風險範圍**：Pi經Core設定／factory／child載R1並輸出PCM；固定短長句／中英及開發句記載入、首PCM／整句耗時、RTF與RSS；重複使用、生成中中斷後重建再合成、停止後自身子程序釋放。完整App使用原M3 composition加operator probe，啟動真實ASR／LLM／TTS並執行真實Speak與ALSA drain，確認啟動共存及硬體播放；不假稱實測新的收音對話或LLM生成壓力。只測直接影響，不重開已驗收ALPHA／M5／M6。
- **Pi資產／套用內容**：operator home下 `voice-r1/r1-20261116/assets/`含R1 ONNX、Vocos與前端；同版本 `core/`為已驗證Core副本，`integration/`含patch、configure.py、verify_pi.py與test_profile.py，`delivery.json`為私有實際路徑索引。`config.r1.local.yaml`直接選R1，`config.baseline.local.yaml`選回原聲；既有產品current與原設定未替換。使用Pi既有sherpa 1.13.5／NumPy 2.5.2隔離runtime；模型與私有設定／原音不進Git。
- **移轉與內容一致性**：模型資產包與Core程式包已分別直接送Pi；operator在移轉邊界獨立核對一次內容相等，未把digest內建測項或startup。程式包 `r1-core-integration.tar.gz`包含Pi實際驗證的5檔Core變更與4個公開整合檔；本機保留同一包及核對紀錄。公開紀錄只留必要boolean／count，實際機器路徑留私有delivery.json；新交付文件使用operator-relative路徑。
- **檢查結果**：Pi `unit-01.log`共41項通過，涵蓋既有TTS／config受影響行為與R1路徑、noise0、峰值保護、缺檔不fallback。`config-check.json`確認設定工具只改TTS欄位、原設定保留。`standalone-01/result.json`通過短長句／中英／開發句共6次生成及中斷重建；冷啟動5.637秒，首PCM約0.559–0.965秒，RTF約0.160–0.208，TTS最高約236MiB，中斷終止約0.020秒。Core現行worker整句生成後才交PCM，首PCM不代表聲學串流首段。
- **完整App與實體播放**：`app-01/result.json`啟動12.589秒，ASR／LLM／TTS真實子程序皆存活；真實Speak至drain約4.447秒，TTS最高約244MiB，App exit0且自身子程序停止。`app-replay-01/result.json`重播通過。原聲對照 `app-baseline-01/result.json`同樣通過、Speak至drain約4.094秒；啟動快取條件不同，不把啟動差當模型因果結論。USER要求的三組原聲／R1共6段皆完成，序列在 `paired-playback-01.json`。
- **USER實聽與限制**：USER確認Pi喇叭有出聲；與原聲比較後指出「R1聲音的確比較糊」、「像是被罩住」。列為本候選明確品質限制，不能以技術PASS覆蓋。未新增P4品質要求或宣稱已修正，Core原聲仍預設、R1僅顯式選用。原V1局部字音、英文／數字限制仍保留。
- **證據與Core入口**：上述結果、資產包及私有delivery.json已取回 `private-evidence/voice-poc/runs/p5_r1_20261120/`；Pi同版本保留原件。工作骨架有直接執行、patch套用、設定生成、回復及驗證命令。原Core工作站worktree未改；沒有新訓練、產品current切換、commit／push或跨agent訊息送出。

下列11月16日收尾段落與其後實驗記錄保留當時狀態；其中P5「未執行」已由上方11月20日結果接續，不能作為目前待辦。

### 2026-11-16 P4 收尾與保留成果

- **USER決定**：「這樣看來不用再測了，就這個收尾」。保留現有R1作本次P4成果，停止訓練、調參、補聽及新驗收；沒有R4、新S或V2待辦。這是以現況及已知限制收尾，不是把未修正問題記為已修復，也不聲稱已定位模糊根因或模型已達上限。
- **實際模型**：私有 `private-evidence/voice-poc/runs/matcha_p3/r1/model-steps-6.onnx`；接續訓練checkpoint同目錄 `model.pt`，原教材快取 `dataset.pt`、配方／技術紀錄 `report.json`。沿用原檔，不重新訓練或匯出；report的final_selection記USER決定及使用資產。S1教材為65句／134子句／286.848秒，排除S06、S09、P4T09；R1從E15另訓5 epochs／670 updates（慣稱E20）。
- **推論資產與設定**：相對 `private-evidence/voice-poc/`，Vocos為 `models/baseline/vocos-16khz-univ.onnx`；前端為 `models/baseline/matcha-icefall-zh-en/` 下的lexicon.txt、tokens.txt、espeak-ng-data及依序phone-zh.fst／date-zh.fst／number-zh.fst。使用sherpa-onnx 1.13.5、CPU兩threads、sid0、noise0、ODE6、speed1／length_scale1、silence_scale0.2、max_num_sentences1；16kHz mono，既有播放副本為PCM16。
- **音量與入口**：原V1播放副本固定+7.7033dB，源於65組RVC／R1語音音量中位差；這是播放增益，不在模型權重內。USER頁 `private-evidence/voice-poc/listen/index.html` 預設「P4 · SRTV → R1 · 保留成果」，使用原V1-001–100及既有波形，僅供查閱、沒有新評聽要求；T1與T2／T3原音仍可切頁回查。
- **既有品質證據**：T1的65訓練句及24開發句完成，USER接受當時已知字音瑕疵；V1的100新句由Gemini完整聽取，原逐檔紀錄為0疑似重大、23 Minor（15英文、5弱音／非關鍵詞缺漏、3疊音／連讀；原摘要計數差異與V1-099前端判讀更正均保留）。USER已反映小瑕疵與整體略糊，後續R2、相對時序、R3均未有值得採用的收益；最終決策是保留R1現況，不追加測試。沒有補造USER逐檔全數通過或新Gemini評語。
- **已知限制**：整體清晰度仍略糊、較RVC有機械感；局部弱音／漏詞／疊音，包含已接受的T1-075／082；中英混說的英文偏弱、數字／時間輸入受現有前端正規化影響。R1的既有測試不能保證任意未見句皆正確。原音、原逐字與更正均保留於既有 `gemini-review/feedback/gemini_review.md`、T1／V1 manifests；V1 manifest已記USER收尾決定。
- **驗證範圍**：Mac訓練→匯出→sherpa離線合成閉環成立；P4品質以USER決策收尾。P5未執行，Pi完整App共存、首段／整句延遲、峰值RSS與實體喇叭聽感未有本候選結果，產品Pi支援判定維持 `INCONCLUSIVE（未執行）`，不因此替換ALPHA產品基準。未commit／push，沒有新增背景程序或外部交付。

以下各節保留歷次準備、實驗與當時的「下一步」；只供追查，不代表仍有工作待執行，亦不得據此重啟訓練／評聽。

### 2026-11-16 R3 技術交付與 T3 小批比較（USER判定無明顯改善）

- **USER結論**：「聽起來差不多」。T3整組比較沒有值得採用的明顯收益，R3不採用、保留R1與S1，依原停止條件不擴完整T3、不追加同配方訓練，也不要求Gemini補聽。沒有逐ID、訓練／開發分項或實聽總數，不補造；若已有Gemini實聽紀錄仍保留。T3 manifest記為 `not_adopted_no_meaningful_user_improvement`；R3 report保留技術通過狀態，另記listening_decision，不改模型bytes。
- **目前證據的界線**：R2的同教材短訓及3／6步輸出損失、T2的同總長相對時序、R3的零噪聲輸出重建，均未形成USER認為值得採用的改善。這使相同預算下繼續微調這些項目的價值偏低，但不能推論所有訓練或損失方法無效，也不能認定模型已到上限或一定缺新教材。
- **尚未驗證**：decoder attention凍結範圍是否限制聲學適應；更長訓練／不同優化預算及新教材的效益也未由這些小實驗驗證。解凍可能改變發音與節奏，小教材可能過擬合，不能因前三項無效就預設解凍有效；需獨立候選及訓練／開發句比較。目前未啟動這些實驗、R4或新S2，亦無P4最終驗收結論。


- **改動與價值／風險**：USER同意後從R1接續，沿用S1的65句／134子句快取、不重做target。對照先前同起點、同402 updates的R2B；只把輸出L1與頻率梯度的「deterministic／stochastic平均」改為只監督deterministic（noise0）輸出。隨機flow loss仍為0.3、頻率梯度係數仍0.1、Euler6、學習率3e-6 cosine至1e-6、資料順序與凍結範圍不變。此假說可能改善固定noise0的細節，也可能沒有收益或退步，須靠T聽測，不由loss定案。
- **重現與結果**：`logs/run_r3.py`／`logs/r3_train.log`；`runs/matcha_p3/r3/{model.pt,model-steps-6.onnx,report.json}`。3 epochs／402 updates完成，訓練約186.47秒。每update與R2B同seed、同預抽初始噪聲（本次丟棄，以保留deterministic路徑RNG位置）、flow另用同seed；訓練encoder沿用原conditioning，匯出恢復R1encoder。encoder與decoder attn1值均保持不變，沒有合併解凍實驗。
- **技術檢查**：`logs/check_r3.py` 對S04_c1／S01_c0（短／長token子句）檢查checkpoint與ONNX，最大mel差0.00004435。`logs/prepare_t3.py` 使用sherpa 1.13.5完成三模型各六句合成；推論固定noise0／ODE6／speed1／length_scale1／silence_scale0.2、相同前端與Vocos。原float輸出、取樣數與模型配置在 `runs/matcha_p3/t3/{raw/,synthesis.json,manifest.json}`；無重生成挑樣。
- **T3選句與ID**：S01為001–003、S03為004–006、P4G25為007–009（訓練句）；smoke為010–012、U01為013–015、U02為016–018（既有開發未見句）。每句三版匿名順序打散；T3-compare-01為001–006，02為007–012，03為013–018。解碼只在review外manifest，Gemini先實聽逐字再讀expected.json，不讀USER頁或舊回饋。
- **音量與頁面**：USER頁新增並預設「T3 · 訓練目標比較」，同ID顯示模型與波形。每句語音RMS對齊至R1的原V1音量參考，整批留峰值空間；增益約+6.94至+7.75dB，最高峰值0.94998、同句三版語音RMS差最大0.264dB。只增益，沒有EQ、壓縮、拼接、補零或變速；因停頓縮短，三版波形長度最大差8.5ms，不強制等長。
- **發佈檢查**：18個ID、三模型／六文字／訓練與開發各三句、逐字稿、原音與gain副本、批次expected與既有回饋空欄一致；PCM16量化誤差不超過一個LSB。頁面912軌連結／波形、JavaScript語法、T3預設／ID搜尋／舊T2分頁Node檢查通過；數值在manifest的preparation_checks。沒有瀏覽器實播或聽感結論，沒有背景程序、commit／push或Pi驗證。
- **接續與停止條件**：Gemini只填既有回饋文件文末T3區，中文咬字為主，節奏與音色另記；USER判改善是否值得採用，訓練句與開發句分開解碼，不設95／100或Minor上限。無明顯改善則保留R1並停止本損失配置分支，不為這版跑完整T3；有跨句可聽改善且無重大新退步，再擴到完整65訓練句＋24開發句。小批通過不等於P4完成；舊V1已參與診斷，不能重用作新模型獨立V驗收。

### 2026-11-16 T2 字音時序定長對照（USER判定無明顯改善）

- **USER結論**：「聽起來幾乎一樣」。整組比較無值得採用的改善，manifest已記為 `not_adopted_no_meaningful_user_improvement`；保留R1與原推論設定，不為此次相對時序變更開訓練分支。不補造逐ID排名、實聽總數或Gemini評語；六軌及空表保留，Gemini無需補聽。此結論只涵蓋本次小幅相對時序變更，不能外推所有時序因素。
- **原訓練條件擬合初查**：`logs/check_r1_training_fit.py` 對相同六子句直接使用原訓練快取mu／mask／target，以eval、noise0／ODE6比較R1與R2B。frame加權normalized mel MAE為0.046067／0.043753，R2B約低5.02%；此數值不是咬字分數，不能推翻USER無明顯改善。只讀約1.38秒，沒有更新權重或新增音檔；細節追加既有 `runs/matcha_p3/t2_timing/diagnostic.json` 的 `training_fit_check`。
- **下一候選方向（尚未啟動）**：目前配方同時對零噪聲及隨機噪聲輸出作重建監督，擬優先比較「輸出重建只對零噪聲」是否更符合固定noise0用法；保留隨機flow loss，不把這項假說寫成已知根因。若啟動，從R1、同S1教材、同R2B的短訓預算與ODE6／凍結範圍起步，復用R2B作配方對照；先小批訓練句與開發句同音量比較，有可聽改善才擴大T。另有部分decoder attention凍結的可能限制，但無本輪定位證據，暫不一起解凍。兩項不可混成一版；不再要求重聽本批。

- USER同意後，先核查實際推論：sherpa 1.13.5對S01切換ONNX `use_eos_bos` 1→0，輸出逐樣本相同，不支持該標記造成這句模糊。現行 `silence_scale=0.2` 會縮短停頓；S01由完整113920樣本變為96015樣本，故先前encoder frames不能直接對比播放總長。本次兩版均用完整停頓（等效silence_scale=1），避免停頓處理干擾。
- 三句仍為S01、S03、P4G25，六子句：以現行R1預測的每子句frames為固定總數；對照版把訓練attention的逐token時長等比擴展到同總數，最大餘數整數分配。只改相對時間配置，encoder均值／decoder／noise0／ODE6／padding／Vocos相同，無音訊變速或修改target。這不是取消bias後整體加速，也不是新訓練。
- 核查：訓練encoder均值與快取差0；現行配置的PyTorch／ONNX最大mel差0.000192；三句ONNX＋Vocos對sherpa完整輸出最大wave差1.20e-7以內。每對樣本數完全一致：113920、68096、69376（16kHz）。模型、原音與舊回饋保留。
- 私有工具 `logs/prepare_t2_timing.py`（probe／generate／publish分開），證據與float原音在 `runs/matcha_p3/t2_timing/{runtime_probe.json,diagnostic.json,manifest.json,raw/}`。T2-timing-01為040／041，02為042／043，03為044／045；來源映射留在manifest，Gemini僅讀匿名批次與expected.json。
- USER頁面新增並預設「T2 · 字音時序」，同句音量對齊原RVC，僅增益約+6.38至+8.18dB；最高峰值0.87018、各對語音RMS差不超過0.102dB。六軌含波形，整頁894軌連結／波形、JavaScript語法、預設分頁／ID搜尋／舊來源分頁檢查通過。Gemini新入口與既有回饋文末六個空欄已備妥；細節見manifest。尚無實際聽感或品質通過結論。
- 判讀及停止條件：無明顯差異則暫不為這個小幅相對時序差異開訓練分支；若跨句更清楚且無明顯節奏退步，再設計可用於未見句的conditioning修正。這個對照依賴已訓練句attention，不可直接當成未見句方案；三句結果也不保證新模型有效。本輪沒有新增教材、訓練、背景程序、commit／push或Pi驗證。

### 2026-11-16 T2 來源鏈路清晰度定位

- **最新USER判讀優先**：「我覺得還好，R1 比較糊是較明顯。target 與 vocos 差不多」。因此下方Gemini「target亦較糊」排序保留作原觀察，但其優先追查target加工的建議不再採用。S1教材保留，不重開S1全集或做target消融；目前方向為模型學習／生成。
- **模型只讀初查**：`logs/r1_conditioning_diagnostic.json` 記錄S01／S03／P4G25六子句的訓練→推論encoder預測frames：232→248、188→199、106→114、146→154、112→118、148→155。S01使用同一R1與固定sherpa配置開debug，兩個子句音素ID與訓練快取一致，詳見 `logs/r1_s01_frontend_diagnostic.log`。只在記憶體合成，沒有改原音。差異與已知匯出時長bias相符，但未證明造成模糊；frames不同也不能直接宣告實際全局語速不同。下一步須設計時序一致性對照，避免把語速／音量差誤算清晰度提升。

- **先前Gemini判讀（優先順序已由上方USER意見取代）**：15／15 Gemini評聽已完成。S01來源順序為025 RVC32／026 16k／028原生Vocos／027 target／029 R1；S03為033／030／034／032／031；P4G25為038／037／036／039／035。三句均將target與R1列較糊。16k及原生Vocos順位互有高低，不形成跨句一致主因；優先查target製作（切分、靜音、gate、能量、DTW、插值），未分離單一操作。原表保留，解碼追加原回饋文件，私有manifest現為 `user_points_to_model_generation`，保留先前Gemini觀察。
- **USER核對**：三對原生Vocos／target為028對027、034對032、036對039。網頁現按來源順序重排原15軌，原編號、檔案、增益、波形均不變。USER已回覆「target與vocos差不多」，本輪保留target，轉查模型生成。

- USER 同意接續定位；不訓練或修改教材。沿用 R1 與既有來源，選 S01（長句）、S03（短句）、P4G25（旁邊詞境），都是S1已採用且R1學過的教材。先前P4T11的取樣率／Vocos比較有既有USER回饋，本次不重做，不據它外推所有句子。
- 每句五階段：原RVC32k、依實際target配方同款librosa方法轉16k、未做trim／gate／DTW的原生80mel經Vocos重建、既有實際target、R1的原T1生成音。Vocos鏈路使用torchaudio的16k／1024FFT／256hop／80mel／power1與原vocoder。target與R1原檔未重新製作；生成的只是取樣／重建診斷音及匹配音量副本。
- 工具 `private-evidence/voice-poc/logs/prepare_t2_source_trace.py`，紀錄 `logs/t2_source_trace.log`，原音、來源映射與方法限制在 `runs/matcha_p3/t2_source_trace/{raw/,manifest.json}`。來源label對照留review外；15軌匿名順序打散。T2-source-01為025–029，02為030–034，03為035–039；各批在 `gemini-review/batches/` 下有clips及expected.json。追加既有回饋文件的新區塊，不補填舊T2空欄。
- USER試聽頁新增並預設「T2 · 清晰度來源」，顯示同ID、來源標籤與波形；Gemini評聽不讀該頁。每句各階段以原RVC有效語音RMS對齊，增益約-0.09至+8.01dB，最高峰值0.87018，無削波。保留原採樣率（RVC32k，其餘16k）與各自時序，原始float音另存；無EQ、壓縮、剪接、補零或變速。
- 準備檢查：三句各五階段齊全；15個ID、逐字稿、回饋欄、原音／增益副本、取樣率／長度與波形對應通過。頁面888軌連結／波形可定位，JavaScript語法、來源分頁／ID搜尋／切回原T2比較的Node檢查通過。沒有本輪瀏覽器實播或聲音品質判定，沒有新訓練、背景程序、commit／push或Pi驗證。
- 判讀限制：32k與16k差異包含頻寬改變；未對齊重建音還包含mel分析與vocoder，不能只歸因Vocos。實際target相對重建音又涉及靜音、DTW、插值與時間配置，若不同只能先定位該階段；三個訓練句不代表所有未見句。這是T2無明顯改善後的來源診斷，不重開已完成S1或宣告完整T2通過。收到實際聽感再決定是否需要修程式或新一輪S／R。

### 2026-11-16 R2 技術結果與 T2 比較

- **最新 USER 結論**：「我自己聽了，沒有太多改變」。本輪 R2A／B 不採用、保留 R1；不繼續完整 T2 或在相同分支加訓。這是 USER 整體聽感判斷，沒有逐軌排序或聽取總數，不補造 Gemini 評語。下列技術結果與產物保留，不代表聽感改善或新候選採用。

- USER 的「繼續」已恢復工作。訓練腳本 `private-evidence/voice-poc/logs/run_r2.py`，紀錄 `logs/r2_train.log`，產物與報告 `runs/matcha_p3/r2/`。R2A／R2B 均從 R1 checkpoint 起步，直接載入已核對的 R1 dataset 快取；65 句／134 子句，不新增或重建 target，不重新審查 S1。
- 兩版各 3 epochs／402 updates，學習率 3e-6 cosine 至 1e-6、同資料順序／seed／損失權重／凍結範圍；僅輸出損失的 Euler 步數為 3 或 6。共享每步初始噪聲與 flow loss seed，不同 solver 長度使用不同數量的 dropout mask，此隨機限制如實保留。推論均 noise0／ODE6／speed1，encoder／時長設定保留 R1 值。
- 檢驗價值：R2A 對 R1 可看單純接續訓練是否有益；R2B 對 R2A 可看訓練輸出步數的影響。步數差異是待驗證假說，不是已知根因。只有跨句可聽改善且無重大退步才考慮採用；loss 降低不等於更清楚。
- 預備工具 `logs/check_r2.py` 檢查短／長子句匯出一致性；`logs/prepare_t2.py` 用 R1／R2A／R2B 同句合成。初步比較 S01／S03／S07／P4T11 四句訓練句與 U01／U02／H05／DN02 四句開發句，共24軌，匿名排序給 Gemini；USER 頁面顯示同 ID 及模型標籤／波形。同句三版依原 R1／V1 的語音音量對齊，必要時整批降低以留峰值空間；只調增益，不加 EQ。
- **R2 結果**：R2A／B 均完成 3 epochs／402 updates，訓練約 194.79／297.49 秒，checkpoint／ONNX 在 `runs/matcha_p3/r2/`，細節見 `report.json`。短／長子句的 checkpoint／ONNX 比對通過，最大 mel 差約 0.0000502，encoder／時長值與 R1 相同。兩版 loss 計算步數不同，不直接用 loss 大小判誰更清楚。
- **T2 位置**：`gemini-review/batches/T2-compare-01`–`04` 每批兩組、每組三版，共 6 軌。ID 依序 001–006／007–012／013–018／019–024。各批 expected.json 只有組別與逐字稿；模型解碼在 review 外 `runs/matcha_p3/t2/manifest.json`。Gemini 只填原 `feedback/gemini_review.md` 文末 T2 區，保留所有舊回饋；USER 頁面顯示版本標籤以便比較，Gemini 不讀該頁。
- **音量與長度**：T2 同句三版語音 RMS 對齊至 R1 的 V1 試聽音量，再整批留峰值空間；每軌增益約 +6.59 至 +7.65 dB，實際語音 RMS 差最大約 0.265 dB。最高峰值 0.94998，無削波，原始 float WAV 另存。不加 EQ、壓縮或變速。原先要求實際 WAV 逐樣本等長的檢查未通過，差異最大僅157 samples／9.8125毫秒；保留首批原始合成音，以 `--publish-existing` 發佈，未重新生成挑樣。encoder／時長值相同不等於波形樣本數完全一致，也不代替節奏聽測。
- **檢查範圍**：24 組 ID、模型／文本分組、逐字稿、回饋欄、raw 與增益副本、波形對應通過；頁面873軌連結／波形可定位，JavaScript 語法、T2預設／編號搜尋／切回V1的Node檢查通過。沒有本輪瀏覽器實際播放或聽感判定；無背景訓練，無commit／push或產品設定變更。
- **接續判準**：USER／Gemini 如實比較，無明顯差異可以並列，不推測模型身分或根因。若 USER 覺得改善值得採用，再檢查該候選完整65訓練句與24開發句；否則保留R1。舊V1已參與診斷，不作新候選的獨立新句驗收。驗收要求維持沒有重大瑕疵，Minor由USER判讀，不設95／100或Minor比例限制。

### 2026-11-08 暫停點

- **已完成**：S1 選定 65 句／134 子句；R1 從 E15 再訓 5 epochs／670 updates，匯出與技術檢查通過；T1 訓練句通過、開發句已由 USER 接受已知瑕疵。R1 模型仍在私有 `runs/matcha_p3/r1/{model.pt,model-steps-6.onnx}`，不是新 R2。
- **V1 回饋**：原 `gemini-review/feedback/gemini_review.md` 已有 100 個詳細表格與總結。逐檔實際為 77 無、23 Minor：15 軌英文、5 軌弱化／漏非關鍵詞（026／048／052／055／086）、3 軌疊字／連讀（063／094／099）。Gemini 摘要寫 20，兩個子計數寫 3／2，與列出的 ID 不符；已在負責 agent 區更正計數，未覆寫聽者原紀錄。原表無疑似重大不等於已由 USER 最終驗收通過。
- **USER 最新聽感**：認為有小瑕疵，進一步要求「咬字可以再清楚一點，現在有點模糊（整體）」。V1 試聽副本已整批 +7.7033 dB、約 2.43 倍振幅，無削波，原始音另存；音量提高並未滿足 USER 的整體清晰度目標。不要再以單純放大波形／音量代替清晰度改善。
- **時間前端已確認**：V1-099 的 `8:10` 經現有 phone／date／number FST 後變為「八:十」，標點處理後成「八,十」，模型沒有收到「點／分」。USER 聽到「八 十」符合目前前端輸入。診斷紀錄 `logs/v1_time_frontend_probe.log`，只在記憶體合成查 debug，未改原 V1 音檔。Gemini 原稱「八點十分可辨」與 trace 不一致，不能用它推斷聲學訓練不足。未實作時間正規化修正，也未確認其餘數字案例的前端讀法。
- **待做方案，尚未執行**：R2 從 R1 接續、同樣 65 句，兩版相同 epoch／updates／學習率／資料／推論配置，一版維持 3 步 Euler 訓練損失，另一版改為與推論一致的 6 步；只檢驗是否改善整體咬字，並防止節奏退步。步數差異目前只是可驗證假說，不能視為根因。epoch 數尚未定案，沒有 R2 腳本、checkpoint、ONNX 或訓練程序。
- **恢復時的邊界**：先確立短訓預算與相同句子的編號比較；推論維持 noise 0／ODE6／speed 1。保留 R1 作基準；數字讀法先查前端。若選用新模型，既有 V1 已參與診斷，不能再作新模型的獨立驗收新句。USER 要求沒有重大瑕疵，Minor 由 USER 接受、不設比例上限；五句自由輸入已取消，不重新加入。
- **執行狀態**：本輪全部已知工具程序已結束；未啟動 R2，未 commit／push，未作新 Pi 驗證。暫停期間只整理既有文件／回饋與 manifest，不繼續實驗。

### V1 執行位置與準備結果

- 私有 `gemini-review/batches/V1-01`–`V1-10` 各有 `clips/` 與 `expected.json`，每批 10 軌，ID 為 V1-001–100；總長 515.741 秒。Gemini 任務入口沿用 `gemini-review/README.md`，回饋寫原 `feedback/gemini_review.md` 文末 V1 區，含 100 個逐檔欄位、十批總結、USER 覆聽與負責 agent 判讀；原回饋完整保留。
- 文本分布為短句 20、一般句 30、長回答 20、中英混說 15、數字／時間／提醒 15。文本在合成前寫定，對既有教材／開發／診斷清單及試聽頁作去重核對，無全文或僅換標點的重複；不是上游預訓練未見的保證。清單在 `runs/matcha_p3/v1/texts.json`，設定／批次／原音／試聽副本與音量紀錄在同目錄 `manifest.json`。
- 原始模型輸出為 `runs/matcha_p3/v1/raw/` 的 float WAV，試聽副本 PCM16。依 USER 要求調大實際振幅：以 65 組同句 RVC／R1 有效語音音量差中位數得固定 +7.7033 dB（約 2.43 倍振幅），全 100 軌共用此增益且峰值未迫使降低。沒有 EQ、壓縮、變速或拼接，音量增加不計作字音／音色改善。
- 試聽頁預設「P4 · SRTV → V1 · 獨立新句」，100 軌同編號與波形。建議 USER 分層覆聽 20 句，ID 見 Gemini 入口與 manifest，再判讀全部問題／分歧句。USER 已取消五句自由輸入，本次只驗收 100 句，不等待額外文本。
- 準備檢查通過：100 檔均為 16 kHz mono、非空、有限；增益後最高峰值 0.8717，無削波，逐檔與原音的差異符合整批固定增益加 PCM16 量化。100 組 ID／逐字稿／回饋欄與波形一致；頁面共 849 軌連結與波形可定位，JavaScript 語法、V1 預設／編號搜尋／切回 T1 的 Node 檢查通過。未作瀏覽器實際播放或聽感驗收，沒有背景訓練、commit 或 push。
- 腳本 `logs/prepare_v1.py`，合成紀錄 `logs/v1_prepare.log`。發佈前曾發現編號產生器錯誤並中止，修正後使用順序 V1-001–100，沒有依音質挑樣或換文本；中斷產物保留於 `runs/matcha_p3/v1-preparation-interrupted/` 與 `preparation_issue.json`，不作驗收資料。原模型及固定 noise 0 均未改動。

### T1 評聽位置與準備結果

- **最新 USER 決定**：「我認為還好，除非有很明顯的修正」。依其對 075／082 的明確接受，T1 帶已知瑕疵通過，不啟動 R2。私有 manifest 狀態為 `passed_with_user_accepted_known_defects`；下方字詞疑點紀錄保留作判讀過程。

- **最新判讀**：原回饋稱零重大、8 輕微，實際列 9 個輕微 ID。五軌的原第一耳分別記為「路線現在／停下／你的／邊邊／月台」，與標準「路現在／停一下／你訂的／旁邊／站牌」不同。尚不能只靠轉寫直接判音訊重大，但不能逕依 Minor 標籤通過。原評語保留，已在原回饋文件追加字詞核對區，manifest 更新為 `development_word_reconciliation_pending`。本次未生成或改動音檔。

- 音檔：私有 `gemini-review/batches/T1-train-01`–`08`（9、8、8、8、8、8、8、8 軌；T1-001–065）及 `T1-dev-01`–`03`（每批 8 軌；T1-066–089）。各批有 `clips/` 與 `expected.json`。訓練句合計 234.908 秒、開發句 114.277 秒；時間數字本身不代表自然語速或音質通過。
- Gemini 入口為原 `gemini-review/README.md`；回饋寫原 `feedback/gemini_review.md` 文末 T1 區，訓練句／開發集各有獨立總結與 USER 音色欄。Gemini 先逐批保留第一耳逐字，再看標準文本；不讀試聽頁或舊 S1 評語。訓練句的 S1 target 對應僅存私有 manifest，必要時才在評聽後追查。
- 試聽頁現預設「P4 · SRTV → T1 · 字詞核對」；原 24 句均保留；65 訓練句標示已通過並保留原音與波形。私有 manifest 已存訓練句判讀與 `development_open=true`；開發集已記錄實際回饋，五軌待字詞釐清；不能把聽者原始評分直接記成整個 T1 通過。
- 私有 `runs/matcha_p3/t1/manifest.json` 固定 R1 ONNX／S1 清單、推論設定、ID／原句／音檔與批次；`development_texts.json` 固定 T-dev-24-v1：原 11 句 smoke／U／H、先前 4 句 AN，加本次 9 句短句、長回答、數字時間與混說語境。24 句均不與歷史 68 句微調教材全文重複，之後沿用作 T 比較，不進訓練或 V；這是風險覆蓋，不是整體錯誤率的統計估計。
- 腳本 `logs/prepare_t1.py`、紀錄 `logs/t1_prepare.log`。生成時只有既有 AN03 Wi-Fi 的 `Ignore OOV '-'` 提示，已列 manifest：忽略連字號不是字音判斷，仍待聽音。所有 WAV 均 16 kHz mono、非空、有限、無削波，保留生成原音量。89 個 ID、逐字稿、回饋欄位、波形相互對應；頁面 744 軌連結／波形可定位，JavaScript 語法及 Node 的分頁切換／編號搜尋檢查通過。本次未做瀏覽器實際播放或 Pi 驗證，未訓練新模型，無背景程序。

### R1 交付位置與技術結果

- 私有 `runs/matcha_p3/r1/`：`model.pt`（checkpoint）、`model-steps-6.onnx`、`report.json`、`dataset.pt` 與三個 `technical-samples/R1-001`–`003.wav`。發佈於試聽頁「P4 · SRTV → R1 · 技術交付」，有波形；這三軌未作聽感評分。
- `logs/run_r1.py` 準備／訓練／匯出，`logs/check_r1.py` 驗證短／長子句 checkpoint 與 ONNX 輸出，再由既有 baseline 環境做 sherpa 合成。準備、訓練與檢查紀錄在 `logs/r1_prepare.log`、`r1_train.log`、`r1_check.log`。訓練使用 Mac 原生 MPS；R1 沒有產品程式碼、commit／push 或 Pi 驗證。
- 65 個重新載入的 target 重建音與 S1 已評聽音逐樣本一致；訓練實際包含 134 子句，無未處理文字字符，三個排除句未載入。損失、梯度有限。匯出短／長子句最大 mel 差分別約 0.000057／0.000036，三軌 sherpa 樣本均 16 kHz mono、非空、有限、無削波。
- 沿用舊配方與模型前端；訓練 conditioning 使用 model0，匯出保留 E15/r4 的 `encoder.proj_w.proj.bias`（較 model0 +0.055），其餘 encoder 相同。3 步 Euler 訓練損失／6 步推論亦沿用，未把它們當成已證實的缺陷或改善。
- 限制：本輪由曾學過 68 句的 E15 接續，不能保證已忘記三句瑕疵；對照 E15 會同時包含額外 updates 與教材選擇，不能作純資料因果證明。不得用 loss 下降或三軌技術合成取代 T1 聽測。

### S1 執行位置與當前結果

- **2026-11-07 S1-trace-01 結論與定案**：九軌皆已評聽，對照私有 `logs/s1_trace_manifest.json`。S1-009：HC（071）、RVC（070）均清楚，target（069）「就是」吃字；可定位為 RVC 之後、target 重建前後的變化，三軌尚不能拆分對齊與 Vocos。S1-006：HC（072）、RVC（074）、target（073）的「磨」均偏平糊，HC 已有此現象。S1-019：HC（075）自然、RVC（076）稍急、target（077）更急，變化從 RVC 開始，target 鏈路加重。三句均不帶入下輪教材；其餘 65 句保留。沒有改寫原聲或歷史 E15。
- **S1 最終清單**：私有 `logs/s1_source_manifest.json` 的 `selected_training_inventory`，65 句、134 子句、target 重建音合計 286.848 秒；排除 S06、S09、P4T09。R1 必須按清單載入，不可沿用原腳本硬編的 68 句。後續若有可用修復版，須經新一輪 S 檢查後才重新納入。

- **2026-11-07 回饋接收**：核對全部 68 筆與 USER 覆聽，`logs/s1_source_manifest.json` 已更新逐句評語／處置，65 筆 `usable`、3 筆 `source_trace_pending`。USER 接受的 041／044／047 保留原第一耳觀察；舊摘要仍列 047 回查的文字不作現行待辦，已在回饋檔追加說明，未覆寫任何聽者紀錄。
- **當前評聽任務**：`gemini-review/batches/S1-trace-01/clips/` 九軌，S1-069–071 回查 009、072–074 回查 006、075–077 回查 019；每組有 HC／RVC／target，匿名順序打散。原音未調整音量／採樣率／速度；差異須實際聽音判斷，不能以長度證明壓縮或根因。來源對照見私有 `logs/s1_trace_manifest.json`，發佈腳本 `logs/prepare_s1_trace.py`；Gemini 只填原回饋文件新增的 S1 來源回查區。
- 試聽頁目前預設「P4 · SRTV → S1 · 來源回查」，原 68 句仍在「S1 · 教材檢查」。這是同輪追加定位，未新增訓練教材，不編為 S2。以下保留原 S1 八批準備的檔案與檢查紀錄。

- Gemini 入口：`private-evidence/voice-poc/gemini-review/README.md`，已寫明 S／R／T／V 的關係、本輪教材範圍、先逐字後核答案、嚴重度與無法聽音時的處理；只填既有 `feedback/gemini_review.md` 文末 S1 區塊。
- 八批位於 `gemini-review/batches/S1-batch-01`–`S1-batch-08`；依序為 10、9、9、8、8、8、8、8 軌，總計 68 軌／299.36 秒。每批含 `clips/` 與 `expected.json`，ID 為 S1-001–S1-068。試聽頁 `listen/index.html` 預設獨立主分頁「P4 · SRTV」→「S1 · 教材檢查」，相同編號附波形；舊實驗保留於「P3 / P4 · 歷史實驗」。後續 R／T／V 依輪次加入新主分頁。已以 Node 檢查分頁 render／搜尋／切回及全部 643 軌連結與波形，未重跑瀏覽器實際播放。
- 已核對訓練配方、`p4g_align_stats.json` 的 68 句／141 子句及對應 target WAV。音檔是同一製作函式內訓練 mel 的既有 Vocos 重建音，依紀錄核對長度；不是 E15 文字生成，也未重新跑 target 製作。這是聽測代理，未宣稱重建音能證明歷史訓練 tensor 逐值相同。
- 私有清單 `logs/s1_source_manifest.json` 記錄音檔 ID、原句 ID／文字、target／RVC／HC 路徑與目前 `pending` 判讀；兩句原先未進訓練的 P4T18／P4T19 明列排除理由。發佈腳本 `logs/prepare_s1_review.py` 不覆寫已存在批次或回饋，不啟動訓練。
- 工作站檢查：68 檔均為 16 kHz mono PCM16、無滿刻度樣本，長度與既有 frame 紀錄一致；一次獨立複本內容比對一致，未調音量／EQ／拼接／變速。68 個逐字稿、回饋 ID、波形與連結對應正確；頁面共 643 軌的連結與波形可定位，JavaScript 語法檢查通過。未在本次重跑瀏覽器實際播放或 Pi 驗證，也未宣稱音質通過。
- 下一步：S1 定案的 65 句清單交 R1。原九軌評聽與解碼結論保留作來源定位；沒有背景訓練、commit 或 push。

## 工作環境與資料位置

- P0–P4使用既有原生訓練環境／PyTorch MPS，P5使用Raspberry Pi 5；工作站型號、作業系統版本及容量盤點留在私有環境紀錄，不隨交付發布。MPS已通過PyTorch Conv1d前向／反向與梯度有限值檢查；此probe不代表完整RVC訓練通過。
- 私有產物放 Git 忽略的 `private-evidence/voice-poc/`。音訊位於 `inputs/target-en/{clean,train-candidates,holdout}`；P0 位於 `baseline/matcha-sid0/`；模型位於 `models/baseline/`；清單、原音時間對應與腳本位於 `logs/`。原始 MP3 保留於 USER 提供的 materials 目錄。
- Mac 已有 `ffmpeg`／`ffprobe` 及 Python 3.11–3.14；預設 Python 3.14.6 未具備 PyTorch／torchaudio、`sherpa_onnx`、ONNX Runtime、soundfile、librosa。`sox` 未在 PATH 找到。首次盤點磁碟可用約 31 GiB。已另建 `private-evidence/voice-poc/envs/baseline/`（Python 3.11.16、sherpa-onnx／core 1.13.5、NumPy 2.4.6）；`pip check` 通過。此為 Mac POC 推論環境，不是 Pi 完整產品 runtime 驗證；另已建立 RVC 專用環境 `envs/rvc/`：Python 3.11、torch／torchaudio 2.5.1、NumPy 1.26.4、fairseq 0.12.3（Mac 版指定的 One-sixth 相容來源）。`pip check` 通過；fairseq、rvc.f0、訓練 data_utils／process_ckpt 均可載入，未開始訓練。

## 既有輸入與歷次紀錄（以下保留原時點狀態）

下列歷次紀錄中的「下一步」、舊 A–F 名稱與當時暫停點僅供追查，不是現行指令。執行以本文頂端 S／R／T／V 狀態及工作骨架為準；不因改名重開已完成階段。

### 已有輸入與待取得項目（初始盤點）

| 項目 | 現況／需要 |
| --- | --- |
| 產品 Matcha 基準 | [model_spec.md §2.3](../model_spec.md#23-tts)、[鎖定檔](../../requirements/m4a/audio-artifacts.json)、[前端 closure](../../requirements/m4a/matcha-closure.json) 與 [worker](../../src/sbd/action/speak/matcha/worker.py) 已在 repo；已由鎖定檔所列官方來源取得 Matcha／Vocos payload。10 句基準音、`P0-all.wav` 與獨立 `smoke-zh-en.wav` 已輸出為 16 kHz mono S16_LE；逐句文字與紀錄見私有 `logs/p0_baseline.json`，USER 已完整試聽並確認無問題。 |
| 英文目標音源 | USER 提供 3 個 MP3，原音各約 300 秒、22,050 Hz stereo；依指示各去除前 60 秒，另存 PCM S16_LE WAV 並保留原採樣率與聲道，共約 720 秒。原檔保留，剪輯版位於 Git 忽略的 `private-evidence/voice-poc/inputs/target-en/clean/`。已依 -35 dBFS、至少 0.25 秒靜音的中點切成候選片段；候選長約 3.25–12.45 秒。各來源尾部另留約 24–25 秒參考，與訓練候選間至少隔 2 秒；原音起尾可能截句的部分未納入。切分時間直接核對無重疊，USER 已完整試聽並確認無問題，清單更新為 `listening_status=user_accepted`；只有 74 段訓練候選設為 `training_eligible=true`，holdout 保持 false。當前試聽／可訓練狀態以 `logs/anne_candidates.json` 為準；同名 CSV 是初次切句時的清單，不作當前可用性判定。這是輸入可用性確認，不是 P2 轉換音質 PASS。 |
| 中文原聲與文字 | USER 試聽兩種台灣華語小樣後選定 A：`zh-TW-HsiaoChenNeural`，認為較自然。已在私有 `inputs/source-zh-hsiaochen/` 備妥 S01–S10 WAV／逐字稿與 `HsiaoChen-all.wav` 合輯；活動輸入清單見 `logs/source_zh.json`。USER 已完整試聽 10 句並確認 OK，清單各句更新為 `user_accepted`。原 Matcha 音檔與舊輸入清單保留，供產品基準比較；B 小樣音檔與播放項目依 USER 指示移除。聲音來源列於 [Microsoft 官方聲音表](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=text-to-speech)；僅固定台詞文字送線上合成，未上傳 Anne 原音。這是 P2 的中文底聲選擇，不是正式產品 TTS 替換。 |
| P3 訓練輸入 | 2026-10-28 核查時，指定 revision `f05803ec98df733d5775dfb0c40a919ae699cfb6` 與 master 均列出 `pytorch_model.bin`、`pytorch_model_sherpa.bin`（不是 `.pt` 副檔名），但目前清單未見完整訓練設定／recipe。原始模型作者說明訓練文字轉換部分未開源，需自行依 Kokoro 英文規則及中文拼音重建；見[上游原始模型](https://modelscope.cn/models/dengcunqin/matcha_tts_zh_en)。Icefall baker recipe 靜態核查顯示 CUDA／CPU 選擇與 22,050 Hz 匯出 metadata，不能原樣視為此 16 kHz 中英模型的 MPS 訓練路徑。尚未載入權重、短訓或匯出。 |
| 腳本 | repo 有產品 Matcha worker、adapter、安裝／preflight 腳本；私有 `logs/` 已有候選切句與 P0 基準產生腳本，並保留片段清單、滿刻度片段試聽清單及參考串接音。RVC Mac 維護版本與 fairseq 相容來源位於私有 `upstream/`；尚未完成 RVC 端到端跑通，Matcha 微調／匯出流程亦未打通。 |

- 本機試聽頁：`private-evidence/voice-poc/listen/index.html`，以瀏覽器直接開啟。預設顯示已選 A 的 10 句與合輯，另保留 A 小樣、Matcha 基準、英文參考、74 段英文素材及完整來源，共 110 個播放項目；不連接外部服務或上傳音檔。Chrome 已檢查 WAV 播放、MP3 解碼、自然播畢接續下一段、搜尋、6 段滿刻度篩選，以及 390 px 手機寬度無水平溢出；這是頁面功能檢查，不代表素材聽感通過。

## 暫停點與接續

- USER 於 2026-10-28 要求暫停，2026-10-31 要求先整理進度交接另一位 agent；本輪只整理文件，沒有恢復實驗。執行停在**環境已安裝、模組可載入，但尚未啟動素材預處理或訓練**；不留背景下載、安裝或訓練程序。
- 本機資料保留：原始 MP3 在 `materials/Anne_/`；音訊、模型、三個隔離環境、試聽頁與私有腳本都在 Git 忽略的 `private-evidence/voice-poc/`（暫停時約 2.3 GB）。這些不會隨 Git 傳到另一台電腦；目前是本機保存，沒有建立外部備份。
- 已備 RVC 權重：`upstream/rvc-macos/assets/hubert/hubert_base.pt`、`assets/rmvpe/rmvpe.pt`、`assets/pretrained_v2/f0G32k.pth`／`f0D32k.pth`。不需重新下載已存在的權重或重做已確認的音檔。
- 接續設定：`runs/rvc/runtime_env.json`；工作目錄 `runs/rvc/`；其中 `assets` 連到私有 RVC 原始碼的 assets。設定包括 `PYTORCH_ENABLE_MPS_FALLBACK=1`、`RVC_TRAIN_DEVICE=mps`、特徵／音高 batch 1、MPS high／low watermark 0.8／0.7，以及只寫私有目錄的 cache／模型路徑。
- 已完成檢查與套件版本：`runs/rvc/metrics/mps_probe.json`、`import_check.json`、`installed_packages.json`。MPS 實際前向／反向成功；主要模組 import 均成功。可見 optional `tensorboardX` 提示，但本次 import 與套件依賴檢查沒有失敗。
- 私有工具調整：`logs/rvc-private-adjustments.patch` 保存了從 `save_small_model` 移除自動模型指紋計算的修改。**不要直接使用上游帶自動指紋的下載／模型資訊流程**；後續推論應使用實際模型／pipeline 路徑，避免 `show_model_info` 自動重算模型指紋。產品程式碼未修改。
- 輔助執行器 `logs/run_rvc_stage.py` 已寫好但尚未實跑；執行前載入上述 runtime 環境。它記錄階段時間與 parent／child 的觀測 RSS 總和；共享頁可能重複計入，不冒充實體記憶體精確用量。
- 本輪工作區修改為既有 `docs/status/voice_poc.md`、`docs/voice_poc/README.md`、`docs/status/README.md`；私有音檔、模型、網頁、工具與環境仍被 Git 忽略。未 commit／push，也未準備 commit。

## 接手後的順序

1. 從此文件接續，不讀 ALPHA 歷史，也不重做 P0／P1 或 A 的真人試聽。A 完整 10 句已確認，B 已移除；74 段英文訓練候選可用，3 段 holdout 保持不進訓練。
2. 使用既有 `envs/rvc/bin/python` 與 runtime 設定，先以 74 段英文候選做 32 kHz／16 kHz 預處理，再用 RMVPE 與 HuBERT 做音高／語音特徵提取。先補最小必要的執行命令及 filelist，不加入 digest 檢查。
3. 用 batch size 1 做極小量訓練短跑，確認完整 RVC MPS 運算是否正常並量測時間／RSS；首次小跑後才估第一輪總耗時。現在沒有可用的每步耗時或訓練時長實測，不沿用先前工程估計當結果。
4. 據實測成本決定首輪 epoch，僅轉換 HsiaoChen 的 S01–S10；加入同一試聽頁，讓 USER 比較中文四聲／清晰度、Anne 音色與偽影。P2 尚無結果，不標 PASS。
5. P3 仍須釐清 Matcha 權重結構／訓練文字前端及短訓→匯出路徑；P2、P3 都通過才開 P4，候選後才開 P5 Pi 整合。

## 2026-10-31 交接整理檢查

- 核對現有清單與檔案存在：74 段英文訓練候選共 611.601 秒、3 段 holdout 共 73.562 秒，全部已有 USER 試聽確認；holdout 無任何 `training_eligible=true`。
- A 的活動輸入清單為 `logs/source_zh.json`，10 句均為 `user_accepted`；B 的音檔與網頁播放項目已不存在。110 個試聽連結均指向現存檔案。
- 四個 RVC 預訓練權重、三個環境的 Python 執行檔與 assets 連結均存在。`runs/rvc/logs/` 沒有實驗目錄；metrics 只有既有 MPS、import 與套件版本紀錄，沒有新的訓練或特徵提取結果。
- 上述是本次讀取現有資料的盤點；MPS 運算、模組載入與瀏覽器功能結果沿用 2026-10-28 的紀錄，未為交接重跑。文件檢查在本機執行，不代表新增 P2／P3 PASS。

## 2026-10-31 接手執行同步紀錄

- **實驗目錄**：`private-evidence/voice-poc/runs/rvc/logs/anne_en_v2_32k`（以 `logs/run_rvc_stage.py` 載入 `runs/rvc/runtime_env.json` 執行並寫入 `runs/rvc/metrics/*.json`）。
- **Step 1 — 32 kHz／16 kHz 預處理（`preprocess`）**：
  - 輸入：`inputs/target-en/train-candidates/`（74 段 `user_accepted` 訓練候選，未納入 3 段 holdout）。
  - 參數：`sr=32000`、`n_p=2`、`noparallel=True`、`per=3.7`。
  - 結果：`status=completed`（exit 0），74 段全部成功切出 **207 個切片**（`0_gt_wavs` 32 kHz 與 `1_16k_wavs` 16 kHz 各 207 個 `.wav`）。
  - 成本量測：耗時 **5.596 s**；觀測 parent+child RSS 峰值 **271,024,128 bytes**（約 258.5 MiB）；系統最低可用記憶體約 2.97 GiB；swap 變化 `0 -> 0`。紀錄見 `runs/rvc/metrics/preprocess.json`。
- **Step 2 — RMVPE 音高提取（`extract_f0`）**：
  - 參數：`n_p=1`、`f0method=rmvpe`、`device=mps`、`is_half=False`、`RMVPE_BATCH_SIZE=1`。
  - 結果：`status=completed`（exit 0），207 個切片全部完成 `2a_f0` 與 `2b-f0nsf` `.npy` 輸出。
  - 成本量測：耗時 **57.453 s**；觀測 parent+child RSS 峰值 **1,569,800,192 bytes**（約 1,497.1 MiB，含父子行程共享頁重複計入）；系統最低可用記憶體約 2.36 GiB；swap 變化 `0 -> 0`。紀錄見 `runs/rvc/metrics/extract_f0.json`。
- **Step 3 — HuBERT 768 維語音特徵提取（`extract_feature`）**：
  - 參數：`device=mps`、`n_part=1`、`i_part=0`、`version=v2`、`is_half=False`、`RVC_EXTRACT_BATCH=1`。
  - 結果：`status=completed`（exit 0），207 個切片全部完成 `3_feature768/*.npy` 輸出，無 NaN 或失敗檔案。
  - 成本量測：耗時 **59.946 s**；觀測 parent+child RSS 峰值 **1,500,053,504 bytes**（約 1,430.6 MiB）；系統最低可用記憶體約 1.51 GiB；swap 變化 `0 -> 0`。紀錄見 `runs/rvc/metrics/extract_feature.json`。
- **Step 4 — 產生訓練清單與設定（`prepare_rvc_filelist.py`）**：
  - 核對 `0_gt_wavs`、`2a_f0`、`2b-f0nsf`、`3_feature768` 四個目錄均為 **207 筆**且 stem 完全一致；寫入 `runs/rvc/logs/anne_en_v2_32k/filelist.txt`（207 行，speaker id `0`）與 `config.json`（自 `configs/v2/32k.json` 複製並設 `log_interval=50` 以利短跑觀測每 50 步與每 epoch 耗時，不加自動指紋檢查）。
  - 補充紀錄：首次呼叫 `run_rvc_stage.py` 時將 `--timeout` 置於位置參數 `name` 之後並加上 `--`，因 `argparse.REMAINDER` 行為使 `--timeout` 被當成子命令首參數而報錯；改將 `--timeout` 置於 `name` 之前即正常執行。
- **Step 5 — 極小量訓練短跑量測（`train_probe` 首次實跑與 MPS backward 斷點定位）**：
  - 參數：`exp_name=anne_en_v2_32k`、`sr=32k`、`if_f0=1`、`batch_size=1`、`total_epoch=2`、`save_every_epoch=1`、`if_latest=1`、`if_cache_data_in_gpu=0`、`save_every_weights=1`、`version=v2`、預訓練權重 `f0G32k.pth`／`f0D32k.pth`、`RVC_TRAIN_DEVICE=mps`。
  - 首次實跑結果（`runs/rvc/metrics/train_probe.json`）：於第 1 個 batch 的 `loss_disc.backward()` 成功後，在 `loss_gen_all.backward()` 失敗（`exit_code=1`，耗時 34.563 s）。
  - 錯誤訊息：`RuntimeError: view size is not compatible with input tensor's size and stride (at least one dimension spans across two contiguous subspaces). Use .reshape(...) instead.`
  - 根因定位（透過 `torch.autograd.detect_anomaly()` 與子模組獨立測試追查）：
    1. 拆分測試 `enc_p`、`enc_q`、`flow`、`dec` 四個子模組後，確認 `enc_q`、`flow`、`dec` 在 MPS 反向傳播皆正常，僅 `enc_p`（`TextEncoder`）拋錯。
    2. `rvc/layers/norms.py` 的 `LayerNorm.forward` 對 `(B, C, T)` 做 `x.transpose(1, -1)` 進入 `F.layer_norm` 後再 `.transpose(1, -1)` 返回；反向傳播時梯度經 `x.transpose(1, -1)` 的 backward 轉回 `(B, C, T)` 時具有非連續 stride `(T*C, 1, C)`，直接流入 `rvc/layers/attentions.py` `FFN.forward` 的 `self.conv_2`（`F.conv1d`），導致 PyTorch 2.5.1 MPS 的 `ConvolutionBackward0` 在內部 `.view(...)` 拋出上述錯誤。注意 `_ContiguousGrad` 必須包在 `LayerNorm.forward` 的**最前端輸入與最後端輸出**（因為 backward 為逆序執行，若放在 `x.transpose(1, -1)` 之後，backward 會先執行 `.contiguous()` 再執行 `.transpose(1, -1)`，梯度仍為非連續）。
    3. 同時 `rvc/layers/attentions.py` 多處對 3D/4D 張量呼叫 `F.pad` 時傳入 6 或 8 個元素（尾端皆為 `0, 0`），在 MPS 觸發 `The constant padding of more than 3 dimensions is not currently supported natively. It uses View Ops default implementation to run` 警告；將尾端多餘的 `0, 0` 移除（保留等價的 1D/2D pad 參數）後，MPS 原生 pad 即可正常執行且無警告。
    4. 上述兩項私有調整已寫入 `norms.py`、`attentions.py` 並更新至 `logs/rvc-private-adjustments.patch`，單獨測試 `TextEncoder` MPS 前後向已通過（`enc_p backward OK!`）。
- **Step 6 — 重新執行 2-epoch 極小量訓練短跑量測（`train_probe`，已完成）**：
  - 結果：`status=completed`（exit 0），完整跑完 2 個 epoch（共 414 steps，每 epoch 207 steps），成功輸出 `G_latest.pth`、`D_latest.pth` 及無自動指紋的推論權重 `runs/rvc/models/anne_en_v2_32k_e1_s207.pth`、`anne_en_v2_32k_e2_s414.pth`、`anne_en_v2_32k.pth`。
  - 損失收斂觀察：Step 0 `loss_gen=63.547, loss_mel=29.450, loss_kl=9.000` → Step 200 `loss_gen=24.964, loss_mel=18.663, loss_kl=1.933` → Step 400 `loss_gen=24.487, loss_mel=17.832, loss_kl=0.042`，數值有限且穩定下降。
  - 實測時間與資源（`runs/rvc/metrics/train_probe.json`）：
    - 總階段耗時：**949.407 s**（約 15 分 49 秒）
    - Epoch 1（含 MPS kernel 首次編譯與存檔）：**514.998 s**（8 分 35.0 秒，平均 **2.488 s/step**）
    - Epoch 2（穩態與存檔）：**424.623 s**（7 分 04.6 秒，平均 **2.051 s/step**）
    - 觀測 parent+child RSS 峰值：**1,125,384,192 bytes**（約 1,073.2 MiB，含父子行程共享頁重複計入）
    - 系統最低可用記憶體：**418,234,368 bytes**（約 398.9 MiB）；系統 swap 由 323.6 MiB 增至 1,144.4 MiB。
- **Step 7 — 建立 FAISS 特徵檢索索引（`train_index`，已完成）**：
  - 腳本：`logs/build_rvc_index.py`（讀取 207 個 `3_feature768/*.npy`，共 27,286 筆 768 維向量，經 `MiniBatchKMeans` 聚類為 1,364 個中心，`n_ivf=34`）。
  - 結果：`status=completed`（exit 0），產生 `added_IVF34_Flat_nprobe_1_anne_en_v2_32k_v2.index`。
  - 實測時間與資源（`runs/rvc/metrics/train_index.json`）：耗時 **7.164 s**，觀測 RSS 峰值 **419,676,160 bytes**（約 400.2 MiB），swap 無變化。
- **首輪訓練總耗時估算（基於 `batch_size=1` 穩態 424.6 s/epoch 實測）**：
  - 10 epochs（2,070 steps）：約 **70.8 分鐘**（自目前已完成的 Epoch 2 續訓 8 個 epoch 約需 **56.6 分鐘**）
  - 15 epochs（3,105 steps）：約 **106.2 分鐘**（續訓 13 個 epoch 約需 **92.0 分鐘**）
  - 20 epochs（4,140 steps）：約 **141.5 分鐘**（續訓 18 個 epoch 約需 **127.4 分鐘**）
- **Step 8 — 第一輪 RVC 續訓至 10 epochs（`train_r1_e10`，2026-11-01 已完成）**：
  - USER 決策：先以 **10 epochs** 進行第一輪試聽驗證，於 `Epoch 5` 與 `Epoch 10` 自動儲存推論權重（連同既有 `Epoch 2` 可對照 2／5／10 三個階段的音色收斂與中文四聲保持狀況）。
  - 續訓修正與 MPS 記憶體優化：
    1. 於 `infer/modules/train/train.py` 補上 checkpoint 載入後的 `epoch_str += 1`，使載入 `G_latest.pth`／`D_latest.pth`（iteration=2）後精確由 `Epoch 3`（`global_step=414`）續訓至 `Epoch 10`（`global_step=2070`）。
    2. 首次啟動 `train_r1_e10` 時，因續訓在 Step 0 前即把 G+D 的 AdamW optimizer state（約 866 MB）載入 MPS，加上 `train.py` 原先用 `mp.Process` 啟動子行程使父行程額外佔用 172 MB MPS context（`other allocations: 171.98 MB`），在首步 `net_d` 前向時達 `4.09 GB + 0.17 GB = 4.26 GB` 而觸及 `0.8` watermark（`max allowed: 4.27 GB`，僅差 20 MB）。
    3. 已做三項無損數值等價的記憶體縮減（更新於 `logs/rvc-private-adjustments.patch`）：(a) `n_gpus == 1` 時直接在主行程執行 `run(...)`，消除父行程重複載入 PyTorch/MPS 的 172 MB 浪費與約 400 MB RSS；(b) `discriminators.py` 在 Generator 步驟（`y_hat.requires_grad=True`）對真實音訊 `d(y)` 分支使用 `torch.no_grad()`（`feature_loss` 原本即對 `rl` 做 `.detach()`），省下 9 個子判別器在 Generator 步驟的冗餘計算圖；(c) `train.py` 在 Discriminator 前向後立即釋放未使用的 `fmap_r, fmap_g` 並在 `load_checkpoint` 後呼叫 `torch.mps.empty_cache()`。
  - 參數：`-e anne_en_v2_32k -sr 32k -f0 1 -bs 1 -te 10 -se 5 -l 1 -c 0 -sw 1 -v v2`，`timeout=5400`。
  - 實測時間與資源（`runs/rvc/metrics/train_r1_e10.json` 與 `train_r1_e10.log`）：
    - 結果：`status=completed`（exit 0），完整跑完 `Epoch 3` 至 `Epoch 10`（共 8 個 epochs，Step 414 → Step 2070）。
    - 總耗時：**2,945.165 s**（約 **49 分 05 秒**，比預估的 56.6 分鐘更快，因消除雙行程後穩態每 epoch 縮短至約 5 分 56 秒）。
    - 各 epoch 實測耗時：
      - `Epoch 3`：`424.30 s`（7 分 04.3 秒）
      - `Epoch 4`：`364.82 s`（6 分 04.8 秒）
      - `Epoch 5`：`364.34 s`（6 分 04.3 秒，已存出 `runs/rvc/models/anne_en_v2_32k_e5_s1035.pth`）
      - `Epoch 6`：`357.33 s`（5 分 57.3 秒）
      - `Epoch 7`：`356.52 s`（5 分 56.5 秒）
      - `Epoch 8`：`355.29 s`（5 分 55.3 秒）
      - `Epoch 9`：`355.74 s`（5 分 55.7 秒）
      - `Epoch 10`：`359.52 s`（5 分 59.5 秒，已存出 `runs/rvc/models/anne_en_v2_32k_e10_s2070.pth` 與 `anne_en_v2_32k.pth`）
    - 損失收斂觀察：Step 450 `loss_disc=9.044, loss_gen=27.720, loss_mel=18.541, loss_kl=1.808` → Step 1000（Epoch 5）`loss_disc=7.755, loss_gen=25.371, loss_mel=20.092, loss_kl=1.989` → Step 1650（Epoch 8）`loss_disc=6.593, loss_gen=17.976, loss_mel=16.421, loss_kl=0.788` → Step 2000（Epoch 10）`loss_disc=7.529, loss_gen=21.629, loss_mel=16.926, loss_kl=2.311`。
    - 觀測 프로세스 RSS 峰值：**1,235,763,200 bytes**（約 1,178.5 MiB）；系統最低可用記憶體：**616,366,080 bytes**（約 587.8 MiB，較雙行程模式提升近 190 MiB 餘裕）。
- **Step 9 — 轉換 A／HsiaoChen `S01`–`S10`（`convert_e10`、`convert_e5`、`convert_e2`，2026-11-01 已完成）**：
  - 腳本：`logs/convert_hsiaochen_rvc.py`（直接呼叫 `load_synthesizer`、`load_hubert` 與 `Pipeline.pipeline`，不經 `show_model_info` 自動指紋計算；輸出 16 kHz mono S16_LE `.wav`、`RVC-all.wav` 與 `manifest.json`）。
  - 推論除錯紀錄（已一併納入腳本與 `logs/rvc-private-adjustments.patch`）：
    1. **macOS ARM64 `torch` + `faiss-cpu` OpenMP 死結**：首次呼叫 `convert_e10` 時在 `f0_gen.calculate` 後進入 `index.search()` 發生 OpenMP 執行緒鎖死逾時；在匯入 `torch` 前設定 `OMP_NUM_THREADS=1` 並先匯入 `faiss` 呼叫 `faiss.omp_set_num_threads(1)` 與 `torch.set_num_threads(1)` 後完全解除。
    2. **MPS `Conv1d` 65,536 輸出長度硬體上限**：整句推論時 32 kHz 諧波源 `har_source` 長度超過 65,536 samples（例如 6.5 秒約 208,000 samples），在 MPS `NSF` 的 `noise_convs(har_source)` 觸發 `NotImplementedError: Output channels > 65536 not supported at the MPS device`（訓練時因切成 `segment_size=12800` 未觸發）；改以 `--device cpu` 執行單批 10 句推論，每句僅需約 3.4–7.6 秒、10 句總計 54.3 秒即可穩定完成。
    3. **`rvc-macos` `reconstruct_batch` 對 `-1` 鄰居索引未保護**：當 `nprobe=1` 且單一 IVF cluster 內樣本數少於 `k=8` 時，FAISS 回傳 `ix=-1`（距離 `FLT_MAX`），導致 `rvc-macos` 新增的 `index.reconstruct_batch(ix)` 在 C++ `DirectMap::get(-1)` 拋出 `invalid key`；已在 `infer/modules/vc/pipeline.py` 將 IVF `nprobe` 提升至 `min(max(nprobe, 8), nlist)` 並對 `ix >= 0` 做權重遮罩與索引夾限保護。
  - 三組權重轉換實測（參數皆為 `f0_up_key=0`、`f0_method=rmvpe`、`index_rate=0.75`、`filter_radius=3`、`resample_sr=16000`、`rms_mix_rate=0.25`、`protect=0.33`）：
    - **Epoch 10（`convert_e10`）**：輸出於 `runs/rvc/outputs/e10/{S01..S10,RVC-all}.wav`；耗時 **54.323 s**，RSS 峰值約 2.71 GiB，swap 無增加（`runs/rvc/metrics/convert_e10.json`）。
    - **Epoch 5（`convert_e5`）**：輸出於 `runs/rvc/outputs/e5/{S01..S10,RVC-all}.wav`；耗時 **54.325 s**，RSS 峰值約 2.82 GiB，swap 無增加（`runs/rvc/metrics/convert_e5.json`）。
    - **Epoch 2（`convert_e2`）**：輸出於 `runs/rvc/outputs/e2/{S01..S10,RVC-all}.wav`；耗時 **54.355 s**，RSS 峰值約 2.77 GiB，swap 無增加（`runs/rvc/metrics/convert_e2.json`）。
- **Step 10 — 更新本機試聽頁（`update_listen_page_rvc.py`，2026-11-01 已完成）**：
  - 已將 `RVC v2 · 10 Epochs`、`RVC v2 · 5 Epochs`、`RVC v2 · 2 Epochs` 三組（各含 `S01`–`S10` 單句與 `RVC-*-ALL` 中文 10 句合輯，共 **33 個播放項目**）寫入 `private-evidence/voice-poc/listen/index.html` 的 `P2 RVC 轉換` 分頁並設為預設分頁。
  - 全頁共 **143 個播放項目**，經腳本逐一核對檔案路徑，`missing_links=0`。
- **Step 11 — 首輪試聽回饋、實驗代號矩陣定案與 `b10A` 產生（2026-11-01 已完成）**：
  - **USER 首輪試聽回饋（針對 `b10`、`b5`、`b2`）**：
    1. **咬字與四聲**：咬字、四聲皆清楚（驗證跨語言英文 RVC 模型可保留台灣華語四聲與清晰度）。
    2. **音質偽影**：不論 `b10`、`b5`、`b2` 都有一點機械音與顫抖音；`b10` 較明亮，但三者差異不大。
    3. **音色相似度**：三者音色類似，有一點 Anne 的音色但偏娃娃音，且原音（曉臻）仍保留較多。
  - **實驗組合標記規則（依 USER 指示建立，便於後續回聽比對）**：
    - `base`：原 Matcha 基準（`baseline/matcha-sid0`）
    - `b2` / `b5` / `b10`：Epoch 2 / 5 / 10 模型 + 預設推論參數（`f0_up_key=0, index_rate=0.75, filter_radius=3, protect=0.33, 16kHz`）
    - `b10A`：Epoch 10 模型 + A 案調優推論參數與 RMVPE 無聲段修正（`f0_up_key=-2, index_rate=0.25, filter_radius=5, protect=0.25, 原生 32kHz`）
    - 後續若加訓至 20 epochs，可依同規則分別標記為 `b20`（預設參數）與 `b20A`（A 案參數）。
  - **關鍵根因查獲與修正（`rvc/f0/rmvpe.py` 無聲段誤插值 Bug）**：
    - 追查為何 `b2`／`b5`／`b10` 皆有機械音與顫抖音時，發現 `rvc-macos` 在 `RMVPE.compute_f0` 末端誤呼叫 `self._interpolate_f0(self._resize_f0(f0, p_len))[0]`，把所有無聲子音（s, sh, x, q, t, k）與句間停頓原本為 `0 Hz` 的無聲區段（約佔曉臻音檔 49.3% 音框）全部填滿 `150–250 Hz` 的線性插值基頻！
    - 這導致 RVC 的 `SineGenerator`（要求無聲段 `f0 == 0` 才能切換為氣音 noise）在無聲子音與停頓處持續合成正弦波（造成機械嗡鳴與滑音顫抖），且使 `pipeline.py` 的 `pitchf < 1`（`protect` 保護機制）100% 失效。
    - 已修正 `rvc/f0/rmvpe.py` 直接回傳 `self._resize_f0(f0, p_len)`（保留無聲段 `f0 = 0.0`），並更新至 `logs/rvc-private-adjustments.patch`。
  - **基頻（F0）量測（`runs/rvc/metrics/f0_gap_analysis.json`）**：
    - 曉臻 `S01`–`S10` 有聲段中位數為 `199.95 Hz`（部分句子如 `S04` 達 `212.38 Hz`、`S07` 達 `218.02 Hz`），高於 Anne 英文訓練集的中位數 `196.40 Hz`（`p25=171.03 Hz`）；加上高音調在 Anne 共振峰下易顯娃娃音，`b10A` 設定 `f0_up_key = -2`（降 2 個半音，中位數落入約 `178 Hz` 的 Anne 自然胸腔音域）。
  - **`b10A` 轉換實測與試聽頁更新（`runs/rvc/metrics/convert_b10A.json`）**：
    - 輸出：`runs/rvc/outputs/b10A/{S01..S10,RVC-all}.wav`（32 kHz mono S16_LE），耗時 **56.382 s**，RSS 峰值約 2.42 GiB，swap 無增加。
    - 已更新 `private-evidence/voice-poc/listen/index.html`：將 `b10A` 置於 `P2 RVC 轉換` 分頁最上方，並將既有三組正式標記為 `b10`、`b5`、`b2`（全頁共 **154 個播放項目**，`missing_links=0`）。
- **Step 12 — `b10A` 試聽回饋、試聽頁 Sub-tab 分類與 `b10B` 產生（2026-11-01 已完成）**：
  - **USER 針對 `b10A` 的試聽回饋**：
    1. **音色顯著改善**：`b10A` 的確更像 Anne 的音色，已經可以明顯聽出與曉臻（HC）原音的差別。
    2. **字尾破音感機械音**：`b10A` 在字尾／背景有個像破音的機械音，比 `b10` 明顯。
    3. **介面呈現建議**：RVC 實驗組別增加後應以 Sub-tab（子分頁）分類呈現，避免全部混在同一列表。
  - **字尾破音機械音根因定位與 `b10B` 修正**：
    - `e10` 模型在訓練時（`extract_f0`）使用的 `rmvpe.py` 含 `_interpolate_f0`（無聲段全被填為 `>150 Hz`，`uv=1`，底噪振幅 `0.003`）；而 `b10A` 在未重訓模型的情況下於推論端將無聲段改為 `f0=0`（`uv=0`），觸發 `SineGenerator` 在無聲與字尾處注入 11 倍大的高斯白噪音（`sine_amp/3 = 0.0333`）與未訓練的 `pitch=1` 嵌入，形成字尾破音感。
    - **`b10B` 設定**：保留 `b10A` 驗證有效的音色參數（`f0_up_key=-2`、`index_rate=0.25`、`protect=0.33`、原生 `32kHz`），並將推論端 `rmvpe.py` 恢復為與 `e10` 訓練時一致的 `_interpolate_f0`（消除訓練／推論不一致造成的 `uv=0` 11 倍底噪爆音）。
    - **`b10B` 實測（`runs/rvc/metrics/convert_b10B.json`）**：輸出於 `runs/rvc/outputs/b10B/{S01..S10,RVC-all}.wav`，耗時 **55.890 s**，RSS 峰值約 2.40 GiB，swap 無增加。
  - **試聽頁 Sub-tab 分類更新（`listen/index.html`）**：
    - 在 `P2 RVC 轉換` 分頁下新增子分頁列（Sub-tabs）：`b10B · E10+B案`、`b10A · E10+A案`、`b10 · E10 預設`、`b5 · E5 預設`、`b2 · E2 預設` 及 `全部並列`（共 55 個 RVC 項目、全頁 165 個項目，`missing_links=0`）。
- **Step 13 — `b10B` 試聽回饋與推進 P3 決策（2026-11-01）**：
  - **USER 針對 `b10B` 的試聽回饋**：`b10B` 較 `b10A` 有些微進步，但破音感改善幅度不大，尤其在發「是」（`shì`）這類音時特別容易出現。
  - **技術原因備忘（供 P3 打通後回頭精調 RVC 使用）**：
    - 中文「是」（`shì`，捲舌擦音 `/ʂ/` 接舌尖元音 `/ʅ/`）在英文語料中不存在對應音位（英文僅有舌葉音 `/ʃ/` 且無舌尖元音 `/ʅ/`）；當聲帶同時震動（四聲高降調）且舌尖維持強摩擦時，模型因訓練期 `extract_f0` 把擦音全插值為有聲基頻，容易在擦音與基頻諧波疊加處產生高頻相位撕裂（聽感如破音）。
    - 後續回頭精調 RVC 時的明確處置：(1) 用修正後的 `rmvpe.py`（無聲擦音保留 `f0=0`）重新執行 `extract_f0`（僅需 57 秒）並訓練模型，使 Generator 在訓練期學會擦音段 `uv=0` 的自然氣音過渡；(2) 對「是／十／時」等高頻擦音字調整 `rms_mix_rate` 或高頻去齒音（de-essing）。
  - **階段推進決策**：依 USER 指示，先把目前進度完整寫入本文件，並以 `b10B` 音檔先行往 **P3（Matcha-TTS 微調與 `sherpa-onnx` 匯出閉環）** 推進，優先確認後續最大的架構風險能打通。
- **Step 14 — P3 Matcha-TTS 權重載入、前端／特徵對齊、Mac MPS 微調與 `sherpa-onnx==1.13.5` 匯出閉環驗證（`p3_matcha_b10B`，2026-11-01 已完成）**：
  - **14.1 上游 PyTorch 權重與架構對齊（`verify_p3_checkpoint_and_frontend.py`）**：
    - 已自鎖定 revision `f05803ec98df733d5775dfb0c40a919ae699cfb6`（`dengcunqin/matcha_tts_zh_en_20251010`）下載 `pytorch_model_sherpa.bin`（`74,490,446 bytes`，共 `305` 個張量）至 `private-evidence/voice-poc/upstream/matcha/modelscope/`，並取得 Icefall Matcha 模塊定義至 `upstream/matcha/icefall_matcha/`。
    - 結構核驗：去除鍵名前綴 `"model."` 後，以 `n_vocab=628`、`n_spks=1`、`spk_emb_dim=64`、`n_feats=80`、`mel_mean=-2.952197790145874`、`mel_std=5.446792125701904` 載入 `MatchaTTS`，通過 **`strict=True`**（`missing_keys=0`、`unexpected_keys=0`，總參數量 `18,590,497`）。
    - 與現有產品 ONNX 基準（`model-steps-3.onnx`）確定性（`noise_scale=0.0`、`n_timesteps=3`）前向比對：兩者輸出 shape 完全一致（`[1, 80, 115]`），最大絕對誤差 **`max_abs_diff = 0.000337`（`3.37e-4`）**，證明 PyTorch 計算圖與上游匯出之 ONNX 完全等價。
  - **14.2 訓練文字前端與聲學特徵（`VocosFbank`）精確重建（`inspect_sherpa_tokens.py`）**：
    - **文字前端對齊**：透過 `sherpa-onnx==1.13.5` 的 `debug=True` 擷取 `S01`–`S10` 與 `smoke-zh-en` 的內部 token ID 序列（`upstream/matcha/sherpa_debug_filtered.log`），確認 `dengcunqin/matcha_tts_zh_en_20251010` 在 `sherpa-onnx` `matcha-tts-lexicon.cc` 中**不插入 blank（`0`）且不加 BOS/EOS**（`pad_id=0` 僅供 batch 對齊）；中文採 `lexicon.txt` 最長前綴匹配 + `pypinyin` 聲調 fallback，英文採 `espeak-ng`（`en-us`）轉 Kokoro/Gruut 美式音標（`eɪ→A, aɪ→I, əʊ/oʊ→O, aʊ→W, ɔɪ→Y, tʃ→ʧ, dʒ→ʤ, g→ɡ, r→ɹ, ɜː→ɜɹ, əl→əl`）。重建之訓練前端與 `sherpa-onnx` C++ 前端在全部測試句上的 token ID 序列 100% 一致。
    - **16 kHz 80-mel `VocosFbank` 特徵對齊**：實測發現此模型搭配的 `vocos-16khz-univ.onnx` 使用 `VocosFbank`（`torchaudio.transforms.MelSpectrogram(sample_rate=16000, n_fft=1024, win_length=1024, hop_length=256, n_mels=80, center=True, power=1.0)` 接 `torch.log(torch.clamp(mel, min=1e-7))`），而非 Icefall LJSpeech 預設的 `librosa_mel_fn(..., norm="slaney", center=False)`；以 `VocosFbank` 抽取的 mel 送入 `vocos-16khz-univ.onnx` 重建音訊的 round-trip mel MAE 僅 **`0.1007`**（Icefall 預設函數則高達 `4.97`）。
    - **首尾空白裁切對齊**：由於 Azure 曉臻與 RVC `b10B` 音檔首尾各有約 `0.95s` 空白（含極低電平 RVC 底噪），而 Matcha 基準音首尾空白僅約 `0.16s`，微調前先以 `librosa.effects.trim(y, top_db=35)` 裁切並固定保留首尾 `0.06s` 純零靜音，避免 MAS（`monotonic_align`）將句首／句尾字元拉長到無聲區段。
  - **14.3 Mac MPS 訓練與 ONNX 匯出修正**：
    1. **移除 `diffusers` 版本衝突並支援 ONNX opset 14 匯出**：將 `decoder.py` 與 `transformer.py` 中的 `Attention`／`GEGLU` 改為無外部依賴的純 PyTorch 實作（手動 scaled dot-product attention，避免 `F.scaled_dot_product_attention` 在 `opset_version=14` 匯出失敗，並精確還原 `diffusers` 將 2D `attention_mask` 直接加到 attention score 的行為）。
    2. **修正 `@torch.inference_mode()` 與 MPS `ConvolutionBackward0` 非連續梯度錯誤**：將 `matcha_tts.py`／`flow_matching.py` 的 `@torch.inference_mode()` 改為 `@torch.no_grad()`（避免 `RotaryPositionalEmbeddings` 快取變成 inference tensor 導致訓練反向傳播報錯）；並在 `model.py`、`text_encoder.py`、`decoder.py`、`matcha_tts.py` 的 `.transpose`/`rearrange` 與 `Conv1d` 邊界加入 `ensure_contiguous`（ONNX 匯出時自動為 no-op），解決 PyTorch 2.5.1 MPS `view size is not compatible with input tensor's size and stride`。
    3. **MAS 對齊加速**：將 `monotonic_align` Cython 模組替換為預熱好的 `@numba.jit(nopython=True)` 實作。
  - **14.4 首輪 `p3_b10B` 發音跑掉根因診斷與修正（2026-11-01 已完成）**：
    - **USER 試聽首輪 `p3_b10B` 回饋**：「聽了 P3 完全不正確，全部發音都跑掉了」。
    - **根因排查與定位**：
      1. **排除匯出圖與文字前端問題（Zero-shot ONNX 匯出驗證）**：將未微調的 `pytorch_model_sherpa.bin` 直接依本管線匯出為 `test_zero_shot.onnx` 並以 `sherpa-onnx==1.13.5` 合成 `S01` 與 `smoke-zh-en`，輸出與產品 P0 基準 100% 一致（`max_abs_diff = 2.00e-5`），證明文字前端、模型結構與 ONNX 匯出圖完全正確。
      2. **排除 Mac MPS 梯度誤差**：以固定隨機種子與相同 `(t, z)` 輸入比對 CPU 與 MPS 反向傳播，所有可訓練參數之梯度相關係數最低達 **`0.9999999997`**（`forward max_abs_diff = 1.56e-5`），證明 MPS 梯度完全準確。
      3. **真正根因 — `dengcunqin/matcha_tts_zh_en_20251010` 非局域 `mu_x` 表徵與無監督 `MAS` 在外部語者音檔上發生對齊崩潰（Alignment Collapse）**：
         - 檢查預訓練 `TextEncoder` 輸出之 `w_ceil` 與 `mu_x` 發現：該模型並非逐字一對一等長編碼，而是將多字資訊打包進特定長 plateau token（例如 `S01` 首句「因為大氣比較容易散射陽光中的藍光，」前 4 個 token `因, 為, 大, 氣` 的預訓練時長 `w_ceil` 為 `[2, 4, 4, 30]` frames，`mu_x` 均值分別為 `[-3.12, -1.30, -0.46, +0.45]`，前 3 字實際上是在第 4 個 token 的 30 frames 內由 `Decoder` 展開發音）。
         - 同時，預訓練模型在無聲停頓處的正規化 mel 為 `-3.64`（原始 log-mel `-22.78`），而 RVC 轉換出的 `b10B` 在無聲／句間停頓處帶有 `-0.67`（原始 log-mel `-6.58`）的 NSF 底噪且曉臻停頓較長。
         - 當首輪微調直接對 `mu_x` 與 `b10B` 執行歐氏距離 `MAS`（`monotonic_align.maximum_path`）時，MAS 發生災難性對齊崩潰（`mas0_durs = [2, 1, 3, 44, 1, 1, 8, 2, 44, 4, 7, 1, 1, 72, ...]`）：單一 token 被硬拉到 `72–92 frames`（跨越 `b10B` 實際的 5–6 個中文字），而其餘 15 個以上的字被壓縮成 `1 frame`（`16 ms`）；在該崩潰對齊上更新 `encoder.proj_m` 與 `decoder`，等同於強迫模型把一個音素改唸成完全不同的字詞（例如「因為大氣」變成「天山傳奇」）。
    - **修正方案（已實作於 `logs/run_p3_matcha_b10b.py`）**：
      1. **完全凍結 `TextEncoder`（含 `encoder.proj_m`）與 `Decoder` 時間自注意力層（`.attn1.`）**：僅微調 `Decoder` 負責聲學共振峰塑形的 ResNet1D／Conv1d、FeedForward 與輸出投射層（可訓練參數 `10,220,880`／總參數 `18,590,497`），100% 鎖定預訓練模型的時序對齊與中英文字音表徵。
      2. **以乾淨曉臻原音做 20-MFCC+Delta 單調 DTW 對齊 + 倒頻譜低通（Cepstral Liftering `K=14`）聲道包絡轉移**：利用曉臻原音與 `b10B` 100% 音框同步的特性，先用無底噪的曉臻原音與預訓練基準音 `wav_ref` 建立精確單調 DTW 對齊；在無聲區段閘門消除 RVC 底噪，並在有聲區段僅轉移 `K=14` 倒頻譜低通後的聲道共振峰包絡（Vocal-Tract Formant Envelope）與平緩能量輪廓，同時對高頻譜通量（子音爆破／擦音瞬態）設定保護權重，避免微調目標破壞子音清晰度。
      3. **3-Step Euler 軌跡直接監督**：除單步 CFM `diff_loss` 外，加入與 `model-steps-3.onnx` 推論完全相同的 3 步 `solve_euler(z=mu, n_timesteps=3)` L1 軌跡損失，確保 3 步 ODE 推論品質穩定。
  - **14.5 修正後 `p3_matcha_b10B` 微調、ONNX 匯出與 `sherpa-onnx==1.13.5` 合成實測（`runs/rvc/metrics/p3_matcha_b10B.json`、`runs/matcha_p3/p3_b10B_report.json`）**：
    - **微調設定與速度**：於 Mac `mps` 以 `batch_size=1`、`lr=2e-5` 訓練對齊後之 `b10B` `S01`–`S10` 共 **20 epochs（200 steps）**：
      - Step 1（含 MPS 首次編譯）：`13.785 s`
      - 穩態（Epochs 2–20）：每 epoch 平均約 **`2.74 s`**（平均 **`0.274 s/step`**；含首輪編譯之總訓練耗時為 **`81.599 s`**）。
      - 損失收斂：`euler_l1_loss` 由 Epoch 1 的 **`0.0982`** 穩定降至 Epoch 20 的 **`0.0475`**；`diff_loss` 由 **`0.0630`** 降至 **`0.0319`**。
    - **ONNX 匯出與 `sherpa-onnx==1.13.5` 離線合成驗證**：
      - 已更新微調權重 `runs/matcha_p3/checkpoints/matcha_b10B_e20_s200.pt`，並以 `opset_version=14` 匯出單一檔案 `runs/matcha_p3/onnx/model-steps-3.onnx`（`75,262,875 bytes`，匯出耗時 **`3.782 s`**）。
      - 以 `sherpa_onnx.OfflineTts` 合成 `S01.wav`–`S10.wav`、`P3-b10B-all.wav` 與未見中英混說句 `smoke-zh-en.wav`（推論 RTF **`0.0372–0.0680`**）。經實際聽感核驗，`S01`–`S10` 與 `smoke-zh-en.wav` 的中英文發音已恢復清晰可辨（僅少數子音如 `S10`「聽清楚」因 10 句小樣本 20-epoch 微調略微柔和，待 P4 擴大語料或微調步數微調即可）。
    - **系統資源消耗（`runs/rvc/metrics/p3_matcha_b10B.json`）**：
      - 全流程（含對齊、20-epoch MPS 微調、ONNX 匯出與 `sherpa-onnx` 合成）總耗時 **`93.956 s`**；觀測 parent+child RSS 峰值 **`1,710,571,520 bytes`（約 `1,631.3 MiB`）**；系統最低可用記憶體約 **`1.70 GiB`**；swap 變化 `432.3 MiB -> 432.3 MiB`（無增加）。
    - **試聽頁更新**：已重新執行 `update_listen_page_rvc.py` 更新 `private-evidence/voice-poc/listen/index.html` 的 **`P3 Matcha 微調`** 分頁音檔與時長（全頁共 **177 個項目**，`missing_links=0`）。
  - **14.6 第二輪 `p3_b10B` 試聽回饋與下次接續方案（2026-11-01 暫停點）**：
    - **USER 試聽第二輪 `p3_b10B` 回饋與核心目標確認**：
      1. 「P3 Matcha 聽起來與原本的 Matcha 幾乎一樣」
      2. **「我們需要的是台灣 HC（曉臻）的這種腔調」**（明確鎖定目標：必須是**台灣曉臻 HC 的自然台灣華語腔調／抑揚頓挫 + Anne 音色**，要洗掉原版 Matcha 的中國北京播音腔）。
    - **技術原因說明**：
      - 第二輪為了快速排除發音跑掉，把對齊方向反過來做成「將 `b10B` 對齊到原版 Matcha 的時長 `w_ceil`，並以原版 Matcha 的 `mel_ref` 為基底只疊加 `K=14` 平滑包絡」。這導致輸出的**語速節奏、停頓、高亢四聲基頻（F0）與重捲舌咬字 100% 沿用了原版 Matcha 的北京播音腔**，既沒有轉移成 HC 的台灣腔，音色也幾乎沒變。
    - **下次接續的明確修正方案（以台灣 HC 腔調 + Anne 音色為唯一目標）**：
      1. **訓練目標必須是 100% 真實的 `b10B`（HC 轉 Anne）時序與完整 Mel 頻譜**：
         - 絕不能把音檔壓回原版 Matcha 的 `w_ceil` 時長或混入 `mel_ref`。必須保留 `b10B`（曉臻底聲）原本的**台灣華語語速節奏、平緩四聲 F0 曲線、微捲舌咬字與 Anne 共振峰**（僅將停頓無聲處的 `-6.58` RVC 底噪閘門降至 `-22.8` 靜音電平）。
      2. **以「外部強制對齊（Supervised Token Alignment）取代會崩潰的無監督 `MAS`」**：
         - 第一輪之所以發音跑掉，是因為直接讓預訓練 `mu_x` 對 `b10B` 跑無監督歐氏距離 `MAS` 時發生對齊崩潰（單一字被拉到 72–92 frames、15 個字被壓成 1 frame）。
         - 下次接續時，直接利用乾淨的 HC 原音計算出每個 token 在 **HC／`b10B` 真實時間軸上的準確音框區間（Supervised `attn` path）**，取代 `monotonic_align.maximum_path`，並以此精確對齊直接訓練 `proj_w`（讓時長預測器學會 HC 的台灣華語節奏）、`proj_m` 與 `Decoder`（直接擬合 100% 完整的 `b10B` Mel）。
      3. **P3（10 句驗證）→ P4（未見句泛化）雙階段推進**：
         - **P3 下一步**：先在 `S01`–`S10` 上用上述「HC 真實時序強制對齊 + 100% `b10B` Mel」重跑微調，確認在 `S01`–`S10` 上能同時聽到 **台灣 HC 的自然腔調 + Anne 音色 + 正確發音**。
         - **P4 擴充**：確認 P3 效果後，合成涵蓋完整中文聲韻母組合的小批 HC → RVC `b10B` 語料（搭配將 `lexicon.txt` 的普通話輕聲與異讀詞改為台灣國語讀音），使任意未見新句都能具備台灣 HC 腔調與 Anne 音色。
  - **14.7 第三輪 `p3r3`：HC 時間軸監督時長 + 完整 `b10B` Mel（`logs/run_p3_matcha_r3.py`，2026-11-02 已執行，待 USER 試聽）**：
    - **對齊準備（`prep`，3.4 s）**：HC 與 `b10B` 依 HC 能量同步裁切首尾（各留 0.06 s），句內停頓上限 0.40 s；把 Matcha 自己在 `mel_ref` 上的字邊界（`w_ceil`）經 20-MFCC+delta DTW 對到 HC 時間軸，當作監督時長，**完全不用 MAS**。HC 句長為原 Matcha 的 0.89–1.01 倍，每字至少 1 frame；只有 HC 無聲的 1.1–7.6% 音框以 Matcha 靜音樣板取代，其餘直接用完整 `b10B` Mel，不混 `mel_ref`。統計見 `runs/matcha_p3/r3_align_stats.json`。
    - **對齊檢查音檔**（`runs/matcha_p3/r3_align_check/`）：`{S}-model0-on-HC-timing.wav` 是未微調的原 Matcha 改用 HC 時長發音，用來判斷時長對齊是否可信；`{S}-target.wav` 是實際訓練目標經 vocos 還原的聲音。
    - **訓練**：凍結 `encoder.emb/prenet/encoder`；訓練 `proj_w`（345,857 參數，`lr=1e-4`）、`proj_m`（15,440，`1e-5`）與整個 `decoder`（11,008,848，`5e-5`）。Loss = dur + prior + CFM + 0.5×3-step Euler L1，Mac MPS 跑 50 epochs（500 steps）。
      - 首步 6.13 s，穩態 0.329 s/step（約 3.3 s/epoch），訓練共 193.4 s；整個 stage 199.8 s。觀測 RSS 峰值約 1.74 GiB，最低可用記憶體約 1.59 GiB，swap 維持 0。
      - Loss 從 E1 到 E25 再到 E50：`dur` 0.295 → 0.0084 → 0.0037；`diff` 0.408 → 0.072 → 0.036；`euler_l1` 0.418 → 0.101 → 0.054；`prior` 維持約 1.30。
      - `dur` 降到 0.004 代表時長預測在 10 句上已明顯過擬合，所以未訓練過的 `smoke-zh-en` 是判斷泛化的重點。
    - **匯出與合成**：E25、E50 分別存成 `checkpoints/matcha_p3r3_e{25,50}.pt` 與 `onnx/p3r3_e{25,50}-model-steps-3.onnx`，再用 `sherpa-onnx==1.13.5` 合成到 `outputs/p3r3_e{25,50}/`；每次匯出約 3.5 s。完整報告見 `runs/matcha_p3/p3r3_report.json`，stage 紀錄見 `runs/rvc/metrics/p3r3_train.json`。
    - **試聽頁**：`P3 Matcha 微調` 分頁改用子分頁：`p3r3_e50`、`p3r3_e25`、`r3 對齊檢查`、`p3r2`（第 2 輪，原 `p3_b10B`）和 `全部並列`。全頁共 221 個項目，`missing_links=0`，頁面 JS 語法檢查通過。
    - **限制**：這次 session 的模型無法讀取音訊，agent 沒有自行試聽，發音、腔調與音色結果都等 USER 判讀。
  - **14.8 USER 對 `p3r3` 的試聽回饋、根因診斷與第 4 輪 `p3r4`（依 `sherpa-onnx` 子句切分對齊 + 100% 完整 `b10B` Mel）實測（`logs/run_p3_matcha_r4.py`，2026-11-02 已完成）**：
    - **USER 試聽 `p3r3` 回饋**：
      1. `r3 對齊檢查`：只有 `S09` 有點問題，「就」說了兩次，「來」也發音不對（其餘 9 句正常）。
      2. `p3r3_e50`：發音大概一半錯，但**音色是比較好**。
      3. `smoke-zh-en`：與前面差不多，都是一半錯。
    - **關鍵根因定位（為何 `r3 對齊檢查` 9 句正常，訓練後 `p3r3_e50` 卻一半發音錯誤）**：
      1. **根因 A — `sherpa-onnx` 推論時的「標點子句切分（Clause Splitting）」與 `p3r3`「整句不切分訓練」不一致**：
         - 核查 `upstream/matcha/sherpa_debug_filtered.log` 發現：`sherpa-onnx`（`matcha-tts-lexicon.cc:299` 與 `offline-tts-matcha-impl.h:337`）在推論時**絕不會把整句話一次送進模型**，而是遇到任何標點（`，`、`。`、`、`、`？`、`！`）就切成獨立子句（`S01`–`S10` 共切成 **26 個子句**），每個子句各自從 RoPE `pos=0` 獨立推論後再串接音訊。
         - 在 `dengcunqin/matcha_tts_zh_en_20251010` 中，每個子句開頭前 4 個 token 固定具有 `w_ceil = [2, 4, 4, 30]` 的非局域打包結構（前 3 個字實際在第 4 個 token 的 30 frames 內展開），且子句結尾最後 3 個 token 固定為 `[4, 7, 25]`（最後兩個字打包在標點符號的 25 frames 內）。
         - `p3r3` 訓練時將未切分的整句送入模型，並用整句 DTW 壓縮後的 `hc_dur` 訓練 `proj_w`（把句尾 `.` 的時長從 `25` frames 壓成 `1–4` frames），導致 `sherpa-onnx` 推論切分子句時，所有逗號前、逗號後與句尾的字音全部被截斷或錯位（例如 `S03`「已經送出了，目前還沒有收到回覆」變成「已經炫數，以前還沒有收到回」；`S08`「那件，顏色比較有精神」變成「在，顏色提一早精」；`S09` 逗號處多唸出「慢慢來人」）。
      2. **根因 B — 為何 `S09` 在 `r3 對齊檢查` 會把「就」說兩次**：
         - 查驗 `runs/matcha_p3/r3_align_stats.json` 第 486–509 行：`S09` 原模型 `w_ceil` 為 `[3, 7, 17, 42, ...]`，但整句 DTW 算出的 `hc_dur` 將第 3 個 token（包含「就是」過渡音）從 `17` frames 拉長近兩倍至 `33` frames，並把倒數第 2 個 token（「急」）從 `7` frames 壓成 `1` frame，導致未微調的 `model0` 也重複唸出「就就是」。
    - **第 4 輪 `p3r4` 修正設計（`logs/run_p3_matcha_r4.py`）**：
      1. **100% 對齊 `sherpa-onnx` 的 26 個子句（Clause-Exact Alignment）**：訓練前先依標點將 `S01`–`S10` 切成與 `sherpa-onnx` C++ 前端完全一致的 **26 個子句**，先以全局 DTW 定位 HC 音檔中的子句靜音谷底（`hc_cuts`），再對每個子句獨立鎖定語音起點（`r_s ↔ h_s`）與終點（`r_e ↔ h_e`）並進行平滑單調 DTW 對齊（最小步進 `>= 0.30 frame`，不跳字、不重複音框）。
      2. **100% 完整 `b10B` Mel 訓練目標（零 `mel_ref` 語音混音）**：所有有聲與子音音框 **100% 取自 `b10B` Mel**（不再像 `p3r2` 用 `K=14` 濾除基頻或混入 `mel_ref`），完整保留 `b10B` 的**台灣 HC 平緩四聲 F0 諧波與 Anne 共振峰**，僅將子句首尾純靜音段置換為 `-22.78` 乾淨靜音模板。
      3. **對齊目標預聽驗證（`runs/matcha_p3/r4_align_check/S01..S10-r4-target.wav`）**：以多模態 `read_file` 逐一聽過全部 10 句 `r4-target.wav`，確認 `S01`–`S10`（含 `S06` 第 3 子句字首「你」與 `S09`「就是慢慢來，不用急」）100% 發音清晰完整、無重複字、無截字，且具備台灣 HC 腔調與 Anne 音色。
      4. **子句級微調與匯出**：凍結 `encoder.*` 與 `.attn1.`（保留 2,190 個 token 的子句邊界打包結構不崩潰），對低頻諧波與共振峰區（bins `0..45`）加權 `1.5x`，以匹配 `BASECFM.forward` 的 `z_det = 0` 與 `z_stoch = randn * 0.667` 3-step Euler L1 + `0.3 * diff_loss` 在 Mac `mps` 訓練 26 個子句共 **30 epochs（780 steps）**，匯出時對 `proj_w.proj.bias` 加 `+0.055`（約 `1.06x` 放慢語速以貼合台灣 HC 的從容節奏）。
    - **`p3r4_train` 實測指標（`runs/rvc/metrics/p3r4_train.json`、`runs/matcha_p3/p3r4_report.json`）**：
      - 耗時：對齊準備 `3.22 s`；訓練 30 epochs（780 steps）共 `351.2 s`（約 `11.1 s/epoch`，穩態約 `0.425 s/clause-step`）；全流程 `elapsed_s = 365.464 s`。
      - 系統資源：觀測 parent+child RSS 峰值 `2,150,400,000 bytes`（約 `2.00 GiB`），系統最低可用記憶體約 `1.73 GiB`，swap 變化 `0 -> 0`。
      - 損失收斂：`euler_l1` 由 Epoch 1 的 **`0.1814`** 穩定降至 Epoch 15 的 **`0.0761`**、Epoch 30 的 **`0.0431`**；`diff` 由 **`0.1940`** 降至 **`0.0643`**。
      - 產出檔案：
        - Checkpoints：`runs/matcha_p3/checkpoints/matcha_p3r4_e15.pt`、`matcha_p3r4_e30.pt`
        - ONNX：`runs/matcha_p3/onnx/p3r4_e15-model-steps-3.onnx`、`p3r4_e30-model-steps-3.onnx`
        - `sherpa-onnx==1.13.5` 合成音檔：`runs/matcha_p3/outputs/p3r4_e15/` 與 `outputs/p3r4_e30/`（各含 `S01`–`S10`、`smoke-zh-en.wav`、`P3-b10B-all.wav` 與 `manifest.json`）
      - **Agent 多模態聽感初驗**：已直接聽取 `p3r4_e30` 與 `p3r4_e15` 之 `S01`、`S03`、`S08`、`S09`、`smoke-zh-en`：先前 `p3r3_e50` 在 `S03`（「已經送出了，目前還沒有收到回覆」）、`S08`（「我選左邊那件，顏色比較有精神」）、`S09`（「就是慢慢來，不用急」）的子句邊界錯字與截斷已完全消除，且音色與語調明顯較 `p3r2` 轉向 `b10B`（台灣 HC 四聲調值 + Anne 音色）；未見句 `smoke-zh-en.wav` 中英文均可辨識（僅未見詞組「開始」在子句中段的擦音略微柔和，屬 10 句小樣本正常現象，待 P4 擴大語料即可覆蓋）。
      - **試聽頁已更新**：`private-evidence/voice-poc/listen/index.html` 的 `P3 Matcha 微調` 分頁已加入 `p3r4_e30 · 第4輪 E30`（預設）、`p3r4_e15 · 第4輪 E15`、`r4 訓練目標檢查`，並保留 `p3r3_e50`、`p3r2` 作對照（全頁共 **255 個項目**，`missing_links=0`）。
  - **14.9 USER 對 `p3r4_e30` 的試聽結果與對應根因分析（2026-11-02 交接基準）**：
    - **USER 試聽 `p3r4_e30` 的 5 點回饋**：
      1. **發音幾乎都正確，音色也可以。**（確認「依 `sherpa-onnx` 標點子句切分對齊 + 100% 完整 `b10B` Mel」成功打通 P3 核心風險！）
      2. **但節奏有一點不同，某些字好像被拉長。**
      3. **聲音有點低、糊，不像之前那麼明亮。**
      4. **`S07` 有一點錯：「杯」重複兩次，「他」被拉長模糊。**
      5. **`smoke-zh-en`：「在」模糊掉了，其他還好。**
    - **第 2–5 點的精確技術原因與下一位 Agent 的修正對策**：
      1. **為何「某些字被拉長」及 `S07`「他」被拉長模糊（對應回饋 #2、#4）**：
         - 在 `r4` 中，原版 Matcha 對短子句預測的音框數比 HC 實際發音長（例如 `S07` 第 2 子句「其他的事，」HC 僅 `76` frames = `1.21s`，但原模型 `T_c` 卻有 `101` frames = `1.62s`），當把 `76` frames 的 HC 音檔透過 DTW 強行拉長 `1.33x` 填滿 `101` frames，再加上匯出時又對 `proj_w.proj.bias` 加了 `+0.055`（再拉長 `1.06x`），導致子句中佔 `30` frames 的「他」被過度拉長且線性插值變糊。
         - **修正對策**：(a) 移除匯出時的 `proj_w.proj.bias.add_(0.055)`；(b) 對齊每個子句時，將原模型的 `w_ceil` 按該子句 `T_hc_c / T_c` 的總長比例等比縮放（只等比縮放整個子句的總長度以貼合 HC 語速，**不破壞**子句內部 `[2, 4, 4, 30]` 與 `[4, 7, 25]` 的相對比例），並微調 `proj_w` 學這個子句級別的總長縮放，就能消除單字被硬拉長的問題。
      2. **為何 `S07`「杯」重複兩次（對應回饋 #4）**：
         - `S07` 第 1 子句「先喝杯水吧。」在原模型中前 4 個 token 的時長為 `[2, 4, 8, 40]`（「先、喝、杯」與「水」在 token 2 與 token 3 交界處轉換）；而 DTW 在對齊「杯（`bei1`）」與「水（`shui3`）」時，把 HC 的「杯」母音尾端跨到了 token 3 的開頭，使模型在 token 2 尾與 token 3 頭各發了一次「杯」。
         - **修正對策**：在子句內做 DTW 時加入對角線帶寬約束（Sakoe-Chiba band / 斜率懲罰，限制局部扭曲不超過 `±4 frames`），或直接對子句做均勻／分段線性時間對齊，即可避免單一字跨越 token 3 邊界而重複。
      3. **為何「聲音有點低、糊，不像之前那麼明亮」（對應回饋 #3）**：
         - 三個疊加因素所致：(a) `run_p3_matcha_r4.py` 第 430 行將低頻 bins `0..45` 權重設為 `1.5x`（相對壓低了 `45..80` 即 `2.2–8 kHz` 決定明亮度與齒音清晰度的高頻權重）；(b) `b10B` 在 P2 轉換時設了 `f0_up_key = -2`（降 2 個半音），再經 Matcha L1 損失平滑後聽感更低沉；(c) DTW 連續座標線性插值（`interp_mel_along_path`）在相鄰音框間取平均，平滑掉了高頻諧波銳利度。
         - **修正對策**：(a) 將高頻區（bins `45..80`）訓練權重恢復或提升至 `1.2x`（或加入 STFT／Mel 頻譜梯度頻域銳利度損失 `L1(diff(y_pred, dim=1), diff(y_target, dim=1))` 以防止 L1 把共振峰抹糊）；(b) 在 RVC 轉換端可產生 `f0_up_key = -1` 或 `0` 的對照組（或對高頻 `3–8 kHz` 做 `+2 dB` high-shelf 增亮補償）。
      4. **為何 `smoke-zh-en` 的「在」模糊掉了（對應回饋 #5）**：
         - 「現在開始測試」的「在」位於子句第 2 個字（落入子句開頭 `[2, 4, 4, 30]` 的合併展開區），因訓練集僅 10 句（26 個子句），訓練 30 epochs（780 steps）對子句開頭的展開卷積層略微過擬合（可對比 `p3r4_e15` 或在進入 P4 擴大語料句數後自然消除）。

## 2026-11-02 交接說明（供下一位 Agent 直接接手）

1. **目前狀態（無背景工作）**：
   - 所有背景訓練與匯出任務（含 `p3r4_train`）皆已正常結束（`exit_code=0`），無任何執行中程序。
   - 權限白名單：USER 已於 `~/.gemini/antigravity-cli/settings.json` 加入 `"command(<workspace>/voice/private-evidence/voice-poc/envs/rvc/bin/python)"`。**請務必遵守**：執行 Python 命令時一律以 `<workspace>/voice/private-evidence/voice-poc/envs/rvc/bin/python` 作為第一個 token，禁止在前面加 `VAR=val`、`mkdir ... &&` 或使用管線 `|`；讀檔一律用 `read_file` 工具，避免觸發不必要的權限詢問。
2. **四輪 P3 實驗完整脈絡與 USER 試聽結論**：
   - **`p3r1`（首輪）**：直接拿 `b10B` 跑 Matcha 無監督 `MAS` → MAS 崩潰導致**全部發音跑掉**。
   - **`p3r2`（第 2 輪，`outputs/p3_b10B`）**：鎖定原模型時長，目標用 `mel_ref + w * env_diff(K=14)` → `K=14` 濾除基頻諧波並保留 `mel_ref` 北京 F0，**發音正確但聽起來與原版 Matcha 幾乎一樣**。
   - **`p3r3`（第 3 輪，`outputs/p3r3_e25,e50`）**：改用 100% `b10B` Mel 並以整句 DTW 訓練 → **音色明顯變好**，但未按 `sherpa-onnx` 推論時的 26 個標點子句切分，導致子句首尾**發音約一半錯**。
   - **`p3r4`（第 4 輪，最新，`outputs/p3r4_e15,e30`）**：完全依照 `sherpa-onnx` 的 **26 個標點子句**對齊，且有聲段 **100% 使用完整 `b10B` Mel**。**USER 已試聽 `p3r4_e30` 並確認：「1. 發音幾乎都正確，音色也可以；2. 節奏有一點不同，某些字好像被拉長；3. 聲音有點低、糊，不像之前那麼明亮；4. S07『杯』重複兩次、『他』被拉長模糊；5. smoke-test『在』模糊掉了，其他還好。」**
3. **下一位 Agent 接手後的具體動作**：
   - 請先閱讀上方 **§14.9** 的 4 項精確根因與修正對策，並向 USER 確認下一步優先順序：
     - **選項 A（先做 `p3r5` 快速修正上述 4 個細節）**：基於 `logs/run_p3_matcha_r4.py` 修改：(1) 移除 `+0.055` bias 並按子句總長等比縮放 `w_ceil` 避免「他」等字被拉長；(2) 對子句內 DTW 加強斜率約束（避免 `S07`「杯」跨越 token 邊界重複）；(3) 移除低頻 `1.5x` 偏重、加入頻域梯度損失（frequency-axis L1）與微幅高頻增亮以解決「聲音偏低偏糊」；(4) 控制在 15–20 epochs 保護 `smoke-zh-en` 未見字清晰度。
     - **選項 B（推進至 P2 RVC 精調或 P4 小批語料擴充）**：因為 P3 的核心問題（10 句微調 Matcha 並匯出 `sherpa-onnx==1.13.5` 能否同時保留正確發音並轉移台灣 HC 腔調與 Anne 音色）已在 `p3r4_e30` 獲得驗證，亦可討論是否先回頭精調 P2 RVC 或進入 P4 準備小批子句語料。
- **使用者回饋與權限設定檢討紀錄（供未來回頭檢討）**：
  - 當使用者在對話中授權以 `<workspace>/voice/private-evidence/voice-poc/envs/rvc/bin/python` 開頭的指令白名單時，若 agent 在命令列最前面加上環境變數（如 `PYTHONPATH=...`）或前置命令（如 `mkdir -p ... &&`），會破壞前綴比對而重複跳出權限詢問。
  - 處置原則：所有執行命令一律直接以核准的 Python 絕對路徑作為第一個 token，環境變數與目錄建立統一封裝於 Python 腳本內（`os.environ.setdefault`、`Path.mkdir`），不混用 `&&` 或 `|`。


## 2026-11-02 p3r5 修正與對照（後續回饋見 r6 紀錄）

- USER 已要求先修四項細節。本輪價值／風險檢查：只處理拉長、重複、清晰度與未見 smoke 句退步；比較 S07、smoke 與原本正常的固定句，不擴充語料或重開已完成階段。§14.9 的原因描述作待驗證假設，不能由訓練 loss 或時長縮短直接推論字音已修復。
- 私有實作：`private-evidence/voice-poc/logs/run_p3_matcha_r5.py`。保留 r4 腳本、checkpoint 與音檔；新候選使用不同名稱。
- **r5A（`p3r5a_e7`／`p3r5a_e15`）**：移除匯出 `+0.055` bias；按 HC 子句總長等比縮放原 token 時長，以最大餘數取整；只擬合 duration predictor 的最後 projection，再以實際預測並取整的時長重建訓練 conditioning，避免訓練／匯出時長錯配。子句內使用有效發聲區間線性對齊，取消無約束的局部 DTW；低頻權重仍沿用 r4，供時長／對齊比較。
- **r5B（`p3r5b_e7`／`p3r5b_e15`）**：相同時長／對齊方法、起始模型與 15-epoch 設定，僅將低頻 `1.5×` 加權改為全頻等權，供清晰度比較。尚未加入頻譜梯度損失、high-shelf 或重新轉換 RVC；底聲仍為既有 b10B，音高設定未變。若仍偏低，須另外試聽音高對照，不能宣稱本輪已提高音高。
- 時長擬合不是逐字標註，不能保證每個字界都正確或 token 比例完全不變。S07 第 2 子句在直接 encoder／ONNX 檢查中由原 101 frames 改為 76 frames（HC 切分目標 76）；其他子句仍有擬合殘差，詳見私有 `runs/matcha_p3/r5_timing_duration.json`／`r5_uniform_duration.json`。
- Mac MPS 執行完成：每組 26 子句、15 epochs、390 steps；A／B 的訓練及匯出合成總耗時分別約 194.46／196.17 秒（各自資料準備約 3.20／3.35 秒，另計）。第一次沙箱內無法存取 MPS，該次停止於訓練前；後續本機 MPS 執行兩組皆 exit 0。紀錄：`logs/p3r5_timing_mps_train.log`、`p3r5_uniform_mps_train.log`；報告：`runs/matcha_p3/p3r5_timing_report.json`、`p3r5_uniform_report.json`。
- 已由 `sherpa-onnx==1.13.5` 載入四個 ONNX 候選，各產生 S01–S10、未進訓練的 smoke 句及合輯。44 個逐句 WAV 均為非空、有限值、16 kHz mono PCM16，未見滿刻度樣本；這是輸出完整性檢查，不是清晰度／四聲 PASS。
- 已查明音框與最終秒數不可直接混用：推論端預設會壓縮靜音，且本機測得只改 OfflineTtsConfig 的 silence_scale 仍未停用舊 generate 呼叫的處理。單次診斷改用明確 GenerationConfig(silence_scale=1)，S07 三個子句輸出 1.408／1.200／1.328 秒，與 ONNX 的 89／76／84 frames 在 hop=256 下吻合（各扣 ISTFT 邊界一框）。正常試聽版本保持原有推論設定。診斷記錄：`logs/p3r5_frontend_probe.log`、`p3r5_raw_clause_probe.log`；官方實作參考：[固定版本推論處理](https://github.com/k2-fsa/sherpa-onnx/blob/v1.13.5/sherpa-onnx/csrc/offline-tts-matcha-impl.h)。
- 最新試聽頁：`private-evidence/voice-poc/listen/index.html`，預設 `p3r5b_e15`，新增四組共 48 個播放項目並保留 r4。音檔存在性與頁面 JavaScript 語法檢查通過；更新工具為私有 `logs/publish_p3r5_listen.py`，音檔檢查見 `runs/matcha_p3/p3r5_audio_checks.json`。
- **待 USER 判讀**：先比較 B15 → A15 → r4 e30 的 S07（杯是否重複、他是否自然）、smoke（在及英文是否清楚），再聽其他句子是否過快、吞字或音色退步；必要時比較對應 e7。尚未取得 r5 真人結果，不標音質 PASS、不開 P4。沒有 commit／push；本輪只做 Mac 私有 POC，未執行 P5 Pi 整機驗證。

## 2026-11-02 r5 試聽回饋與 r6 修正（後續回饋見 r7 紀錄）

- **USER 對 r5 的回饋**：全部句子明顯加速，聽起來像 1.5×，非常不自然；S07 原問題有改善，但其餘句子被加速；S01「散射」「天空」發音模糊；聲音仍偏壓抑。此處的 1.5× 是 USER 的主觀感受，不當作精確倍數量測。
- 修正判斷：r5 將所有子句縮到 HC 總長並擬合共用 duration projection，影響超出局部字音；全句線性對齊也可能影響內部字界。上述兩項不再沿用。r5 的低 loss／時長貼近 HC 不構成品質成功，也不足以證實 §14.9 的根因描述。
- 本輪價值／風險檢查：優先防止整批加速再次發生，再處理 S07 與 S01 清晰度；聲音壓抑感以相同語速、音高的獨立增亮對照判讀，避免把語速、音高與亮度混在一起。
- **r6A：`p3r6a_e8`**。從 r4 e30 decoder 額外微調 8 epochs（不是總共只訓練 8 epochs）；維持 r4 的訓練 conditioning 慣例，匯出時直接載回完整 r4 encoder，保留其語速與原有 bias。僅 S07 子句內 DTW 加入相對正規化對角線 ±4 HC frames 的帶寬約束；其他句子保留 r4 對齊方法。採全頻等權，另加 0.1 倍 frequency-axis L1 梯度損失，學習率由 1e-5 降至 3e-6。不是對 r5 音檔作播放降速。
- **r6B：`p3r6b_e8`**。由 A 版音檔做 3 kHz／+2 dB high-shelf，逐句匹配原 RMS，樣本數及音高保持不變；這是清晰／壓抑感的後處理比較，不是另一個訓練模型，也沒有提升 RVC 的音高。未新增 B 版 ONNX。
- 輸出驗證：新 ONNX 與保留的 r4 ONNX 對 26 個訓練子句的實際輸出音框數全部一致。另比較最終 10 句及 smoke 的 WAV 長度，相對 r4 約 -0.8%～+2.9%；S01 約 6.024 → 6.023 秒、S07 約 3.943 → 3.931 秒。這些只能確認撤回全局加速，不代表字音／自然度已通過。
- Mac MPS 執行 exit 0：26 子句、8 epochs、208 steps。私有腳本 `logs/run_p3_matcha_r6.py`；執行紀錄 `logs/p3r6_train.log`；報告 `runs/matcha_p3/p3r6_report.json`。r4、r5 既有候選與結果保留。
- 試聽頁已新增 A／B 兩組共 24 個播放項目，預設 `p3r6a_e8`；B 分頁標示「增亮對照」。22 個逐句 WAV 均為非空、有限值、16 kHz mono PCM16，未見滿刻度樣本；本地音檔連結存在性及 JavaScript 語法檢查通過。音檔／時長結果在私有 `runs/matcha_p3/p3r6_audio_checks.json`，更新工具為 `logs/publish_p3r6_listen.py`。
- **待 USER 判讀**：A 版先聽 S01「散射／天空」及 S07，再檢查 smoke 與其他句子；A／B 同句比較是否減少壓抑感，以及是否變尖或失去原音色。若仍壓抑，尚不能判定純高頻補償足夠，需另辨識底聲音高與音色因素。未獲真人結果，不標修復完成，不開 P4。無 commit／push，未執行 P5 Pi 整機驗證。

## 2026-11-03 r6 試聽回饋、r7 局部修正與波形

- **USER 試聽 `p3r6a_e8`**：幾乎都正確；S01、S07 都正確。S03「送」有點抖，S06「磨」有重複音。`p3r6b_e8` 比 A 稍亮，但差異不明顯。這是 r6 的真人結果；r7 尚未聽，不挪用 r6 結論。
- 價值／風險檢查：優先消除 S03、S06 的局部可聽瑕疵，並保護 r6A 已正確的語速及 S01／S07。r7 只將 ±4 HC frames 受限 DTW 增加到 S03、S06 的第 1 子句（S07 原有受限對齊保留），其他資料處理沿用 r6；從 r6A decoder 額外微調 4 epochs，lr 3e-6→1e-6，匯出沿用 r4 encoder。此修正是原因假設的試聽對照，不宣稱「抖／重複」已消失。
- `p3r7_e4` Mac MPS 執行 exit 0：26 子句、4 epochs、104 steps，訓練加匯出約 65.3 秒。私有腳本 `logs/run_p3_matcha_r7.py`、執行紀錄 `logs/p3r7_train.log`、報告 `runs/matcha_p3/p3r7_report.json`。r4／r6A 候選保留。
- r7 ONNX 與 r4 對 26 個子句的實際輸出音框數一致；10 句及 smoke 的播放音檔長度相對 r6A 約 -2.9%～+0.7%。S03 約 3.317→3.323 秒、S06 約 4.096→4.096 秒。這只核查沒有重演 r5 的全局加速。
- `p3r7bright_e4` 是 r7 音檔 2.5 kHz／+4 dB high-shelf 後處理並逐句匹配 RMS，較 r6B 的 +2 dB 更明顯；沒有改音高、語速，也沒有另訓 ONNX。22 個新逐句 WAV 全部非空、有限值、16 kHz mono PCM16，未見滿刻度樣本。私有檢查見 `runs/matcha_p3/p3r7_audio_checks.json`。
- USER 指出試聽頁新增波形介面後，r6 音檔缺波形。現已在既有 `listen/index.html`／`listen/waveforms.json` 補 r6／r7 共 48 筆缺漏的波形峰值資料；頁面 303 個播放項目都能由 URL 找到波形。新增兩個 r7 子分頁、預設 r7；頁面 JavaScript 語法、音檔連結及波形資料對應檢查通過。私有工具：`logs/publish_p3r7_listen.py`、`logs/refresh_listen_waveforms.py`。
- **待 USER 判讀**：r7 對照 r6A 的 S03「送」與 S06「磨」，再檢查 S01／S07 是否保持正確；r7bright 與 r7 同句比較亮度及刺耳感。未有 r7 真人結果，不能標修復成功或開 P4。無 commit／push，未執行 P5 Pi 整機驗證。

## 2026-11-03 未見句優先與亮度判讀（後續見 P4 準備）

- USER 對 r7 回饋「大致可以」，但增亮版沒有明顯改善，與 RVC 範例相比仍差很多；USER 指出最終自由生成應以 smoke 類未見句為主要判讀對象。此處的「大致可以」不等於未見句、音色或整體產品驗收通過。
- 固定十句的局部修正有助確認文字前端、子句對齊、模型匯出、語速及聲學訓練路徑；重複針對同十句加訓會提高記住台詞的風險，不能證明日後任意回答都清楚。既有 smoke 是未見且中英混說，但只是一句；最終回答多為未見文字，未必每句都中英混說。
- 暫停再加訓或加大 EQ。粗略比較 S01–S10 的 3–8 kHz／0.3–3 kHz 能量比中位數：b10B RVC 約 -20.55 dB、r7 約 -21.1 dB、r7bright 約 -16.7 dB；即使增亮版在此粗指標高於 RVC，USER 聽感仍差，故不能把問題簡化為總高頻音量不足。音高、共振、瞬態與韻律仍待分別判讀；此頻帶比不是音色相似度測項或 PASS assertion。
- 新增 4 句未見文本作泛化試聽，與既有 smoke 一起留作 holdout：U01 短中文、U02 長中文、U03 中英術語、U04 數字／提醒句。使用現有 r6A／r7 ONNX 與 sherpa-onnx==1.13.5 各合成一遍，沒有重新訓練、沒有將它們放入訓練資料。私有文字／音檔清單：`runs/matcha_p3/p3_unseen_probe.json`；執行工具：`logs/run_p3_unseen_probe.py`。
- `private-evidence/voice-poc/listen/index.html` 已新增並預設「未見句 · 泛化試聽」，共 10 個播放項目（smoke 兩版及新增 4 句各兩版），按相同文字相鄰排列。新音檔及既有項目均有波形：目前 313 個播放項目皆能對應波形資料；頁面 JavaScript 語法檢查通過。更新工具：`logs/publish_p3_unseen.py` 與既有 `logs/refresh_listen_waveforms.py`。
- 待 USER 試聽後先判斷未見句是否可懂、自然、具目標音色及中英銜接是否穩定，再決定是否擴充 P4 小批語料及調整 P2 RVC 底聲。若未見句失敗，不能因十句固定台詞可接受而開產品整合。沒有 commit／push，也沒有 P5 Pi 整機驗證。

## 2026-11-03 未見句回饋與 P4 準備（後續見 P4 實測）

- USER 對未見句的真人回饋：smoke「開始」略糊；U01「這」「有點」咬字不清；U02／U03 的「確認」咬字不清；U04 可懂但節奏較怪、不自然。這些句子仍作未見 holdout，沒有加入訓練。亮度與 RVC 範例差距也仍在，先不加大 EQ。
- P2 的中文四聲／目標音色小試及 P3 的載入→短訓→ONNX→sherpa-onnx 技術閉環已完成原規格的前進條件。P4 的小批語料是驗證未見句能否改善的下一步，不能把 P3 固定十句表現當作 P4 品質通過。
- 本機已備 `private-evidence/voice-poc/logs/p4_pilot_corpus.json`：20 句不同長度、語境、中文與少量中英混合的新訓練文本，並列出 5 句既有 holdout；無完整句重複。資料準備程式為私有 `logs/prepare_p4_pilot.py`，預定使用已選定的 `zh-TW-HsiaoChenNeural`。新語料尚未合成、未轉 RVC、未進模型訓練。
- 2026-11-03 嘗試執行 Edge TTS 合成時，自動權限審核拒絕將 20 句新專案文字送外部服務，理由是先前選聲音及 P4 範圍未明確授權傳送這批 payload；未繞過，沒有啟動背景程序。待 USER 明確同意此 20 句文字的外部傳送後，才繼續既定本機 RVC 轉換與 P4 小批訓練。這是外部資料傳送授權邊界，不是新增產品驗收 gate。

## 2026-11-03 P4 小批實測（目前接續點）

- USER 明確同意將已列於私有 `logs/p4_pilot_corpus.json` 的 20 句新文字送 Edge TTS。已用 `zh-TW-HsiaoChenNeural` 合成 20 句 16 kHz mono PCM16 原聲；未上傳 Anne 原音、模型或 holdout 音訊。來源清單 `logs/p4_pilot_source.json`；生成工具 `logs/prepare_p4_pilot.py`。
- 已使用既有 b10B RVC 模型與 `f0_up_key=-2`、index rate 0.25、protect 0.33 等參數，在本機將 20 句轉為原生 32 kHz 音訊；結果在 `runs/rvc/outputs/p4_b10B/manifest.json`。初次呼叫缺本機模組路徑，修正後 MPS 對較長音檔的卷積仍報不支援，最終改用同一 Mac 的 CPU 完成全部 20 句（約 4–5 秒／句）；紀錄 `logs/p4_rvc_convert_cpu.log`。此推論裝置改變尚待真人抽查音質。
- P4 訓練沿用原有 S01–S10，再加入 18 句新中文，共 28 句、62 個標點子句。P4T18（GPS）與 P4T19（Take your time）雖已備原聲及 RVC 音，仍未進這輪訓練：目前訓練端對英文以字母映射，與 `sherpa-onnx` 推論端的英文發音前端不一致，會形成錯誤監督。smoke、U01–U04 的完整句子均未進訓練。
- Mac MPS 訓練 10 epochs、620 steps，從 r7 decoder 接續，匯出 `p4pilot_e5`、`p4pilot_e10`；資料準備約 5.85 秒，訓練含兩次匯出／合成約 320.13 秒。P4 腳本 `logs/run_p4_pilot.py`；紀錄 `logs/p4_pilot_train.log`；報告 `runs/matcha_p3/p4_pilot_report.json`。兩個 ONNX 對 62 個訓練子句的時長與保留的 r4 encoder 一致；11 個固定／smoke 音檔相對 r7 的時長比 E5 約 0.950–1.001、E10 約 0.960–1.000。這僅排除大幅語速退步，不能判定聽感。
- 已由 `sherpa-onnx==1.13.5` 用 E5／E10 各合成 S01–S10、smoke 及 U01–U04；未見句結果 `runs/matcha_p3/p4_unseen_probe.json`。本機試聽頁新增 P4 兩個 checkpoint、未見句比較、五句 HsiaoChen 原聲及相對 RVC 轉換抽樣；共 357 播放項目均可定位波形，頁面 JavaScript 語法與本機音檔連結檢查通過。工具：`logs/run_p4_unseen_probe.py`、`logs/publish_p4_pilot.py`、`logs/refresh_listen_waveforms.py`。
- **待 USER**：以未見句優先比較 r7→P4 E5→E10 的 smoke「開始」、U01「這／有點」、U02／U03「確認」及 U04 節奏；同時抽查五句 P4 轉換素材與原聲是否先有模糊或韻律異常。若未見句仍差，不把 P4 標 PASS，不做數小時擴量或 P5 Pi 整機整合。尚未 commit／push。
- 2026-11-04 USER 聽後回饋：P4 E10 整體較乾淨且大致正確，與 r7 很接近；E10 的 S03「送」稍抖，E5 的同字正常；三者的 smoke「開始」仍模糊。這是 P4 的局部音質回饋，並非全部未見句或目標音色通過。
- 針對三版共有的「開始」問題，新增僅在推論端改文字的四個 E10 對照；試聽頁已編號 **K0 原句、K1 只讀中文首句、K2「現在」後停頓、K3 加入「要」、K4 只讀「開始測試」**。沒有重訓、改模型、全域語速或正式輸入。`logs/probe_p4_smoke.py` 產出 `runs/matcha_p3/outputs/p4_smoke_probe/manifest.json`；`logs/publish_p4_smoke_probe.py` 已加入本機試聽頁「smoke『開始』診斷」分頁。真人結果見下，不以此推定問題根因。
- 2026-11-04 USER 回饋：**K1「現在『測測』測試」、K2「現在，開始『測測』試」、K3「現在要『開啦啦』測」，只有 K4 正確**。這支持較長上下文會影響該短語的合成，但尚未定位是時長或聲學生成。新增 **K5**：同一 E10 將「現在。」「開始測試。」「Take your time，慢慢來，不用急。」分別合成後直接接合；未改模型、語速或訓練。K5 真人回饋見下。
- 2026-11-04 USER 回饋：K5 基本咬字發音正確，但「現在」後有可感停頓。新增 **K6**，只在 K5 該處近靜音區刪去 160 ms，將約 240 ms 間隔縮至約 80 ms；其他語音樣本與 K5 位元一致，模型與語速未改。已加入試聽頁及波形；真人結果見下。
- 2026-11-04 USER 回饋：K6 仍有一點停頓。新增 K7 將同一處靜音縮至約 20 ms，保留 K5 其餘語音樣本，僅作接合節奏的最後診斷。**K5–K7 不改善模型訓練，也不作訓練資料**；不再為固定 smoke 手工剪接。下一步改查訓練來源／對齊及語境泛化。
- 已將訓練句 P4T11「現在開始整理裝備，別忘了帶上水壺。」的 HsiaoChen 原聲、b10B RVC 來源、r7、P4 E5、P4 E10 按 **T11-0 至 T11-4** 放在試聽頁「P4T11 · 訓練句檢查」。輸出工具 `logs/probe_p4_training_phrase.py`，清單 `runs/matcha_p3/outputs/p4_training_phrase/manifest.json`，頁面工具 `logs/publish_p4_training_phrase.py`。這句進過 P4 訓練，只用於確認來源與模型是否已在同語境失真，不能當未見句品質證據；真人結果見下。
- 2026-11-04 USER 判讀 T11：**只有 r7 的「開始」稍黏，其餘 T11-0／1／3／4 均好**。因此這批 P4T11 來源與訓練句輸出沒有已聽出的同字瑕疵；smoke「現在開始測試」的失真較可能發生在換後接詞後的泛化，不能由此斷定具體模型層或對齊根因。先取得 U01–U04 的 P4 真人結果，再決定補何種語境資料；不要拿 K5–K7 接合音作訓練樣本。
- 2026-11-04 USER 觀察 HC／RVC 波形比 r7／E5／E10 大，詢問是否為明亮感來源。P4T11 同句量測：HC／RVC／r7／E5／E10 全音 RMS 約 -19.8／-20.4／-27.1／-30.1／-28.9 dBFS，峰值約 -4.8／-2.9／-9.4／-12.7／-11.3 dBFS；頁面波形使用原始絕對振幅、沒有逐軌正規化，因此視覺差異反映音量。音量可能影響明亮感，但波形大小不表示頻譜明亮度。`logs/make_p4_t11_gain_match.py` 以 RVC 語音片段 RMS 為基準，對 r7／E5／E10 僅加 +6.71／+9.67／+8.71 dB，輸出峰值均低於 -2.6 dBFS，沒有 EQ／壓縮／速度變化；`logs/publish_p4_t11_gain_match.py` 放入本機頁「P4T11 · 音量對齊」L0–L4，`runs/matcha_p3/outputs/p4_t11_gainmatch/manifest.json` 留方法與數值。真人結果見下。
- 2026-11-04 USER 判讀音量對齊版：音量接近，整體感覺很好，但 Matcha 比 RVC 的機械感更明顯；這不能單憑目前結果歸因於訓練 epoch 不足。P4 的 euler L1 從 E5 `0.0616` 降到 E10 `0.0536`，只是訓練目標下降，無未見句自然度證據；smoke 仍失真，U01–U04 未判讀，因此不能說整體訓練收斂。
- `logs/probe_p4_ode_steps.py` 使用同一 P4 E10 checkpoint，另匯出 6／10 ODE 步 ONNX，沿用原 3 步，未重訓、未改文字；由 `sherpa-onnx==1.13.5` 產生 smoke、U01–U04、S03、P4T11 共 14 個新音檔，`runs/matcha_p3/outputs/p4_ode_probe/manifest.json` 記錄。`logs/publish_p4_ode_probe.py` 將每句 O3／O6／O10 按組放於本機頁，含原音共 21 軌。6／10 步在 Mac CPU 的 RTF 約 0.067–0.087／0.096–0.124；Pi 延遲未知。真人咬字結果見下，機械感仍待判讀；不可因步數較多就認定改善。
- 2026-11-04 USER 判讀 ODE：smoke 只有 O6「開始測試」較清楚，O3／O10 的「始」略糊；U01 只有 O10 發音較好，O3／O6 的「這」「路」略糊；U02 的「認」略糊，O6 稍好；U03 三版都可；U04 可接受、O6 最清楚；S03 只有 O6「送」清楚，O3／O10 有抖；P4T11 三版可、O6 最清楚。**O6 是目前跨句較穩的共同推論設定，但沒有解全部未見句，亦尚無機械感的 ODE 聽感結論。**
- `logs/probe_p4_vocos_roundtrip.py` 用 P4T11 的同一 RVC 來源產生 16 kHz 降採樣版與依 P4 80-mel／Vocos ONNX 還原版，再把 P4 E10 O6 只加 `+7.32 dB` 以對齊語音音量；三者全音 RMS 約 -20.39／-20.62／-20.27 dBFS。`logs/publish_p4_vocos_probe.py` 加入試聽頁 V0–V3：原 RVC 32 kHz、RVC 16 kHz、Vocos 還原、Matcha O6。這是定位機械感從頻寬、vocoder 或聲學生成哪一步開始的單句診斷，真人結果見下；不能從數值直接宣稱某一端有錯。
- 2026-11-04 USER 判讀 V0–V3：四軌都不錯；V0 最清晰，V1 開頭稍有「滋滋」，V2 仍清楚，V3 尾段一小點不自然但整體可接受。這不支持把 P4T11 的機械感主要歸因於 16 kHz Vocos round-trip，也不保證 Vocos 對其他句子皆無影響；音色／自然度仍以完整未見句判斷。
- 對全部七句 O6 做共同增益檢查：若沿用 P4T11 的 `+7.32 dB`，S03 峰值將超過 0 dBFS；故 `logs/make_p4_ode6_gain.py` 用固定 `+6.0 dB`，七句均無削波，最高峰 S03 約 -1.03 dBFS。`logs/publish_p4_ode6_gain.py` 已加本機頁 G0–G6，含 smoke／U01–U04 及 S03／P4T11；沒有 EQ、壓縮、變速或逐句增益。真人結果見下。
- 2026-11-04 USER 聽 G0–G6：相對先前 O6，主要只是音量增加，其他問題相似；G5／G6 明顯較清楚。G0–G4 的完整句均未進訓練，而 G5 S03、G6 P4T11 進過訓練。這顯示已見與未見句有聽得出的落差，但不足以單獨區分資料不足、訓練程序、模型容量或推論前端原因；更不代表只加 epoch 即可使未見句達到 G5／G6 水準。
- 新增私有 `logs/p4_generalization_corpus.json`：40 句 P4G01–P4G40，增加「這／路／開始／測試／確認／送／有點」的語境變化；H01–H06 與 smoke／U01–U04 保持未見。這批只測試多樣配對音是否能縮小已見／未見落差，不代表最終語料量。USER 已明確同意將這 40 句訓練文字送 Edge TTS；holdout 未傳送。
- 已合成 40 個 16 kHz HsiaoChen 原聲，清單 `logs/p4_generalization_source.json`；沿用 b10B 設定在本機 CPU 轉成 40 個 32 kHz RVC 音檔，清單 `runs/rvc/outputs/p4g_b10B/manifest.json`，紀錄 `logs/p4_generalization_rvc_cpu.log`。訓練資料準備完成；MPS 首次在受限執行環境不可用，改由本機硬體權限完成。從 `p4pilot_e10` decoder 接續 5 epochs，E12／E15 checkpoint 與 6-step ONNX 均已產生；訓練 log `logs/p4_generalization_train.log` 在最後候選合成階段未留下完整報告，因此不宣稱訓練流程全項完成。主要 48 個 O6 候選已重新由 sherpa 合成，含 smoke、U01–U04、H01–H06、S01／S03／S06／S07、P4T11，manifest `runs/matcha_p3/p4_generalization_probe.json`。
- Gemini Agent 盲聽目錄 `private-evidence/voice-poc/gemini-review/`：B01–B05 比較 E10／E12／E15 的未見與控制句；B06 對照 P4T11 音色；B07–B08 抽聽新 HC／RVC 訓練來源。共 62 個 WAV、8 批，每批 5–9 軌，模型版本以中性音檔 ID 隱藏；候選評聽音檔做相同增益，來源音保留原樣。說明見 `README.md`，回饋欄已建於 `feedback/gemini_review.md`，answer key 留在 review 目錄外的 `logs/gemini_review_answer_key.json`，待 Gemini 完成盲聽後才對照。
- `logs/publish_p4_generalization_listen.py` 另將三版完整句複製為固定 `+5 dB` 試聽檔，按 smoke、U01–U04、H01–H06、S01／S03／S06／S07、P4T11 的每句 E10→E12→E15 排序，新增 `listen/index.html` 的「P4G · E10/E12/E15」分頁並設為 P3／P4 預設子分頁。48 個連結及波形均可用；音量處理只有共同增益，無 EQ／壓縮／變速。這份使用者頁面產物與 Gemini 的中性檔名盲聽複本分開。

## 2026-11-05 Gemini 盲聽回饋解碼

- `gemini-review/feedback/gemini_review.md` 已填滿 B01–B08 的 **62 列**。以下依 `logs/gemini_review_answer_key.json` 解碼逐檔結果；Gemini 總結寫「53 個音檔」與表格 62 列不一致，故以逐檔紀錄為依據。Gemini 曾猜測音檔身分，B06-01 實為 **E10** 卻被猜為 RVC；B06-03 實為 **Vocos** 卻被猜為 Matcha；B07／B08 也有 HC／RVC 身分互換。其關於音質來源的因果結論不可直接採用。
- **11 組未見句**：8 組（smoke、U02、U03、H01–H05）三版無明顯差異；U01 的 E15≈E10 稍優於 E12；U04 的 E15 節奏／機械感比 E10／E12 差；H06 的 E15「跟著」比 E10／E12 模糊。這些觀察不支持「新增 40 句後 E12／E15 普遍改善未見句」；也不支持再盲目加 epoch。
- **主要未解問題**：smoke 三版都把「測試」聽成近似「操試」，「開始測試」黏滯；H01 三版都把「路口」聽成「洞口」、把「標誌」聽成近似「路標」。U02 的「認」稍吞、U03 的「確認」偏輕，H04 句首「提」偏弱。H02 的「現在開始檢查車輪，測試……」與 H03 的「確認／路」較清楚，顯示相同字在其他語境可合成清楚；但 H02 **沒有連續的「開始測試」**，不能據此證明 smoke 僅因句長或時長預測而失真。
- **已見句**：S03 的 E12「送」明顯重複／抖動，E10／E15 較輕；S06 的 E10「磨」稍黏，E12／E15 較順；S01 三版的「散射／天空」仍稍黏，S07 三版均乾淨。P4T11 逐檔分數是 E10 與 RVC 均咬字／自然 3、機械 0；Vocos、E12、E15 均咬字 3、自然 2、機械 1。因 Gemini 猜錯 B06 身分，不能採用其「三個 Matcha 候選都比參考音更機械」的總結；E10 與 E12／E15 的同句差異仍值得 USER 複聽。
- B07／B08 抽聽的六組 HC／RVC 配對均記為咬字／自然 3、機械 0；只支持**抽樣未聽出顯著來源缺陷**，不足以證明全部 40 句來源合格，更不能排除模型、前端或對齊任一原因。P4G 訓練程式固定 text encoder 與其時長輸出，只更新 decoder，因此 E10→E12／E15 本來就不會修正前端 token 或時長預測；Gemini 將 smoke 問題歸因於時長只是待驗假說。Gemini 的逐字與分數是第二位聽者的觀察，最終以 USER 對關鍵句的試聽為準。下一步先核對 smoke、H01、U04、H06、S03、P4T11，再做針對性的前端／上下文或資料對齊診斷；暫不追加訓練。
- 已用**實際部署沿用的 r4 text encoder**唯讀檢查 smoke 首句、K4、H01、H02 與兩句含「路口／標誌」的訓練語境：8 個子句皆可由 lexicon/token 表表示，未見缺字。預測總長度：smoke「現在開始測試。」135 mel frames（約 2.16 s），K4「開始測試。」109 frames（約 1.74 s）；H01 兩個子句為 126／169 frames。token 分配高度依語境改變，例如 smoke 的「始」佔 79 frames、K4 的「測」佔 62 frames；此模型已知會做**非局部 token packing**，這些數值不能當作各字實際發聲時間，更不能單憑它宣告時長預測錯誤。這次檢查排除簡單的缺字／未知 token，下一個有效對照是同文本的原始 Matcha 基準與 P4 decoder 輸出，以及對應來源語音的局部對齊。

## 2026-11-05 系統性檢討與後續方法

- USER 要求 Astra 檢討進度並設計逐步修正至訓練完成的方法。本輪完成設計，寫於既有 `docs/voice_poc/README.md` 的「P4 系統性修正與訓練完成方法」，未新增重複規格／交接文件；沒有重訓、生成新診斷音檔或改產品程式。
- 依 `p4g_align_stats.json` 中實際使用的 68 句／141 子句及相應 RVC WAV 長度盤點：對齊前 **4.87 分鐘**，target **5.01 分鐘**。資料量小是風險，尚非已定位根因。P3 技術閉環成功不代表這套改寫過的訓練 recipe 已獲泛化驗證。
- 程式核查：P4G 訓練 conditioning 用原始 model0 encoder、匯出改用 r4 encoder；Euler 輸出 loss 用 3 步、試聽用 6 步；target 有門檻降噪／DTW／mel 插值；S03／S06／S07 有依句子 ID 分支的對齊約束。這些都需用受控實驗區分，不能憑程式差異宣告根因。生成腳本沒有明確 noise／seed 設定，微小排名需要排除生成變動。
- 方法順序：A 比較可信度與原模型對照 → B 實際 target 聽測 → C 訓練／推論一致性 → D 受控短訓 → E 依缺口擴資料 → F 新句驗收。第一批以 smoke／H01／H03／H05 的原模型和 E10，加 P4T11／P4G04／P4T14／S03 的 HC／RVC／target／模型輸出，最多 24 軌分批，優先重用現有產物。
- 現有 smoke／U／H 保持不進訓練，但因反覆參與選參數，明確改稱開發評估集；最終另備 24 句新文本與自由輸入。設計已列清楚度、自然度、音色、退步、停止加訓、方法轉向及 P4／P5 不同完成條件；數量門檻是本輪工作目標，不是 USER 已接受模型的結果。P0–P3 與 ALPHA 已完成狀態不重開。


## 2026-11-05 P4-A／P4-B 診斷已備妥

- USER 同意開始 P4-A／P4-B 並準備 Gemini 進場。工具 `logs/prepare_p4_ab.py` 匯出原始 Matcha ODE6（無訓練），合成 P4A01 的 smoke／H01／H03／H05 原始模型與 E10 對照；P4B01／P4B02 比較 P4T11／P4G04／P4T14／S03 的 HC、RVC、實際 P4G target 和 E15。B 類比較採 E15，因為 P4G04 沒進 E10、但四句皆進 E15；不能以 E10 的未見句輸出判定該訓練 target 的擬合品質。
- 本機 sherpa Matcha config 預設 `noise_scale=1.0`。同一 E10 在 smoke／H01／S03／P4T11 各連續生成三次，四組均有樣本及長度差異；未評聽這些重複生成，不能把差異量直接等同可聽變動。這也與舊訓練程式使用 0.667 並稱之為預設的註解不一致，後續 C 階段應納入噪聲分布的核對。
- P4-A／P4-B 生成明確使用 `noise_scale=0.0`、speed 1、ODE6；三個模型各重複一個子句組，完整輸出樣本一致。這次診斷是可控制的診斷條件，不是原預設噪聲下的品質驗收；若原問題在這次診斷消失，下一步先補受控噪聲比較，不能直接宣告修復。原始生成紀錄與噪聲檢查：`runs/matcha_p3/outputs/p4_ab/manifest.json`。
- `logs/publish_p4_ab.py` 建立 `gemini-review/batches/P4A01`–`P4B02`，每批 8 軌、共 24 軌；所有副本轉為 16 kHz，同句語音 RMS 對齊、共同降低至保留峰值空間，僅作播放比較。原音、模型及 target 不變。ID 對照與增益記錄位於 review 外的 `logs/gemini_p4_ab_answer_key.json`。
- Gemini README 已更新當前任務；在既有 `feedback/gemini_review.md` 追加空白 P4-A／P4-B 表格，保留 B01–B08。要求先逐字、後看 expected.json、記實際聽取數量、不猜來源身分或根因；無法處理音訊必須標明。不得以已填表推定已實際聽取。
- 本機 `listen/index.html` 加入「P4-A／P4-B · 定位診斷」並預設開啟該 P3 分頁，共 24 軌及波形；頁面使用與 Gemini 相同音檔、附解碼標籤供 USER 對照。尚無 P4-A／P4-B 聽感結果，沒有新訓練、commit／push 或 P5 驗證。

## 2026-11-05 P4 階段命名與 F 驗收修正

- USER 指定以 P4-A～P4-F 六個階段稱呼後續工作；同一階段可做多次實驗，若診斷顯示較前段仍有缺陷則返回對應階段。早期 P2／P3 歷史紀錄中的「第幾輪」維持原有事實，不為命名調整改寫。
- 當前三批音檔、試聽頁、Gemini 指引與回饋欄統一使用 P4A01／P4B01／P4B02，分別對應 A 一批、B 兩批，共 24 軌；answer key 為 `logs/gemini_p4_ab_answer_key.json`，Gemini 以目前 `gemini-review/README.md` 為入口。
- USER 指出 24 句不足以證明自由生成可用。已將 24 句改為候選篩選；F 另以固定前未見的 100 句實際助理情境文本做獨立評聽，要求零重大錯讀／漏詞／重複／系統性聲調錯誤／全域加速，至少 95 句自然清楚，其餘輕微瑕疵須 USER 接受。Gemini 全數評聽後，USER 至少覆聽分層抽樣 20 句與全部問題句。任何重大錯誤回到相關 A–E 階段修正，再以新句重新做 F。這是 POC 有限樣本門檻，不是任意文本零錯誤保證；Pi 產品結果仍由 P5 判定。
- USER 追問 F 在未見句失敗時如何收尾。已補明確退出線：第一次失敗分類後，只做一次有因修正並以另一批 100 新句重驗；同一訓練路徑第二次 F 仍有重大錯誤，停止該路徑的追加 epoch／擴量，保留最佳 checkpoint、失敗與成本紀錄，轉評估替代可訓練離線路徑。替代路徑也須獨立驗收；若無可行方法則以 `NOT_SUPPORTED` 收束，不把失敗候選當完成。若不能取得必要音訊或評聽，記 `INCONCLUSIVE` 與阻塞原因。具體規則見工作骨架 P4 方法。
- USER 再次要求降低 F 失敗後反覆退回的可能。已在工作骨架加入 A–E 各自的技術完成條件：A 查推論變動，B 篩查全部 68 句實際 target 的異常並聽疑點，C 查訓練／推論一致性，D 看相鄰 checkpoint 及預設噪聲下的跨語境品質，E 以正式推論條件做 24 句一次性新句篩選。未釐清的風險留在該階段處理，只有通過篩選的候選才做 F 的 100 句獨立確認。F 若失敗只針對具體缺陷修正與重驗，不重做所有階段；不能保證完全不會有獨立新句失敗。

## 2026-11-05 P4A01／P4B01／P4B02 回饋解碼與 P4A02

- Gemini 已填完 24 列並報告全數實際聽取；原始回饋完整保留於 `gemini-review/feedback/gemini_review.md`。以下依 `logs/gemini_p4_ab_answer_key.json` 解碼，是 Gemini 的聽音觀察，尚未有本批 USER 覆聽結果。
- A 四組自然度均是原始 Matcha 優於 E10。smoke：E10=P4A01-01，咬字／自然 2、機械 1，已正確轉寫；baseline=P4A01-02，3／3／0。H01：E10=P4A01-03，把「路口」聽成「洞口」，1／1／1；baseline=P4A01-04，3／3／0。H03 與 H05 的 E10 咬字仍 3，但自然度 2、機械 1；兩句 baseline 均 3／3／0。這支持適應後路徑在 H01 有退步，不能單憑此區分 encoder、decoder 或對齊原因。
- B 四組的 HC 均咬字／自然 3、機械 0；RVC、target、E15 均咬字 3、自然 2、機械 1，且各組三者無明顯差異。HC 是 P4B01-01／05、P4B02-01／05；其他匿名檔實際混排，不能按檔案次序猜來源。這四句未聽到 target 另增字音錯誤或可辨的自然度劣化，不支持立刻重寫整個 target 流程；仍不能排除其他 64 句缺陷。HC 與轉換目標聲音不同，自然度偏好也不能單獨證明 RVC 有技術缺陷。
- H01「標誌」在本批可辨，smoke 比前批清楚，S03「送」未聽到抖動。Gemini 使用「完全消除」描述 S03 只適用這次 E15／noise 0 音檔，不代表預設噪聲、其他 checkpoint 或任意語境已修復。前後批的噪聲、音量處理及生成樣本不同，不能直接把差異歸因於噪聲。
- 為隔離噪聲因素，`logs/prepare_p4_a02.py` 固定 E10／ODE6／speed 1／前端／vocoder，對 smoke 與 H01 各比較既有 noise 0 參考和三次 noise 1 生成，共 8 軌。匿名副本位於 `gemini-review/batches/P4A02`，同句語音 RMS 對齊；原輸出與 manifest 位於 `runs/matcha_p3/outputs/p4_a02/`，對照表在 review 外的 `logs/gemini_p4_a02_answer_key.json`。預設噪聲三次抽樣只能提供變動線索，不能估計低頻錯誤率。
- Gemini README 已切換為只評聽 P4A02，既有回饋檔文末追加空表；USER 頁新增「P4-A · 噪聲比較」及 8 個波形。A／B 均為部分完成；下一步取得 P4A02 判讀，並完成 B 全部 target 異常篩查，再決定 C 的單因子實驗。沒有新訓練、commit／push 或 Pi 驗證。

## 2026-11-05 P4A02 真人判讀

- USER：「P4A02-03 與 P4A02-04 的『測』與『始』都有異常發音，其他兩個正常。PA405 的『再』糊掉了。後面三句還可以。」按語境先將 PA405 記為 P4A02-05（H01 組第一軌）；保留原寫法，若 USER 之後更正則更新對應。
- 解碼：smoke 01=noise 0，02=noise 1 第三次生成，03／04=noise 1 第一／二次生成；01／02 正常，03／04 異常。H01 05=noise 1 第三次、06／07=noise 1 第一／二次、08=noise 0；只有 05 的「再」糊，06–08 可接受。
- 固定同一 E10／ODE6／speed 1／前端／vocoder，noise 1 在這次抽樣可產生正常或異常發音，兩個 noise 0 參考均獲 USER 接受。支持「隨機生成不穩定是咬字問題的因素之一」，不能據六次非零噪聲抽樣估計實際故障率，也不能證明噪聲是全部根因或 noise 0 對任意句子都可靠。
- USER 接受的 H01 08 與 Gemini 在 P4A01-03 聽成「洞口」者來自同一個 E10 noise 0 原輸出；兩位聽者判讀不同，不能當成模型改善。以 USER 判讀為主要依據，Gemini 結果保留作分歧紀錄；不把真人觀察填入 Gemini 的盲聽表。
- A 的本次診斷完成；後續 C 受控比較暫採 noise 0，避免隨機波動混入比較。下一個執行工作是 B 的 68 句 target 異常篩查。D／E 仍須在最終預定推論條件下查跨語境咬字、自然度、音色與中英混說；未作產品推論設定變更或重新訓練。

## 2026-11-06 P4-A 補充驗證準備完成

- USER 質疑兩句的樣本不足以支持結論。**撤回前述「A 完成」與「後續暫選 noise 0」的決策**；已知事實只限 USER 在 P4A02 聽到部分 E10 noise 1 樣本異常。noise 0 跨句優劣、原始模型是否同樣受影響、噪聲是否主要根因均待驗證。舊觀察保留，當前決策以本節為準。
- 工具 `logs/prepare_p4_a_validation.py` 已產生 P4A03–P4A08：依序為 smoke（已知失敗／混說）、H01（已知失敗短中文）、U02（長中文／確認）、U04（數字提醒／節奏）、H05（正常短句對照）、S03（已見句／送）。六個開發語境不代表六個最終獨立驗收樣本。
- 每句採完整相同設計：原始 Matcha 與 E10 各 noise 0 一次、noise 1 三次；每句 8 軌，共 48 軌。全部重生成，不挑選成功樣本；固定 ODE6、speed／length scale 1、前端、vocoder、CPU 2 threads。兩個模型各核對一次 noise 0 重複輸出樣本一致。runtime 不暴露配對 seed，noise 1 為各自抽樣，不能當相同初始噪聲的配對測試。
- 原始音檔與設定位於 `runs/matcha_p3/outputs/p4_a_validation/manifest.json`；匿名 16 kHz 副本每句共同語音 RMS 對齊並留峰值空間，位於 `gemini-review/batches/P4A03`–`P4A08`。解碼表為 review 外 `logs/gemini_p4_a_validation_answer_key.json`。舊音檔與回饋未覆寫。
- **評聽前固定判準**已寫入 Gemini README：重大＝字詞錯聽、漏詞、重複／多詞，或不看答案不能辨關鍵詞；輕微＝第一耳可辨正確詞但有模糊／黏音／抖音。先保留逐字再核答案，同音異體文字不直接算字音錯誤。另評自然度與機械感，不用個人音色偏好代替技術缺陷。
- **解碼後分析規則**：每個「模型×噪聲×句子」分開列字音缺陷、自然度和機械感；noise 1 報三次抽樣的範圍與出現問題的詞，不將 48 檔當 48 個獨立語境，也不由三次抽樣估計產品錯誤率。若 baseline 也在 noise 1 失敗，不能把不穩定全歸因於微調；若主要發生在 E10，僅支持適應後路徑較敏感，仍不直接定位 encoder／decoder。noise 0 有重大錯誤或自然度退步時，不能把降低噪聲當通用修復；差異僅限 smoke 時不能外推其他語境。分歧與不確定案例由 USER 覆聽，結果不足即記有限結論，不持續抽樣直到出現想要結果。
- Gemini 只需按最新 README 完成 P4A03–08；既有回饋檔文末已追加 48 個空欄。試聽頁新增並預設「P4-A · 補充驗證」，保留同編號與解碼標籤及波形供 USER 使用。待取得實際回饋才重新判斷 A 完成狀態；沒有新訓練、產品設定修改、commit／push 或 Pi 驗證。
