# Current handoff

- Updated: 2026-11-04
- Writer: Designer only
- Current milestone: M7 Display UX 完整化
- Current stage: **M7 Design**。USER 已選擇進入 M7，將未完成的 Display UX discovery 納入 Core M7 設計工作；POC 既有成果作為輸入，不視為已採用的產品契約或完整回交。
- Next owner: Designer
- Entry baseline: M6 Look Verify PASS（Accepted），candidate `0f5185415019105c77bd9d876ed1b525ee7761a7`，Pi run `m6-formal-verify-20261104-01`；正式結果見 [`test_spec_M6.md` §5](../test_spec/test_spec_M6.md)。

## Exact routing

| Owner | 下一步 | 最小讀取範圍 |
| :--- | :--- | :--- |
| Designer | 依 partial return 的採用判定，修訂正式 Display UX 規格及 M7 實作設計；必要的實機觀察直接納入 M7 | [`status/design.md`](design.md)、[`milestones/M7.md` §9](../milestones/M7.md)、[`display_spec.md`](../display_spec.md)；Display repo `978d268` 的 `docs/pm_handoff/DELIVERY-DISPLAY-POC-M7-UX-DISCOVERY-001.md` |

## Boundary

Display POC partial return 已於 `978d268fe0f068b4fcb674ded1776d5d305f881b` 提交；M7 內容來源為 `4353fbc` 與 `744a4ad`。它提供九類場景草稿、主題 review 工具及首輪 Pi／OLED 播放紀錄；M7D1 未完成，M7D2–M7D6 未執行。Core 的採用與排除判定見 [`status/design.md`](design.md)。實體面板可讀性、閃爍、效能與 lifecycle 的必要檢查在 M7 的 Test Spec／Developer／Verify 階段完成，不等待原 POC 完整包。

M7 仍按 `Design → Test Spec → Developer → Verify` 執行。開發前須固定 `display_spec.md` 的正式版面、圖示、動畫、OLED 保護與資產政策；M7 的 test spec 與工作包在 Design 後形成。候選內容在 Pi 以待提交的相同 bytes 驗證後才能準備 commit。
