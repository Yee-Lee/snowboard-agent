# Current handoff

- Updated: 2026-11-24
- Writer: Designer only
- Current milestone: M7 Display UX 完整化
- Current stage: **M7 Test Spec**。USER 已確認 M7 Display 設計可完成整理；正式產品行為在 `display_spec.md` §7，實作接線在 Ch 8 §12，工作包在 M7 §9。視覺圖幀已在 Core 工作樹，`src/` 素材待 Pi Verify 後才能提交；尚未整合 runtime。
- Next owner: Tester
- Entry baseline: M6 Look Verify PASS（Accepted），candidate `0f5185415019105c77bd9d876ed1b525ee7761a7`，Pi run `m6-formal-verify-20261104-01`；正式結果見 [`test_spec_M6.md` §5](../test_spec/test_spec_M6.md)。

## Exact routing

| Owner | 下一步 | 最小讀取範圍 |
| :--- | :--- | :--- |
| Tester | 依選定 M7 行為編寫精簡 Test Spec；用風險決定自動、整合與 Pi／SSD1351 真人判讀範圍，完成後交 Developer | [`display_spec.md` §7](../display_spec.md#7-m7-選定的-display-ux)、[`implement/ch08_display_arbiter.md` §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)、[`milestones/M7.md` §9](../milestones/M7.md)、[`status/design.md`](design.md) |

## Boundary

Display POC partial return 已於 `978d268fe0f068b4fcb674ded1776d5d305f881b` 提交；M7 內容來源為 `4353fbc` 與 `744a4ad`。它提供九類場景草稿、主題 review 工具及首輪 Pi／OLED 播放紀錄；M7D1 未完成，M7D2–M7D6 未執行。Core 的採用與排除判定見 [`status/design.md`](design.md)。實體面板可讀性、閃爍、效能與 lifecycle 的必要檢查在 M7 的 Test Spec／Developer／Verify 階段完成，不等待原 POC 完整包。

M7 仍按 `Design → Test Spec → Developer → Verify` 執行。Designer 已固定 `display_spec.md` §7 的正式版面、圖示、動畫、打字機效果與 OLED 保護；Tester 現在接續 Test Spec。Developer 整合後必須在 Pi 對待提交的相同 bytes 完成適用驗證，才能準備 commit。
