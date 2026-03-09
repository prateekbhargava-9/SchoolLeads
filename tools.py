"""
Tools for the SchoolLeads agents.

Provides:
- SchoolSearchTool: DuckDuckGo-powered web search to find schools and their contact info.
- LeadStorageTool: CSV-backed persistent storage for tracking lead status.
- EmailTemplateTool: Generates personalised outreach and follow-up email bodies.
"""

import csv
import os
from datetime import date

from crewai.tools import BaseTool
from duckduckgo_search import DDGS
from pydantic import Field

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

LEADS_CSV = os.path.join(os.path.dirname(__file__), "leads_data.csv")
OUTREACH_LOG_CSV = os.path.join(os.path.dirname(__file__), "outreach_log.csv")
FOLLOWUP_LOG_CSV = os.path.join(os.path.dirname(__file__), "followup_log.csv")

LEAD_FIELDS = [
    "school_name",
    "location",
    "contact_person",
    "email",
    "phone",
    "website",
    "status",
    "notes",
    "date_added",
]

LOG_FIELDS = ["school_name", "email", "subject", "body", "date_sent"]


def _ensure_csv(path: str, fieldnames: list[str]) -> None:
    """Create the CSV file with a header row if it does not exist yet."""
    if not os.path.exists(path):
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()


# ---------------------------------------------------------------------------
# 1. School Search Tool
# ---------------------------------------------------------------------------


class SchoolSearchTool(BaseTool):
    """Search the web for schools in a given city / region."""

    name: str = "school_search"
    description: str = (
        "Search the internet for schools in a specified city or region. "
        "Input should be a search query such as "
        "'top CBSE schools in Bangalore' or 'private schools Delhi NCR contact'. "
        "Returns a list of school names, locations and any contact details found."
    )

    def _run(self, query: str) -> str:  # type: ignore[override]
        try:
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=10):
                    results.append(f"- {r['title']}: {r['body']} (URL: {r['href']})")
            return "\n".join(results) if results else "No results found."
        except (RuntimeError, ValueError, KeyError, TimeoutError) as exc:
            return f"Search failed: {exc}"


# ---------------------------------------------------------------------------
# 2. Lead Storage Tool
# ---------------------------------------------------------------------------


class LeadStorageTool(BaseTool):
    """Save a new school lead or update an existing one in the CSV database."""

    name: str = "lead_storage"
    description: str = (
        "Save or update a school lead in the leads database. "
        "Input must be a pipe-separated string with exactly these fields in order: "
        "school_name|location|contact_person|email|phone|website|status|notes. "
        "Valid status values: new, contacted, followed_up, converted, not_interested. "
        "Example: St. Mary's School|Bangalore|Principal John|john@stmarys.edu|9876543210|stmarys.edu|new|Interested in career guidance"
    )

    def _run(self, lead_data: str) -> str:  # type: ignore[override]
        _ensure_csv(LEADS_CSV, LEAD_FIELDS)
        parts = [p.strip() for p in lead_data.split("|")]
        if len(parts) < 8:
            return (
                "Error: expected 8 pipe-separated fields: "
                "school_name|location|contact_person|email|phone|website|status|notes"
            )

        row = {
            "school_name": parts[0],
            "location": parts[1],
            "contact_person": parts[2],
            "email": parts[3],
            "phone": parts[4],
            "website": parts[5],
            "status": parts[6],
            "notes": parts[7],
            "date_added": str(date.today()),
        }

        # Read existing leads
        existing_leads: list[dict] = []
        with open(LEADS_CSV, newline="") as f:
            reader = csv.DictReader(f)
            for existing_row in reader:
                existing_leads.append(dict(existing_row))

        # Update if the school already exists, otherwise append
        updated = False
        for existing_lead in existing_leads:
            if existing_lead["school_name"].lower() == row["school_name"].lower():
                existing_lead.update(row)
                updated = True
                break

        if not updated:
            existing_leads.append(row)

        with open(LEADS_CSV, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=LEAD_FIELDS)
            writer.writeheader()
            writer.writerows(existing_leads)

        action = "Updated" if updated else "Saved"
        return f"{action} lead for '{row['school_name']}' (status: {row['status']})."


# ---------------------------------------------------------------------------
# 3. Lead Reader Tool
# ---------------------------------------------------------------------------


class LeadReaderTool(BaseTool):
    """Read leads from the CSV database, optionally filtered by status."""

    name: str = "lead_reader"
    description: str = (
        "Read school leads from the database. "
        "Input should be a status filter such as 'new', 'contacted', 'followed_up', "
        "'converted', 'not_interested', or 'all' to retrieve every lead."
    )

    def _run(self, status_filter: str = "all") -> str:  # type: ignore[override]
        _ensure_csv(LEADS_CSV, LEAD_FIELDS)
        rows: list[dict] = []
        with open(LEADS_CSV, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if status_filter.lower() == "all" or row["status"].lower() == status_filter.lower():
                    rows.append(dict(row))

        if not rows:
            return f"No leads found with status '{status_filter}'."

        lines = [f"Found {len(rows)} lead(s) with status '{status_filter}':"]
        for row in rows:
            lines.append(
                f"  • {row['school_name']} | {row['location']} | "
                f"Contact: {row['contact_person']} | Email: {row['email']} | "
                f"Phone: {row['phone']} | Status: {row['status']} | Notes: {row['notes']}"
            )
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# 4. Email Template Tool
# ---------------------------------------------------------------------------


class EmailTemplateTool(BaseTool):
    """Generate a personalised outreach or follow-up email for a school."""

    name: str = "email_template"
    description: str = (
        "Generate a professional outreach or follow-up email for a school. "
        "Input must be a pipe-separated string: "
        "email_type|school_name|contact_person|location. "
        "email_type must be 'outreach' or 'followup'. "
        "Example: outreach|St. Xavier's School|Ms. Sharma|Mumbai"
    )

    rep_name: str = Field(default_factory=lambda: os.getenv("MINDLER_REP_NAME", "Mindler Team"))
    rep_email: str = Field(default_factory=lambda: os.getenv("MINDLER_REP_EMAIL", "schools@mindler.com"))
    rep_phone: str = Field(default_factory=lambda: os.getenv("MINDLER_REP_PHONE", "+91-XXXXXXXXXX"))

    def _run(self, params: str) -> str:  # type: ignore[override]
        parts = [p.strip() for p in params.split("|")]
        if len(parts) < 4:
            return "Error: expected email_type|school_name|contact_person|location"

        email_type, school_name, contact_person, location = parts[0], parts[1], parts[2], parts[3]

        if email_type.lower() == "outreach":
            return self._outreach_email(school_name, contact_person, location)
        elif email_type.lower() == "followup":
            return self._followup_email(school_name, contact_person, location)
        else:
            return "Error: email_type must be 'outreach' or 'followup'."

    def _outreach_email(self, school_name: str, contact_person: str, location: str) -> str:
        subject = f"Empowering Students at {school_name} with Mindler's Career Guidance Program"
        body = f"""Subject: {subject}

Dear {contact_person},

I hope this message finds you well!

My name is {self.rep_name}, and I represent Mindler — India's most trusted AI-powered career
guidance platform used by over 3 million students across leading schools.

I am reaching out to explore how Mindler's Career Guidance Program can benefit the students of
{school_name}, {location}. Here's what makes Mindler special:

✅ Psychometric Assessments – Discover each student's unique strengths, personality type,
   and learning style.
✅ AI-Powered Career Matching – 800+ career paths mapped to individual profiles.
✅ College & Course Guidance – Expert guidance on choosing the right stream (Science /
   Commerce / Arts), colleges, and entrance exams.
✅ Dedicated Counsellors – 1-on-1 sessions with certified career counsellors.
✅ Parent Workshops – Aligning parent aspirations with student potential.

Schools partnering with Mindler see measurable improvements in student confidence, reduced
academic stress, and better college placements.

I would love to schedule a 20-minute call or an on-campus demo at your convenience. Could
you please share a suitable time?

Looking forward to your response.

Warm regards,
{self.rep_name}
Mindler Career Guidance
📧 {self.rep_email}
📞 {self.rep_phone}
🌐 https://www.mindler.com
"""
        return body

    def _followup_email(self, school_name: str, contact_person: str, location: str) -> str:
        subject = f"Following Up: Mindler Career Guidance Program for {school_name}"
        body = f"""Subject: {subject}

Dear {contact_person},

I hope you're doing well!

I'm following up on my earlier email about Mindler's Career Guidance Program for
{school_name}, {location}. I understand everyone is busy, so I'll keep this brief.

We have recently partnered with several schools in your region, and the response from
students and parents has been outstanding. Here are a few quick highlights:

🏆 93% of students reported feeling more confident about their career choices.
📈 Schools saw a 40% increase in stream-selection satisfaction among Class 10 students.
🎓 Colleges have noted better-prepared applicants from Mindler partner schools.

I'd love to share how we can customise this program specifically for {school_name}.
Could we schedule a brief 15-minute introductory call this week?

Please feel free to reach me directly at {self.rep_phone} or reply to this email.

Warm regards,
{self.rep_name}
Mindler Career Guidance
📧 {self.rep_email}
📞 {self.rep_phone}
🌐 https://www.mindler.com
"""
        return body


# ---------------------------------------------------------------------------
# 5. Email Log Tool
# ---------------------------------------------------------------------------


class EmailLogTool(BaseTool):
    """Log a sent outreach or follow-up email to the audit CSV."""

    name: str = "email_log"
    description: str = (
        "Log a sent email to the audit trail. "
        "Input must be a pipe-separated string: "
        "log_type|school_name|email_address|subject|body_summary. "
        "log_type must be 'outreach' or 'followup'. "
        "Example: outreach|St. Xavier's School|principal@stxaviers.edu|Subject line|Brief summary"
    )

    def _run(self, params: str) -> str:  # type: ignore[override]
        parts = [p.strip() for p in params.split("|", 4)]
        if len(parts) < 5:
            return "Error: expected log_type|school_name|email|subject|body_summary"

        log_type, school_name, email_addr, subject, body = (
            parts[0], parts[1], parts[2], parts[3], parts[4]
        )
        log_path = OUTREACH_LOG_CSV if log_type.lower() == "outreach" else FOLLOWUP_LOG_CSV
        _ensure_csv(log_path, LOG_FIELDS)

        with open(log_path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
            writer.writerow(
                {
                    "school_name": school_name,
                    "email": email_addr,
                    "subject": subject,
                    "body": body,
                    "date_sent": str(date.today()),
                }
            )
        return f"Logged {log_type} email for '{school_name}' to {log_path}."
