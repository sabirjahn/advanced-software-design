# Evidence index

| Item | Label | Requirement | Actions | Expected outcome | Actual outcome | Environment | Limitation |
|---|---|---|---|---|---|---|---|
| Last ticket, two overlapping requests | Simulated | Capacity rule | Classroom model: Alex and Emma request Friday's last ticket at the same moment | 1 confirmation, 1 Sold out, count 20 | The broken model saved 21 bookings for 20 tickets | Classroom model on the lesson page | A model, not our app; it shows how the problem can happen |
| Repeat click | Simulated | Duplicate rule | Classroom model: Alex clicks Book again after a missing reply | B42 returned, no second booking | The broken model saved a new booking for every click | Classroom model | A model, not our app |
| Sold-out requirement | Proposed | Sold-out requirement | Friday has 20 confirmed; Alex clicks Book | Sold out, no new booking, count 20 | Not run | None yet | No executable booking app exists in this baseline |
| Response time | Proposed | Performance concern | 20 synthetic booking requests | Times compared with a target "to agree" | Not run | None yet | No target agreed, nothing measured |
