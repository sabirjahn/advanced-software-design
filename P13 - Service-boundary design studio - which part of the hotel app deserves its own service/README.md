# P13 · Service-boundary design studio (my work)

Folder: `hotel-booking/` is the P12c project with only docs/ changed, as P13 requires. Steps 1 and 4 were run live on 2026-12-12.

| Check | Where | Status |
|---|---|---|
| 48 green, no code changed | 45 tests + 3 contracts; only docs/ differ from P12c | ✓ |
| The inventory: every store, who writes each table | docs/service-boundaries.md "What runs today" | ✓ |
| One change, three ways (email change and booking-rule change) | docs/service-boundaries.md | ✓ |
| The boundary map: every capability with owner and tables, every crossing call or event | docs/diagrams.drawio page "Service boundaries" + "Who owns what" | ✓ |
| What fails with what (broker stopped, card company stopped) | docs/service-boundaries.md | ✓ broker: 201; card company: 503 after 6.09 s, compensated on restart |
| The scorecard: a score and a reason in every cell; costs from a stated plan | docs/scorecard.md; S7 in docs/quality-scenarios.md | ✓ |
| ADR-009 names what gets worse and the number that would reverse it | docs/adr-009-notifications-service.md | ✓ |
| design-notes: what a team must agree before releasing the notification service alone | docs/design-notes.md "# P13 design notes" | ✓ |
