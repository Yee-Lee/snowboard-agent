# Snowboard Display 產品規格

本文件是 Snowboard Display 使用者可觀察行為的設計權威，定義產品 profile、版面、視覺規則、元件、情境、內容安全與 fallback。Display 的 HAL、Renderer、Arbiter、resource ownership 與 threading 契約分別以 `docs/arch.md`、`docs/implement/ch02a_core_hal.md`、`docs/implement/ch08_display_arbiter.md` 與 `docs/implement/ch10_config.md` 為準。

* **Profile ID**：`DSP-PROFILE-OLED-128`
* **產品語言**：繁體中文優先

任何未在本文件定義的畫面、元件或內容都不屬於目前產品行為。

§1–§6 記錄已完成的 M3–M6 baseline；**M7 的選定產品行為以 §7 為準**。§7 明列取代 baseline 的畫面、文案與 lifecycle 規則；未列出的底層安全、Arbiter 與失敗規則仍沿用 §1–§6。這項向前適用的修訂不重開已 Accepted 的測試或證據。

---

## 1. 範圍與 Profile

### 1.1 權威邊界

本文件負責：

* 使用者看見的 Display layout、component、文案與狀態投影。
* 畫面內容何時顯示、取代、清除或被 Fullscreen 覆蓋。
* 字型、visual token、privacy 與 observable fallback。

本文件不重新定義：

* `DisplayDevice`、Renderer、Arbiter 或 Resource Manager API。
* SPI / GPIO、native ABI、pixel byte order、driver build 或硬體接線。
* State Manager、worker、Event Bus 或 action 的 domain contract。

Listen、Reasoner、Action、Adaptor 與硬體 driver 都不得直接操作產品畫面。它們只能提供已驗證的權威資料，由 Presenter、StatusBar 或 lifecycle fullscreen client 經 `DisplayArbiter` 提交完整 intent。

### 1.2 選定 Profile

| Field | Product requirement |
| :--- | :--- |
| Display class | 128×128 RGB OLED |
| Primary controller | SSD1351 |
| Logical canvas | 128×128、1:1、不縮放 |
| Logical orientation | 使用者觀看時文字保持正向；實體 rotation 由 driver / device profile 映射 |
| Baseline blank | logical frame 全黑，沒有產品內容可見 |
| Normal layout | StatusBar + Main |
| Fullscreen layout | 互斥覆蓋完整畫布 |

ST7789 / LCD 不屬於本 profile。若產品未來選用另一種 panel 或解析度，必須建立新的 profile，不得讓本 profile 隱含縮放或改變 layout。

### 1.3 排除項目

目前不定義：

* Progress UI。
* 觸控、LED、OSD overlay 或跨 owner fullscreen preemption。
* Display process、service、queue 或 IPC。
* 完整對話歷史、debug console 或 raw model output。
* M3–M6 baseline 不含正式 icons、animation asset 本體與 idle burn-in timeout；M7 選定範圍見 §7。

`main.progress` 即使存在於技術 template registry，也不是產品元件，產品 owner 不得提交此 intent。

---

## 2. 視覺基礎

### 2.1 Visual tokens

所有座標以左上為原點，rectangle 使用 `(x, y, width, height)`；右、下邊界不包含在 rectangle 內。

| Token | Value | Requirement |
| :--- | :--- | :--- |
| `canvas.rect` | `(0, 0, 128, 128)` | 1:1 logical canvas |
| `status.rect` | `(0, 0, 128, 20)` | 固定於頂部、單行，不得被 Main 覆蓋 |
| `status.content_rect` | `(4, 2, 120, 16)` | State 文字安全區 |
| `main.rect` | `(0, 20, 128, 108)` | 使用 StatusBar 以下的剩餘畫布 |
| `main.content_rect` | `(4, 24, 120, 100)` | Main Text 與 Error 共用文字安全區 |
| `fullscreen.rect` | `(0, 0, 128, 128)` | Active 時完全遮蔽 Normal |
| `divider` | `y=20`、1 px | StatusBar 與 Main 的固定分隔線 |
| `color.background` | `#000000` | 全畫面背景 |
| `color.foreground` | `#FFFFFF` | State 與一般內容 |
| `color.divider` | `#30343A` | Normal layout 分隔線 |
| `color.error` | `#FFB000` | Main Error 摘要；Status state 仍使用 `color.foreground` 並顯示「錯誤」，不得只以顏色表意 |

同一 profile 不得依內容動態縮放版面、字級或安全邊距。

### 2.2 Typography

| Token | Requirement |
| :--- | :--- |
| `FONT-UI-FAMILY` | Noto Sans TC 2.004；Regular 與 Medium 固定、離線並隨產品提供 |
| `font.status` | `FONT-UI-MEDIUM`，12 px、weight 500、line height 16 px、單行 |
| `font.main` | `FONT-UI-REGULAR`，14 px、weight 400、line height 20 px、最多 5 行 |
| `font.error` | `FONT-UI-MEDIUM`，14 px、weight 500、line height 20 px、最多 5 行 |
| `text.ellipsis` | `…`，必須由 `FONT-UI-REGULAR` 提供 |
| `text.missing_glyph` | `□`，必須由 `FONT-UI-REGULAR` 提供 |
| `text.language` | 繁體中文、ASCII、數字及基本標點 |

換行必須使用實際 glyph pixel width，不得以 Unicode code point、UTF-8 byte 或字數估算。內容超出 Main 高度時 deterministic 截斷，最後一行保留足夠寬度顯示 `…`。不支援的字元逐一替換成 `□`，不得使整個 render 失敗。

### 2.3 Asset inventory

| Asset ID | Family | Repository path | License | Required metadata |
| :--- | :--- | :--- | :--- | :--- |
| `FONT-UI-REGULAR` | Noto Sans TC Regular 2.004 | `src/sbd/core/display/assets/fonts/NotoSansTC-Regular.otf` | `src/sbd/core/display/assets/fonts/OFL-1.1.txt` (SIL OFL 1.1) | SHA-256 `5bab0cb3c1cf89dde07c4a95a4054b195afbcfe784d69d75c340780712237537`；fontversion `131334`；language coverage 含 `zh-tw`、ASCII、數字及基本標點 |
| `FONT-UI-MEDIUM` | Noto Sans TC Medium 2.004 | `src/sbd/core/display/assets/fonts/NotoSansTC-Medium.otf` | 同上 | SHA-256 `bf206dca0975779bac71cb49a037a364156ca98a0c431b1b7d6b29fb8952ac7e`；fontversion `131334`；用於 Status 與 Error |

不得依賴 Raspberry Pi OS 或開發機已安裝的字型。兩個 Noto Sans TC weight 均取自官方 `notofonts/noto-cjk` 的固定 tag `Sans2.004`：`Sans/SubsetOTF/TC/`；授權檔 SHA-256 為 `6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2`。

---

## 3. UI 組成

### 3.1 Layout

| Layout ID | Regions | Normative behavior |
| :--- | :--- | :--- |
| `LYT-NORMAL` | StatusBar + Main | 兩區同時存在、不得越界；每次 intent 產生一個完整 frame |
| `LYT-FULLSCREEN` | Fullscreen | 互斥覆蓋 Normal；active 時 Normal model 可更新但不得 render；release 後只 render 一次最新 Normal model |

StatusBar 與 Main 是兩個同時可見的 region；Fullscreen 是互斥的 composition surface，不是第三個同時顯示的區域。

### 3.2 Components

| Component ID | Region | Input / template | Required behavior |
| :--- | :--- | :--- | :--- |
| `CMP-STATE` | StatusBar | `status.state {state}` | 顯示最新狀態文案；單行、垂直置中、靠左 |
| `CMP-MAIN-TEXT` | Main | `main.text {text}` | Pixel-width 換行、overflow 截斷、missing-glyph fallback；只保存目前內容 |
| `CMP-ERROR` | Main | `main.error {category, summary}` | 顯示安全的錯誤類別與摘要；使用 error style，但不重複 Status state 已顯示的「錯誤」 |
| `CMP-BLANK` | Fullscreen | `fullscreen.blank {}` | 產生全黑 frame，不含文字 |
| `CMP-ANIMATION` | Fullscreen | 核准的 Boot / shutdown asset | M3–M6 baseline deferred；M7 依 §7 納入，bounded、cancelable，失敗回 `CMP-BLANK` |

`fullscreen.text` 只供診斷或已另行定義的產品情境使用，不得取代 Boot / shutdown 的 Blank fallback。M3–M6 baseline 的 Boot / shutdown 只使用 Blank；M7 的選定動畫與 fallback 見 §7。

### 3.3 State 文案

| Authoritative state | 顯示文案 |
| :--- | :--- |
| `IDLE` | `待命` |
| `WAKE` | `準備中` |
| `PERCEPTION` | `接收中` |
| `THINK` | `思考中` |
| `ACTION` | `回應中` |
| `ERROR` | `錯誤` |

Interrupt、recovery、startup 與 shutdown 不是新的 `status.state`。Display 不得為了文案擴充 State Manager state。

---

## 4. 情境與 Lifecycle

### 4.1 Scenario matrix

| Scenario ID | Trigger / authoritative data | Layout / component | Content | Replace / clear |
| :--- | :--- | :--- | :--- | :--- |
| `SCN-BOOT` | App Display lifecycle 啟動 | Fullscreen / Blank | 全黑 | owner `app.lifecycle.boot`；建立第一個有效 Normal model 後 release；failure / NullDisplay 仍須 release ownership |
| `SCN-BOOT-ANIMATION` | M7 app startup lifecycle | Fullscreen / Animation | 核准啟動動畫 | M3–M6 baseline deferred；M7 選定行為見 §7 |
| `SCN-SHUTDOWN-ANIMATION` | M7 graceful shutdown lifecycle | Fullscreen / Animation | 核准關機動畫 | M3–M6 baseline deferred；M7 選定行為見 §7 |
| `SCN-STATE` | 初始 state `IDLE`，其後使用 `StateChanged.new` | Normal / State | §3.3 文案 | StatusBar 啟動時投影一次 `IDLE`；其後每次有效 transition 取代 |
| `SCN-PERCEPTION` | 本回合、目前 session / turn 驗證通過的 `PerceptionResult.text` | Normal / Main Text | 語音、外部訊息或視覺輸入的目前文字 | Presenter 收到新 turn 的 `StateChanged.new == PERCEPTION` 時，先以 `write_main(None)` 清除上一輪內容；其後每個有效結果依 observer 收到順序取代，不合併 |
| `SCN-ACTION-TOOL` | 已驗證、正規化且準備執行的 tool decision | Normal / Main Text | Tool registry 提供的安全動作名稱 | Action 開始時取代；下一輪接收或回到 IDLE 時清除 |
| `SCN-ACTION-SPEAK` | 已驗證且準備交給 speak action 的內容 | Normal / Main Text | 實際要說出的文字 | Dispatch 前取代；下一輪接收或回到 IDLE 時清除 |
| `SCN-INTERRUPT` | SM 已接受 `InterruptRequested` 並開始 convergence | Normal / Main Text | `已中止` | 取代目前 Main；真正回到 IDLE 時清除 |
| `SCN-ERROR` | `StateChanged.new == ERROR` 加上 error owner 提供的 sanitized category / summary | Normal / State + Error | `錯誤`與安全摘要 | 進入 ERROR 時取代 Main；recovery 完成並真正回到 IDLE 時清除 |
| `SCN-SHUTDOWN` | App 進入 graceful shutdown | Fullscreen / Blank | 全黑 | owner `app.lifecycle.shutdown`；維持至 Display stop；M4c起real SSD1351在釋放transport前best-effort present最終全黑frame，使stop後面板仍保持黑；present失敗不得阻止cleanup或延後shutdown |

State Manager 初始 state 為 `IDLE` 且不發布虛構的 `None -> IDLE`，所以 StatusBar 的初始投影不是新增 Event。Presenter 不保存列表、不建立對話歷史，也不自行等待或合併多個結果。

### 4.2 Normal / Fullscreen model

1. Fullscreen active 時，State 與 Main intent 仍更新 backing model，但不得觸發 HAL flush。
2. Fullscreen release 後只 render / flush 一次，內容為當下最新 State 與 Main。
3. 不同 fullscreen owner 競爭時拒絕且不排隊；產品情境不得依賴 retry loop。
4. 同一 owner 可更新目前 fullscreen intent；成功取得 ownership 後必須以 `finally` release。
5. Shutdown 不改寫 Arbiter preemption 契約，也不得強制釋放其他 owner。

### 4.3 Animation extension policy

M3–M6 baseline 的 Animation 尚未進入 selected profile；M7 選定行為見 §7。Boot / shutdown animation 必須使用 Fullscreen stable owner，不得直接呼叫 HAL 或繞過 Arbiter。Animation 必須有明確 duration 上限、可取消，並由 owner 在 `finally` release；asset 缺件、render failure、timeout 或 cancel 時回到 `CMP-BLANK`。Boot animation 不得延後主流程 ready，shutdown animation 不得延後 resource reverse-stop 或改變 exit code。不同 fullscreen owner 的競爭仍依 §4.2 拒絕且不排隊，不為 animation 建立 preemption。

---

## 5. 內容、設定與失敗處理

### 5.1 Content policy

| Allowed | Prohibited |
| :--- | :--- |
| 本回合已驗證的 Perception 文字、tool 安全動作名稱、實際 speak 內容、產品 state、sanitized error category / summary | credential、secret、內部 prompt、hidden context、原始 tool arguments、未處理模型輸出、exception detail、stack trace、過期 session / turn 資料、完整對話歷史 |

Presenter 提交 hint 前必須完成 session / turn freshness 驗證、正規化與 sanitization。過期資料直接丟棄，不得清除或取代目前畫面。

若一筆權威新內容為空字串、只含空白，或 sanitization 後為空，必須清除 Main；不得顯示 placeholder，也不得保留上一筆內容。

### 5.2 Session content setting

產品設定 `SET-SHOW-SESSION-CONTENT`：

* 預設開啟。
* 控制 Perception、Tool 與 Speak 內容。
* State、Error、Blank 與 lifecycle 畫面不受此設定影響。
* 關閉時不得改變 session、action、audio、exit code、resource lifecycle 或 logging policy。
* 設定在 process 啟動時生效，不支援 runtime reload。

### 5.3 Failure 與 fallback

| Condition | Observable result |
| :--- | :--- |
| Missing glyph | 逐字使用 `□`，其餘內容照常 render |
| 空白或 sanitization 後無內容 | 清除 Main，不顯示 placeholder |
| 未知 template / 欄位 | 忽略該次顯示意圖並記錄安全摘要，不影響 session |
| Renderer / HAL runtime failure | 停止後續實體 rendering；仍維持 model / ownership；不改變 session state 或 exit code |
| Real backend startup / config failure | 使用 `NullDisplay`，主流程繼續 |
| `NullDisplay` | 不產生實體畫面，但 ownership 與 backing model 規則仍成立 |

Display failure 不得使 session 進入 ERROR，也不得改變既有 process exit code。

---

## 6. Requirement traceability

| Requirement ID | Requirement | 本文件定位 | Milestone | Approval owner / evidence |
| :--- | :--- | :--- | :--- | :--- |
| `DSP-REQ-001` | OLED 128×128 selected profile；LCD 排除 | §1 | M3 | Designer + Tester；Accepted Display POC / M3 coverage sign-off |
| `DSP-REQ-002` | 固定離線繁中字型與高對比 visual rules | §2 | M3 Design Ready | User + Designer + Reviewer；approved mock / font inventory |
| `DSP-REQ-003` | Normal / Fullscreen 與 State / Main / Error / Blank | §3–§4 | M3 baseline；Error runtime M4c | Designer + Tester；M3 / M4c test spec |
| `DSP-REQ-004` | `SET-SHOW-SESSION-CONTENT` 預設開啟，只控制 Perception / Tool / Speak；startup-static，不支援 runtime reload | §4.1、§5.2 | M4c | User + Designer + Reviewer；M4c design / test approval |
| `DSP-REQ-005` | Sanitized error 與 privacy | §3.2、§4.1、§5.1 | M4c | Designer + Reviewer + Tester；M4c design / test approval |
| `DSP-REQ-006` | Boot / shutdown Blank | §4.1 | M3 baseline；M4c補stop後保持全黑 | Designer + Tester；M3 coverage / Pi evidence；M4c lifecycle regression |
| `DSP-REQ-007` | Boot / shutdown animation 原則與 Blank fallback | §3.2、§4.1、§4.3、§7 | M3–M6 deferred；M7 selected | M7 Test Spec 與 Pi lifecycle 驗證 |
| `DSP-REQ-008` | Missing glyph、NullDisplay 與 runtime failure 不阻斷主流程 | §2.2、§5.3 | M3 baseline；session mapping M4c | Reviewer + Tester；M3 / M4c evidence |
| `DSP-REQ-009` | Progress UI 不屬目前產品行為 | §1.3 | M3 / M4c exclusion | Designer；milestone / test-spec exclusion review |

---

## 7. M7 選定的 Display UX

### 7.1 價值、風險與適用範圍

128×128 OLED 必須讓使用者辨認目前活動、已接受的本輪對話、能力及待命資訊。主要產品失敗風險是把未接受或過期文字顯示成回答、讓動畫掩蓋新狀態、在 interrupt／shutdown 後殘留畫面、或使 OLED 因逐格刷新而妨礙主流程。以下規則自 M7 起取代 §1.3 中的 icon／animation／idle timeout 排除、§2.2／§5.3 的單筆內容 overflow／空白清除方式、§3.2 的單筆 `main.text`、§3.3 的粗略 `PERCEPTION`／`ACTION` 文案，以及 §4.1／§5.1 的單筆取代與 `已中止` 畫面。M3–M6 Accepted baseline 不重測。Progress、完整跨回合歷史、raw tool／model 資料及新 SM state 仍排除。

### 7.2 版面、色彩與圖示

Normal 畫面使用 `(0,0,128,20)` StatusBar、`y=20` 的 1 px 分隔線與 `(0,21,128,107)` Main。左側狀態圖示為 `(4,4,12,12)`；12 px Medium 文案從 `(20,2)` 起。右側依序是工具、語音、視覺三個 `(16,16)` 能力圖示，左上角分別在 `(70,2)`、`(89,2)`、`(108,2)`。Main 對話正文安全區 `(4,24,120,100)`、12 px Regular、16 px 行高，最多六行（既有 M3–M6 `main.text` 維持 14 px 相容）。待命 Main 除 `y=105` 的音量／訊息連線 footer 外留白，不在 Main 重複能力圖示或文字。

通常 StatusBar 黑底、文字與左側圖示白色；右側能力啟用為 `#2E89FF`、停用為 `#8A2D35`，不畫斜線。`觀看` 與 tool primary `工具` 期間整條 StatusBar 為深綠 `#14563E`、文字與左圖示 `#E9FFF2`；SM 已接受 interrupt 並開始收斂時為深黃 `#8B671F`、文字與左圖示 `#FFF5D8`。彩色背景期間三個能力圖示仍保留啟用／停用語義，啟用為亮白、停用為 38% 不透明度的亮白疊在當前背景；活動結束即恢復藍／暗紅。錯誤圖示採實心警示三角及中央鏤空驚嘆號；錯誤文字仍為「錯誤」，不只靠顏色示警。

十個左側 ID 固定為 `SI-01` 待命、`SI-02` 準備中、`SI-03` 聆聽、`SI-04` 讀取、`SI-05` 觀看、`SI-06` 思考中、`SI-07` 回答、`SI-08` 工具、`SI-09` 終止中、`SI-10` 錯誤。只有 SI-03 麥克風雙側音波、SI-05 眼珠左右移動、SI-06 單色沙漏有 12×12 小動畫；其餘七個圖示保持靜態。小動畫只更新左側圖示，不移動文字或 Main；離開其活動、interrupt 被接受、Fullscreen 覆蓋或 Display stop 時停止。缺件時顯示同 ID 靜態圖；SI-06 以 `frame_00.png` 作靜態 fallback。右側能力圖示始終靜態。

### 7.3 權威活動投影與 Main

| 權威情境 | StatusBar | Main 可見內容 |
| :--- | :--- | :--- |
| 真正進 `IDLE` | SI-01 `待命`、黑底 | 清除本輪；底部左顯示實際音量 `音量 0–100%` 或 `音量 --`，右顯示 MQTT `訊息 已連／未連／未啟` |
| `WAKE` | SI-02 `準備中`、黑底 | 清除待命 footer 與上一輪；播放 Gondola（廂型纜車）Main 場景，尚未宣稱開始收音 |
| 單一 `PERCEPTION listen／read／look` | SI-03 `聆聽`／SI-04 `讀取`／SI-05 `觀看`；只有 look 為綠底 | 已接受的使用者輸入在本輪對話中顯示；look 的中間 observation 不直接顯示；不新增「輸入中／查看中」提示行 |
| `THINK` | SI-06 `思考中`、黑底 | 保留本輪對話，不重複追加輸入；實際 streaming speak 開始時立即改為 `回答` |
| `ACTION speak` 或 tool feedback speech | SI-07 `回答`、黑底 | 追加已驗證、實際準備交給 Speak 的回答；無「說話：」前綴 |
| `ACTION tool` primary | SI-08 `工具`、綠底 | 保留本輪對話；只有安全且對使用者有意義的結果才作回答追加，不顯示 raw arguments、`傳送中` 或宣稱外部成功 |
| 已接受 interrupt | SI-09 `終止中`、黃底 | 停止內容揭露，保留當時已可見的本輪文字，直到真正 IDLE 清除或 ERROR 取代 |
| `ERROR` | SI-10 `錯誤`、黑底 | 取代為安全中文摘要；無對應 fault code 時顯示 `操作未完成` |

`ACTION rest` 是內部收尾，保留上一個可見活動直到真正進 IDLE。這些活動 label 是已驗證投影，不新增 SM state；不能單靠 `StateChanged` 猜 `PERCEPTION` 來源、ACTION kind、tool feedback 或已接受 interrupt。必須由具 session／turn freshness 的 SM 只讀投影或等價 observer 取得，過期資料不得改畫面。同一活動切換造成 StatusBar 與 Main 同時變化時，兩者以一個 Normal frame 呈現，不能先露出錯配的狀態／內容。能力取 RM startup snapshot：工具=`tool`、語音=`listen && speak`、視覺=`look`；不把它當成即時 backend 健康。音量讀實際 VolumeControl；訊息連線只表示同一 MQTT adaptor 的 policy／連線狀態，不代表 Wi-Fi 或 Internet。這些資料只在來源實值改變時更新；無權威值就顯示既定未知樣式，不猜測。Error observer 只把安全 fault code 映成固定短句：audio=`音訊暫不可用`、asr=`語音辨識未完成`、llm=`思考未完成`、tts=`語音輸出未完成`、input=`輸入暫不可用`；其他或無前導 code 一律 `操作未完成`，不顯示 exception／traceback。

Main 對話僅保留**目前一輪**。使用者已接受的輸入為淡藍 `#74BEFF`、靠右；已驗證的回答或安全工具結果為白色、靠左。無氣泡底、分隔線或獨立動作提示。新增內容從底部進入；超過六個可見行時最舊行向上移出，不縮小字級，也不保存跨回合歷史。依實際 glyph pixel width 換行，句末標點不得單獨落在新行開頭；缺 glyph 使用 `□`。空白／sanitization 後為空的內容不新增段落，不清除其他已接受段落。`SET-SHOW-SESSION-CONTENT=false` 時隱藏全部本輪輸入、回答、工具結果及其逐字效果，但狀態、待命資訊與安全錯誤仍顯示。Renderer 不接受 raw LLM output、tool arguments、exception 或過期 turn。

### 7.4 打字機效果

對**新增且已驗證的本輪對話文字**套用逐字揭露；StatusBar、待命 footer、WAKE 場景、錯誤摘要、interrupt label 與能力圖示不套用。Developer 必須實作 M7 Presenter 的可取消揭露 task 與 Renderer 的本輪雙色對齊 transcript template；目前 `main.text` 的整段取代無法表達此行為。效果處理的是安全文字，**不等待也不控制** Speak、TTS、ASR、tool 或 SM transition。

每個新段落按可見 grapheme cluster 順序揭露，不能拆開組合字元；每 120 ms 前進一次，最多 20 次更新。新段落初始有 `N` 個 cluster 時，每次揭露 `max(1, ceil(N／20))` 個，以約 2.4 秒內完成；之後新收到的已驗證 fragment 對新 suffix 重新計算步幅。換行、顏色與左右對齊按當前可見前綴重算；同一回答新增已驗證 fragment 時只揭露新 suffix，已顯示前綴不重播。新角色／新段落到來時先立即補齊前段，再開始新段；內容被權威修正而不再是原前綴時，直接以修正後的安全全文取代，不動畫錯誤前綴。每個 tick 只提交最新可見模型，沒有累積待播 frame queue；文字不變時不刷新。

進 IDLE、ERROR、shutdown、Display stop、接受 interrupt 或 session／turn 失效時立即取消 task；interrupt 保留當時已可見前綴，IDLE 清除，ERROR 以摘要取代。Fullscreen active 期間停止逐字 tick，不 flush；release 後只呈現最新安全全文一次，不重播舊動畫。缺失 timer、Renderer failure 或 NullDisplay 不延後主流程；安全全文可立即顯示或維持 model，不能顯示 raw／過期內容。Pi／OLED 若無法按 120 ms 節奏提交每一幀，可合併已逾期的揭露步驟並跳過舊幀，保持順序且讓同一新段落在約 2.4 秒內完整顯示；不可排隊補播、延後語音或任意拉長揭露時間。

### 7.5 動畫資產、ownership 與 OLED 保護

Runtime 素材留在 `src/sbd/core/display/assets/`：`icons/m7/status_*.png`、能力圖示與 `animations/m7/{boot,shutdown,wake,status_icons/si_03_listen,status_icons/si_05_look,status_icons/si_06_think}/frame_*.png`。逐格 PNG 與各 `motion.txt` 是素材輸入；GIF 只供設計檢查，不進 runtime。
- **Boot v2.0**（`src/sbd/core/display/assets/animations/m7/boot/frame_00.png`..`frame_77.png`、`motion.txt`）：共 78 幀（`frame_00`..`frame_29` 一次性 Intro，各 95 ms、共 2.85 秒；`frame_30`..`frame_77` 無縫等待循環，48 幀各 110 ms、每輪 5.28 秒；首輪完整動態 8.13 秒）。
- **Shutdown v2.0**（`src/sbd/core/display/assets/animations/m7/shutdown/frame_00.png`..`frame_27.png`、`motion.txt`）：共 28 幀、總長 2.80 秒（`frame_00`..`frame_24` 各 95 ms，`frame_25`/`26` 各 110 ms，`frame_27` 205 ms 純黑 `#000000`；仍在既有 3.0 秒上限內）。
- 其餘沿用 M7 Accepted 素材：WAKE Main 12 幀、約 996 ms 循環；SI-03／05 各五幀、約 1.08／1.26 秒循環；SI-06 八幀、約 1.38 秒循環。`motion.txt` 記錄候選幀間隔與循環區段，畫面更新可由 runtime 在負載下略過過期幀，不能排隊補播或拖慢主流程。

Boot 使用 Fullscreen stable owner `app.lifecycle.boot`，於 `CORE` display ready 後即非阻塞啟動並涵蓋後續模型載入與暖機（含 Vision 黑圖暖機與 LLM 載入）。Intro 播放 3D 流星穿越（`frame_00`..`frame_17`）與 Snowboard 3D 飛出並收平落地展開雪山字標（`frame_18`..`frame_29`），播畢 `frame_29` 後直接銜接循環進入點 `frame_30` 進入無縫水平雪山滑行循環（`frame_30`..`frame_77`，含加速／Tail Manual、跳台 360° Kickflip 翻轉展示板面與煞車噴雪）；循環接縫由 `frame_77` 直接回捲至 `frame_30`，無黑屏停頓。Intro 與 Loop 均以單調時鐘對應目前經過時間選幀（Loop 以 `elapsed_loop_ms % loop_total_ms` 計算），負載尖峰時直接略過過期幀、不累積補播。當 Observer 完成初始待命 Normal model（`SI-01 待命` + startup capability snapshot + 音量／MQTT footer）後，立即取消並等待 Boot 任務收斂、釋放 `app.lifecycle.boot`，由 Arbiter 執行**單次 atomic render / flush** 切換至待命；無論暖機在 Intro 期間提早完成或歷經多輪循環，都不得為播完 Intro 或滿輪循環而延後 App ready 或按鈕就緒。

啟動失敗（後續 phase 失敗或 Observer 啟動例外）或外部取消（`Ctrl+C`、`stop_boot()`、Display stop、關機介入）時，Boot 任務必須立即收斂並在 `finally` 釋放 `app.lifecycle.boot`；若進入關機則先停 Boot 再由 `app.lifecycle.shutdown` 接手，若直接停止 Display 則清為全黑，不遺留背景任務或改變退出碼。Boot 首幀 `frame_00` 或任一待播 Intro／Loop 幀缺件或尺寸無效時，立即以 `fullscreen.blank`（全黑）取代；正式啟動持有模式（`hold_until_ready=True`）下維持 `app.lifecycle.boot` + Blank 至就緒或取消後釋放（避免提前露出未就緒 Normal 畫面），單次有限播放模式（`hold_until_ready=False`，供離線／單元檢視播完 `frame_00`..`frame_77` 一次）下切回 Blank 後結束並釋放。`NullDisplay` 或渲染降級時仍維持 ownership 規則但不做實體輸出或忙等待。

Shutdown 使用 Fullscreen stable owner `app.lifecycle.shutdown`、bounded best effort（總長 2.80 秒，上限 3.0 秒）：纖薄 3D 雪板自左側滑入（`frame_00`..`frame_05`）、Ollie 躍起落入三色板袋（`frame_06`..`frame_12`）、闔袋拉鍊並閃光鎖定（`frame_13`..`frame_17`）、向左拖離畫面（`frame_18`..`frame_24`），最後 `關機中` 淡出至 `frame_27` 純黑；不為播完動畫延後 reverse-stop，任何取消、缺件或失敗回 Blank，最後面板全黑。WAKE 使用 Normal Main；128×128 WAKE Gondola 圖幀只取其 `y=21..127` 的 Main 部分，StatusBar 必須依最新活動與能力重新合成。WAKE 動畫與同場景音訊／conversation start 並行，離開 WAKE 立即停止；缺件時 Main 可用靜態首幀，若首幀亦缺則 Main 留黑但 StatusBar 仍顯示 `準備中`。各左側小動畫不取得 Fullscreen owner。Normal model 在 Fullscreen active 時可更新 backing model，但不得 flush；release 後只顯示最新模型。不同 Fullscreen owner 競爭仍拒絕且不排隊，沒有新 preemption。

真正進 IDLE 後 60 秒沒有新的對話 state transition，lifecycle client 以 `app.lifecycle.idle` 取得 `fullscreen.blank` 使 OLED 全黑。音量／MQTT backing value 可更新但不喚亮畫面；WAKE 到來先準備最新 Normal model 再 release idle blank。idle timer、WAKE／狀態動畫與打字機 task 在離開有效活動、Display stop、shutdown 或取消時收斂；Display failure 不改 session state 或 exit code。實機需判讀小圖、深色能力停用辨識、閃爍與 update cost；這些是 Verify 的產品風險，不是額外文件簽核。
