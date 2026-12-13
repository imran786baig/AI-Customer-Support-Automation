# Jira Setup Guide (optional)

This project was tracked in **Excel** (`03_Project_Execution/Task_Tracker.xlsx`), designed to look like a Jira issue list.
No live Jira project was used. If you want to show the same backlog in Jira, import `Jira_Import_Tasks.csv`.

> Simulated portfolio project. All names are fictional. Import into a **new test project**, not a project your team already uses.

## What the CSV contains

| Item | Count |
|---|---|
| Epics | 10 (Issue Id 1–10) |
| Stories, tasks and bugs | 56 (Issue Id 101–156, same numbers as FDA-101 to FDA-156) |
| Statuses | To Do, In Progress, In Review, Done, Blocked (snapshot at 9 Oct 2026) |
| Sprints | OFD Planning, OFD Sprint 0 … OFD Sprint 5, OFD UAT & Launch |

Each task's `Parent Id` points to its epic. Dependencies and remarks are added to the description text.

## Steps (Jira Cloud, company-managed Scrum project)

1. Create a new project: **Projects → Create project → Scrum → Company-managed**. Name it *Online Food Delivery (Portfolio)*, key `FDA`.
2. Check the workflow has the statuses **To Do, In Progress, In Review, Done, Blocked**. Add *In Review* and *Blocked* if missing (Project settings → Workflows).
3. Go to **Settings (gear) → System → External System Import → CSV** (or *Import issues* from the project's ⋯ menu).
4. Upload `Jira_Import_Tasks.csv`. Choose the new project. Set **Date format** to `yyyy-MM-dd`.
5. Map fields:
   - Issue Id → **Issue Id**, Parent Id → **Parent Id**
   - Issue Type, Summary, Description, Priority, Status → same-name fields
   - Story Points → **Story point estimate** (or Story Points)
   - Sprint → **Sprint**, Due Date → **Due date**, Start Date → **Start date** (if the field exists), Labels → **Labels**
   - Assignee Name → leave **unmapped** (the people are fictional), or map to your own user
6. Map values for Status if Jira asks (e.g. *Blocked* → *Blocked*).
7. Run the import, then open the **Backlog** to see sprints and the **Timeline** to see epics.

## Tips

- If the import fails on Sprint values, remove the Sprint mapping and create sprints manually, then drag issues in.
- Use the `Labels` column (e.g. `FDA-127`) to find issues by their original tracker key.
- Take screenshots of the board and backlog for your portfolio only after the import works.
