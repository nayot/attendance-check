# Handover

## 25.12.2026 (OpenBot Code Desk)

- **0.4.0 deployed on eng-ai** (25.12.2026 16:58, by OpenBot Tech Support on Nayot's word; healthy, footer
  v0.4.0). Rollback image `attendance-check:pre-0.4.0`; 0.3.0 source backup in the home folder on eng-ai.
- **0.4.0 pushed to `main` and `dev` (tag v0.4.0).** Ask the class: one answer per student (vote =
  tap + **Send**, then locked; one short answer instead of up to 3), and an optional time limit per question
  (10 s – 5 min, countdown on the screen and phones, closes by itself; Reopen drops the limit). No database change.
- Checked: pytest (28) and a headless-browser run of teacher screen + two phones. Not yet seen on a real projector
  or real phones on campus Wi-Fi.
- A restart clears any running question or break, so deploy outside class. No GitHub release page was made for
  v0.4.0 (only the tag).

## 27.11.2026

- **0.3.0 released** (GitHub release v0.3.0) and deployed on eng-ai. **Break timer**: ☕ Break on the attendance list (pops up over the list, not the class screen),
  countdown, +/−1 min, End break, chime at zero (after a page reload, click "Turn on the chime" once).
  Not yet seen in a real browser: check it on the projector before class.
- On campus network no VPN is needed; this Mac has no `eng-ai` ssh alias, use `eng-ai.buu.ac.th`.

## 26.11.2026

**State**
- 0.2.0 released (GitHub release v0.2.0) and deployed on eng-ai (https://eng-ai.buu.ac.th/attendance/, healthy).
- New in 0.2.0: votes (bar/pie) and short answers (grouped answer cloud) via **Ask the class**; sessions open on
  the attendance list instead of the QR code; **Close session** only on the list page; class screen "List" → "← Back".
- Live questions are held in memory only (`app/live.py`); nothing is saved, and a container restart clears them.
- Branches: work on `dev`, fast-forward into `main`. Both pushed and identical.

**Deploy** (needs NetBird VPN: `netbird up`)
`git archive HEAD | ssh eng-ai tar -x -C ~/dockers/production/attendance-check`, then on eng-ai
`cd ~/dockers/production/attendance-check && docker compose up -d --build`. Server `.env` and data stay in place.

**Local testing without SMTP**
Run uvicorn with `PUBLIC_URL=http://<LAN-IP>:8000/attendance`, `SECRET_KEY`, `DATA_DIR`, `ADMIN_EMAILS`,
`STUDENT_DOMAINS`; sign-in codes are printed in the server log ("would send to …").

**Open**
- Not yet tried in a real class (phones on campus Wi-Fi, many students at once).
- Thai and English answers to the same idea are not grouped together (by design; no AI matching).
