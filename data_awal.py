"""Starting content: goals, key results, routines and action plan.

Everything can be edited in the app. This file is only used when there is no saved data yet.
"""

AREAS = {
    "CA": ("Career Advancement", "💼", "A secure life: do well in my current career, grow, and focus on getting promoted"),
    "LS": ("Learning & Development", "📚", "Grow my soft skills, improve my English, and get back into coding with Python, R and SQL"),
    "FM": ("Financial Management", "💰", "Healthy, stable, well-planned finances: income, savings, emergency fund and money for experiences"),
    "FT": ("Faith", "🕌", "Build a good foundation to live each day and reach my goals well"),
    "PS": ("Personal Growth", "🌱", "Be more positive, more confident and emotionally stable"),
}

# code: (goal, action plan steps, [Q1, Q2, Q3, Q4], key results)
# Key result: text, or (text, target, unit) / (text, target, unit, current) when it has a number.
# Taken from the 2027 life plan table.
GOALS = {
    "CA-01": ("Pass CPNS 2026 (Statistician position)",
        ["Map out which institution to choose", "Find the timeline, put it in a spreadsheet and Google Calendar",
         "Sort out the administration documents (bismillah, pass!)", "Practise questions (books, YouTube, tryouts)"],
        [["Pass the CPNS administration stage", "Reach the target SKD score", "Prepare for SKB"],
         ["Take the SKB test", "Complete the CPNS selection", "Fill in the DRH form if I pass"],
         ["Adapt to the new career", "Develop my work competencies"],
         ["Evaluate my career progress", "Write a 2028 career plan"]],
        ["Practise SKD and SKB questions 30 minutes a day", ("Tryout score", 0, "points"), "Pass CPNS", "Join CPNS training"]),
    "CA-02": ("Get into an MT program",
        ["Prepare CV, LinkedIn and portfolio", "Apply to every MT opening (check social media), at least 3x a day", "Practise test questions"],
        [["Apply to MT 3 times"], ["Evaluate career opportunities"], ["Apply to other opportunities if needed"], []],
        ["Apply to 3 jobs a day", "Practise psychological tests and interviews", "Get a new offer", "Join the training program"]),
    "LS-01": ("English (B1-B2)",
        ["Practise each section, make time for questions or study", "Every 2 weeks, take a practice test to check my level"],
        [["Reach English level B1", "Listening practice 2x a week", "Speaking practice 2x a week"],
         ["Work towards B2", "Finish 1 course", "Conversation practice"],
         ["Reach English level B2", "Regular speaking practice", "Evaluate my ability"],
         ["Maintain B2", "Evaluate my English progress"]],
        [("Q1 test score", 560, "points"), ("Q2 test score", 600, "points"), ("Q3 test score", 650, "points"), ("Q4 test score", 700, "points")]),
    "LS-02": ("Coding (Python, R, SQL)",
        ["Practise with MySkill and build a portfolio"],
        [["Review Python basics", "Learn basic SQL"], ["Finish 1 course", "Practise Python and SQL"],
         ["Learn R", "Build 1 portfolio project"], ["Finish 1 more portfolio project", "Evaluate my skills"]],
        ["Start uploading to LinkedIn and GitHub", "Finish 1 course within 2 weeks and 1 new portfolio"]),
    "FM-01": ("Emergency Fund",
        ["Save Rp10.5 million (3 months), then continue to Rp21 million (6 months)"],
        [["Start saving the emergency fund"], ["Grow the emergency fund"], [], ["Evaluate the emergency fund"]],
        [("Phase 1: 3 months of expenses", 10500000, "Rp"), ("Phase 2: 6 months of expenses", 21000000, "Rp")]),
    "FM-02": ("iPhone purchase",
        ["iPhone 15 128GB (new) basic/pro, budget Rp16 million (Rp3.5 million start + Rp1.2 million a month)",
         "Plan A: Rp8.3 million", "Plan B: Rp13.3 million at the end of March 2027"],
        [["Choose the iPhone", "Collect the purchase fund"], ["Buy the iPhone within budget if possible"], [], []],
        [("iPhone fund", 16000000, "Rp", 3500000)]),
    "FM-03": ("Annual Savings",
        [],
        [["Monthly budgeting"], ["Evaluate spending", "Save and invest consistently"],
         ["Keep savings consistent", "Evaluate assets and investments", "Keep a healthy cash flow"],
         ["2027 financial review", "Evaluate the portfolio", "Set 2028 financial targets"]],
        ["Use a budgeting template", "Write down every expense", "Don't use the savings money", "Learn to balance needs and wants"]),
    "FM-04": ("Experiences",
        ["Experience fund of about Rp300 thousand a month"],
        [["Make an experience wishlist"], ["Do 1 new experience"], ["Add more new experiences"], []],
        []),
    "FT-01": ("Fardhu (obligatory prayers)",
        ["Never make up (qada) Subuh and Isya again", "Quran reading and dua after fardhu prayers", "Memorise Juz 30"],
        [["Keep all 5 daily prayers", "Dua after prayer", "Read the Quran"], ["Stay consistent with obligatory worship", "Memorise Juz 30"],
         ["Maintain my worship routine", "Continue memorising Juz 30", "Improve the quality of my worship"],
         ["Evaluate worship consistency", "Evaluate my memorisation"]],
        ["Daily tracker filled: build it slowly until it feels right, fardhu first"]),
    "FT-02": ("Sunnah",
        ["Morning and evening dhikr", "Monday and Thursday sunnah fasting", "Learn the meaning of Quran verses"],
        [["Morning and evening dhikr"], ["Sunnah prayers 2x a week", "Monday and Thursday fasting"],
         ["Stay consistent with sunnah prayers"], ["Keep my good habits"]],
        []),
    "PS-01": ("Health",
        ["Exercise (swimming, yoga or pilates)"],
        [["Exercise 2x a week", "Try swimming or pilates"], ["Exercise regularly", "Improve my lifestyle"],
         ["Build stamina"], ["Keep the exercise routine"]],
        ["Swim 2x a week", "Pilates or yoga once a month"]),
    "PS-02": ("Reflection",
        ["Short journaling 3x a week (gratitude + reflection)", "Weekly review every Sunday: check life plan progress, update status",
         "Monthly review: adjust priorities if needed"],
        [["Journal 2-3x a week", "Weekly review", "Scroll less"], ["Monthly review", "Improve emotional stability"],
         ["Journal consistently", "Evaluate my self-development"], ["Annual reflection", "Set 2028 personal goals"]],
        [("Monthly reviews completed", 12, "reviews")]),
    "PS-03": ("Growth Mindset",
        ["Pick a list of 6-12 books early in the year", "Read 15-20 minutes a day (e.g. before bed)", "Write 3 takeaways for each finished book"],
        [["Read 1 book"], ["Read 2 books"], ["Read 2 books", "Apply what I learn"], ["Finish the target of 6-12 books"]],
        [("Books finished (at least 4)", 4, "books"), "Takeaway notes for every book"]),
}

# (id, name, goal code). Daily is kept small on purpose: it has to fit around a full-time job.
HABITS = [
    ("d01", "Pray all 5 daily prayers", "FT-01"),
    ("d02", "One small sunnah practice", "FT-02"),
    ("d03", "30-minute focus block (see today's focus)", ""),
    ("d04", "Log today's spending (2 minutes)", "FM-03"),
]

MONTHLY = [
    ("m01", "Transfer savings on payday (emergency, iPhone, annual)", "FM-03"),
    ("m02", "Review the monthly budget", "FM-03"),
    ("m03", "Exercise at least 8 times", "PS-01"),
    ("m04", "Write a monthly review in the Journal", "PS-02"),
    ("m05", "Send 1 MT application", "CA-02"),
    ("m06", "Finish 4 English sessions or more", "LS-01"),
    ("m07", "Finish 4 coding sessions or more", "LS-02"),
    ("m08", "Read at least 1/3 of a book", "PS-03"),
]

QUARTERLY = [
    ("q01", "Update key result numbers", ""),
    ("q02", "Finish 1 coding mini project", "LS-02"),
    ("q03", "Take an English test or mock test", "LS-01"),
    ("q04", "Enjoy 1 new experience", "FM-04"),
    ("q05", "Try 1 thing outside your comfort zone", "PS-03"),
    ("q06", "Review all goals and plan the next quarter", "PS-02"),
]
