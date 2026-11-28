import datetime
import re

# Career start date
start_date = datetime.date(2019, 8, 1)

# Years of experience, rounded to 1 decimal place
today = datetime.date.today()
experience_years = round(today.year - start_date.year + (today.month - start_date.month) / 12, 1)
whole_years = int(experience_years)

with open("README.md", "r", encoding="utf-8", newline="") as file:
    content = file.read()

# 1. About section: "7.3 years of hands-on experience"
content = re.sub(
    r"\d+\.\d+ years of hands-on experience",
    f"{experience_years} years of hands-on experience",
    content,
)

# 2. Header badge: EXPERIENCE-7.3%20YEARS (shields.io URL, spaces encoded as %20)
content = re.sub(
    r"EXPERIENCE-[\d.]+(?:%2B)?%20YEARS",
    f"EXPERIENCE-{experience_years}%20YEARS",
    content,
)

# 3. Stats strip: <b>7+</b><br/>Years of experience (kept in sync if present)
content = re.sub(
    r"<b>[\d.]+\+?</b>(<br/>Years of experience)",
    rf"<b>{whole_years}+</b>\1",
    content,
)

with open("README.md", "w", encoding="utf-8", newline="") as file:
    file.write(content)

print(f"Experience updated to {experience_years} years.")
