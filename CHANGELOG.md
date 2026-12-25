# Changelog

## 0.4.0 — 2026-12-25

- **One answer per student.** In **Ask the class**, a vote or a short answer can be sent once and can't be changed
  or sent again (before, a vote could be changed until answers stopped, and up to 3 short answers were allowed).
  On the phone a vote is a tap on a choice, then **Send**, so a mis-tap can still be fixed before sending. The
  server refuses a second answer, also from another device, and **Reopen answers** doesn't unlock students who
  already answered.
- **Time limit per question** (optional, off by default): 10 s to 5 min in the **Ask the class** dialog, which
  remembers the last choice. The class screen and the phones count down with the server's clock, and answers close
  by themselves at zero (**Time's up**). **Stop answers** closes early; **Reopen answers** opens again without a time
  limit. Still held in memory only: nothing is saved.

## 0.3.0 — 2026-11-27

- **Break timer.** **☕ Break** on the attendance list starts a countdown (5, 10, 15, 20 minutes or any length up to
  120) shown full screen over the list with the time to be back, **+ 1 min** / **− 1 min** and
  **End break**. At zero the screen shows **Break is over** with a chime. Held in memory only, like live questions.

## 0.2.0 — 2026-11-26

- A new session opens on its **attendance list**, not the QR code, so the code is shown only when the teacher
  chooses (**Show check-in QR code**). The dashboard also opens running sessions on their list.
- **Close session** is only on the attendance list, set apart at the bottom, no longer on the class screen.
- **Votes and short answers** (like Kahoot or Mentimeter). On the attendance list, **Ask the class** starts a vote
  (2–8 choices, live bar or pie chart) or a short-answer question (live answer cloud: similar answers are grouped
  and grow with the number of students who gave them). Students join from a QR code on screen or from their
  check-in page, sign in as usual, and answer on their phone (the question text is optional); new questions appear by themselves. Answers are
  anonymous on screen and held in memory only: nothing is saved.

## 0.1.3 — 2026-10-27

- **Fix: students could become teachers.** When a teacher domain was also a student domain (staff and students
  sharing one domain), every student counted as a teacher, saw the dashboard instead of the student page, and
  could start their own session and check in there. Those check-ins never reached the class's report. A teacher
  domain now makes nobody a teacher if the address is also in a student domain; list such teachers individually.
- Settings shows a warning when a teacher domain is also a student domain.

## 0.1.2 — 2026-10-12

- Attendance tables (report email, report page and CSV) have one column per check held (check-in, each
  mid-class check, check-out) plus a **Checks** column such as `2/3`, highlighted when a student missed one.
  Checks that were planned but never opened get no column.

## 0.1.1 — 2026-10-12

- The attendance report email has the list as a table in the message body (HTML table plus a plain-text
  Markdown-style table), so it can be read or pasted directly, including by AI assistants. The CSV attachment is
  gone; CSV download stays on the report page.

## 0.1.0 — 2026-10-12

First release.

- Teachers start a class session (class name optional) and show a rotating, HMAC-signed QR code.
- Students sign in with Google, Microsoft or any OpenID Connect provider, or with a one-time email code, limited
  to allowed email domains, and check in with one scan.
- Live display with the running list (name, email, time), pause/resume, full screen and keyboard shortcuts.
- Mid-class checks and check-out, planned at setup or added during class.
- Confirmation email to each student and an attendance report to the teacher on close with a CSV attachment, sent from the
  teacher's own Gmail through the Gmail API, or via SMTP.
- Attendance list with CSV download, re-send by email, and corrections (add by hand, remove).
- Archive, unarchive and delete sessions.
- Admin settings: institution name, logos, accent colour, default language, student domains, teacher domains or
  individual teachers, time zone, QR interval, email defaults.
- English and Thai interface and emails, with Thai dates in the Buddhist era.
- Built-in teacher's manual (Help), in English and Thai.
- Single Docker container with SQLite, served under a URL sub-path behind a reverse proxy.
