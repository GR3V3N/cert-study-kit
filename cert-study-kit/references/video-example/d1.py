"""Application Automation: worked example. The questions themselves are in EXAMPLE-Question-Bank.txt, linked by number."""


def d_flow(g):
    g.flow("f", 0, 0, 13, 8.6, "Workflow Studio: Equipment loan", [
        ("trigger", "Created", "Loan table", 1, "", 0), ("action", "Update Record", "State is Requested", 1, "", 0),
        ("action", "Ask for Approval", "equipment owner", 2, "hl", 0), ("logic", "If approved", "", 2, "", 0),
        ("action", "Wait For Condition", "State is Collected", 2, "hl", 1), ("subflow", "Send confirmation", "subflow", 3, "good", 1)])
    g.form("l", 13.9, 0, 10.1, 5.4, "Loan", "LOAN0001021", [("Asset", "Projector 12", 1, "ref"), ("State", "Requested", 1, ""), ("Approver", "Equipment owner", 2, "ref"), ("Approval", "Requested", 2, "hl")], buttons=("Update",))
    g.box("s", 13.9, 6.3, 10.1, 2.3, "One subflow, many callers", "loans, repairs, returns", at=3, style="good")
    g.box("b", 0, 9.5, 24, 2.5, "When to use a business rule instead", "logic right before or after the database write, or in a set order with other business rules", at=4, style="dark")


C1 = dict(
    title="Steps, approvals and waiting: use a flow", draw=d_flow,
    beats=[
        ("Think of a flow as the process written down, step by step. The trigger says when it starts. Here, that is a new loan request. Below the trigger come the actions, in order.",
         1, "Trigger = when it starts. Actions = what happens, in order."),
        ("Now the parts that take time. Ask for Approval waits for the owner's decision. Wait For Condition holds the flow until the projector is marked as collected. That may take days, and you write no script for it.",
         2, "Approval and waiting are ready-made steps in a flow."),
        ("The confirmation steps go into a subflow. A subflow has no trigger of its own. Something calls it. So loans, repairs and returns can all share the same one.",
         3, "A subflow has no trigger: it is called, so it can be reused."),
        ("Business rules still have a place. Choose one when logic must run right before or after the database write, in the same thread, or in a set order with other business rules.",
         4, "Tied to the database write? Business rule. A process over time? Flow.")],
    q=dict(n=1,
           why="A flow has ready-made steps for the approval and the wait, and the shared confirmation goes into a subflow that other processes can call.",
           why_cap="A flow has approval and wait steps built in, and a subflow makes the confirmation reusable.",
           trap=(0, "A business rule runs around a database operation, such as saving the record. Waiting days for a person is what the approval action in a flow is made for.",
                 "A business rule runs around a database operation. A flow action can wait for a person.")),
    refs=[
        ("Wait For Condition action", "Inputs",
         "https://www.servicenow.com/docs/r/zurich/build-workflows/workflow-studio/wait-for-condition-flow-designer.html"),
        ("Ask for Approval action", "Example",
         "https://www.servicenow.com/docs/r/zurich/build-workflows/workflow-studio/ask-approval-flow-designer.html"),
        ("Exploring subflows", "Subflows overview",
         "https://www.servicenow.com/docs/r/zurich/build-workflows/workflow-studio/exploring-subflows.html")],
    note="When to keep a business rule: developer.servicenow.com, Pro developer guide, Flow Designer vs Business Rules. The Zurich Business rules page also says to use Workflow Studio for new process automation. Set a due date or timeout so a flow does not wait forever.")


def d_sched(g):
    cols = [("Number", .31), ("Due", .38), ("State", .31)]
    g.list("a", 0, 0, 11, 4.9, "Loans at 17:00", "Due before Today", cols, [(["LOAN0001021", "2026-12-20 16:00", "On loan"], 1, "bad"), (["LOAN0001034", "2026-12-21 12:00", "On loan"], 1, "bad")])
    g.form("f", 11.9, 0, 12.1, 4.9, "Scheduled Script Execution", "Mark overdue loans", [("Active", "true", 2, ""), ("Run", "Daily", 2, "hl"), ("Time", "02:00:00", 2, "hl")], at=2, buttons=("Update", "Execute Now"))
    g.list("b", 0, 5.8, 11, 6.2, "Loans at 02:01", "Due before Today", cols, [(["LOAN0001021", "2026-12-20 16:00", "Overdue"], 4, "good"), (["LOAN0001034", "2026-12-21 12:00", "Overdue"], 4, "good")], at=4)
    g.script("s", 11.9, 5.8, 12.1, 6.2, "Run this script", ["var loan = new GlideRecord('x_acme_loan_loan');", "loan.addQuery('state', 'on_loan');", ("loan.addQuery('due', '<', gs.daysAgoStart(0));", 3, "hl"), "loan.query();", "loan.setValue('state', 'overdue');", "loan.updateMultiple();"], at=3)


C2 = dict(
    title="Work that starts by the clock: a scheduled job", draw=d_sched,
    beats=[
        ("Look at these two loans. Their due time has passed, but both still say on loan. Time went by, and that is all. No one saved the record, so nothing on the table had a reason to run.",
         1, "Time passing is not a record change, so no business rule runs."),
        ("A scheduled job has its own reason to run: the clock. In Scheduled Jobs, you choose to run a script of your choosing. Then you set Run to Daily, and the time to two in the morning.",
         2, "Run says how often. Time says when."),
        ("The script goes in the field called Run this script. No loan starts this job, so the script has to find the loans itself. This one queries for loans that are still out and were due before today.",
         3, "No record starts the job, so the script queries for its records."),
        ("At two o'clock the job runs, and both loans become overdue. You do not have to wait for the night to try it. The Execute Now button on the job runs the script immediately.",
         4, "The job runs on schedule, or right away with Execute Now.")],
    q=dict(n=2,
           why="A scheduled job starts at a set time, and it needs no user and no record change. Its script finds the late loans and updates them.",
           why_cap="A scheduled job runs at a set time, with no record change needed.",
           trap=(0, "A business rule needs something to happen to the record, such as an update. At night nobody touches these loans, so the rule would never run.",
                 "It needs a record operation, and at night nothing happens to these loans.")),
    refs=[
        ("Automatically run a script of your choosing", "Procedure",
         "https://www.servicenow.com/docs/r/zurich/platform-administration/time-configuration/t_ScheduleAScriptExecution.html"),
        ("Scheduled jobs", "Scheduled jobs",
         "https://www.servicenow.com/docs/r/zurich/platform-administration/time-configuration/c_ScheduledJobs.html"),
        ("Workflow Studio flow trigger types", "Scheduled triggers",
         "https://www.servicenow.com/docs/r/zurich/build-workflows/workflow-studio/flow-triggers.html")],
    note="A flow with a Daily trigger can also start work at a set time. It was left out of the options because the script already exists. A scheduled flow may start a little later than its set time, because flows are processed asynchronously. Option B fails because script actions are triggered by events only, and nothing here fires one. Option D fails because a fix script runs after an install or upgrade, or when an admin runs it.")


CONCEPTS = [C1, C2]
