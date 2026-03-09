"""
Task definitions for the SchoolLeads crew.

Each task is tied to a specific agent and carries a clear expected output so
that CrewAI can validate completion.
"""

from crewai import Task

from agents import (
    create_followup_agent,
    create_lead_generator_agent,
    create_outreach_agent,
)


def create_lead_generation_task(city: str, agent=None) -> Task:
    """Build the lead-generation task for the given city."""
    if agent is None:
        agent = create_lead_generator_agent()

    return Task(
        description=(
            f"Search for schools in '{city}' that are potential customers for "
            "the Mindler Career Guidance Program. "
            "Focus on private schools, CBSE/ICSE/IB schools, and reputed state-board "
            "schools. For each school try to find: school name, full address/location, "
            "principal or counsellor name, official email, phone number, and website. "
            "Save every school as a lead using the lead_storage tool with status 'new'. "
            "Aim to find at least 5 schools."
        ),
        expected_output=(
            "A numbered list of schools saved to the leads database, each showing: "
            "school name, location, contact person, email, and phone."
        ),
        agent=agent,
    )


def create_outreach_task(agent=None) -> Task:
    """Build the outreach task."""
    if agent is None:
        agent = create_outreach_agent()

    return Task(
        description=(
            "Retrieve all leads with status 'new' from the leads database using the "
            "lead_reader tool. "
            "For each school: \n"
            "  1. Use the email_template tool to generate a personalised outreach email "
            "     (type: outreach). \n"
            "  2. Use the email_log tool to log the email (log_type: outreach). \n"
            "  3. Use the lead_storage tool to update the lead status to 'contacted'. \n"
            "Process every new lead — do not skip any."
        ),
        expected_output=(
            "A summary listing each school contacted, confirming the outreach email was "
            "generated and logged, and that the lead status was updated to 'contacted'."
        ),
        agent=agent,
    )


def create_followup_task(agent=None) -> Task:
    """Build the follow-up task."""
    if agent is None:
        agent = create_followup_agent()

    return Task(
        description=(
            "Retrieve all leads with status 'contacted' from the leads database using "
            "the lead_reader tool. "
            "For each school: \n"
            "  1. Use the email_template tool to generate a follow-up email "
            "     (type: followup). \n"
            "  2. Use the email_log tool to log the email (log_type: followup). \n"
            "  3. Use the lead_storage tool to update the lead status to 'followed_up'. \n"
            "Process every contacted lead — do not skip any."
        ),
        expected_output=(
            "A summary listing each school that received a follow-up email, confirming "
            "the follow-up email was generated and logged, and that the lead status was "
            "updated to 'followed_up'."
        ),
        agent=agent,
    )
