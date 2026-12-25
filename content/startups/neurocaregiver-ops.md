# NeuroCaregiver Ops

> **Summary:** A weekly home-care task tracker for brain-implant trials that checks whether family caregivers can keep up with daily setup above an 85% completion line and flags any unclear log entries.

## 1. Paralyzed patients often stop using working brain implants at home because unpaid family caregivers burn out from daily setup chores

- **Why 1 — Why do paralyzed patients in home brain-implant studies stop using devices that worked well in the hospital?** Even when an implant decodes speech or moves a computer cursor accurately in a clinic, daily life at home depends on an unpaid family member. That caregiver must charge external batteries, align headsets, and reconnect dropped wireless links every morning and night.
- **Why 2 — Why do trial coordinators miss caregiver burnout until a family drops out?** Standard brain-implant dashboards track decoding accuracy and sensor signal quality, not the daily chores happening at the kitchen table. Coordinators rarely see how many mornings a week a spouse or parent spent fixing a lost connection.
- **Why 3 — Why does a small rise in daily troubleshooting quickly push a household past its breaking point?** Adding 15 minutes of troubleshooting for each dropped wireless link on top of 20 minutes of daily headset fitting and charging quickly adds 90 to 200 minutes of extra unpaid work every week. That extra load competes directly with feeding, turning, medication schedules, and sleep.
- **Why 4 — Why do paper checklists and free-text spreadsheets hide slipping home care?** Busy family caregivers and home nurses write mixed notes such as "pending", leave cells blank, or make typos. Casual spreadsheet formulas often skip those rows or accidentally count them as finished, hiding missed sessions for weeks.
- **Why 5 — Why does NeuroCaregiver Ops require an 85% weekly completion rate and zero unclear rows?** Holding any week that contains even one unclear entry—and checking exact row counts—prompts a study nurse to call the family early and fix hardware friction before the patient abandons the implant.

## 2. Three weekly log rules and a 90-minute burden line reveal when home setup is overwhelming a family

- **85% weekly completion floor:** At least 85% of logged weekly caregiver tasks must be clearly marked as completed, with at least one task recorded in the week.
- **Zero unclear entries allowed:** Only clear finished words (such as done, pass, ok, yes, or completed) count as completed, while clear missed words or blank cells count as not done. Any ambiguous word (such as pending or a typo) is flagged as unclear and holds the weekly check even if completed tasks exceed 85%.
- **Exact row-count balance:** Completed, missed, and unclear task counts must be whole numbers up to 100,000 that add up exactly to the total number of logged rows, while task names and personal notes stay local in the browser.
- **90-minute weekly setup burden guide:** A companion calculator estimates weekly caregiver effort as daily setup minutes times 7 plus 15 minutes per dropped connection, comparing it against an illustrative 90-minute weekly ceiling (for example, 7 minutes a day with 1 fix equals 64 minutes, while 22 minutes a day with 6 fixes reaches 244 minutes).

## 3. Home trials track brain signal accuracy well today, yet almost none measure kitchen-table caregiver strain before families quit

Brain-computer interface trials have already kept home systems running for years in dedicated households, yet real-world trials rarely report standardized caregiver burden alongside device uptime. NeuroCaregiver Ops is an untested software prototype whose 85% completion line and 90-minute weekly workload guide are illustrative starting numbers rather than proven clinical cutoffs. Counting completed chores also cannot measure emotional exhaustion, sleep loss, or physical strain—a caregiver can finish 100% of tasks while deeply burned out. Before hospital use, study sponsors and IRB reviewers require validated caregiver strain surveys such as the Zarit Burden Interview, hands-on usability testing with real families, and private medical-grade data storage.

## Plain Definitions for Every Term Used in This Writeup

- **BCI (Brain-Computer Interface):** A medical device that reads brain signals to help people with paralysis communicate or control computers.
- **CSV (Comma-Separated Values):** A simple plain-text table format where each line is one row and commas separate columns.
- **IRB (Institutional Review Board):** An independent ethics committee that reviews human medical studies to protect patients and their families.
- **Zarit Burden Interview:** A well-tested clinical questionnaire used in medical studies to measure stress, exhaustion, and strain felt by family caregivers.
