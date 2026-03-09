"""
Agent definitions for the SchoolLeads system.

Three agents work together as a crew:
  1. LeadGeneratorAgent  – finds schools and collects contact details.
  2. OutreachAgent       – crafts and logs initial pitch emails.
  3. FollowUpAgent       – identifies schools awaiting a reply and sends follow-ups.
"""

import os

from crewai import Agent
from langchain_openai import ChatOpenAI

from tools import (
    EmailLogTool,
    EmailTemplateTool,
    LeadReaderTool,
    LeadStorageTool,
    SchoolSearchTool,
)


def _llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"),
        temperature=0.3,
    )


# Instantiate shared tool objects
school_search = SchoolSearchTool()
lead_storage = LeadStorageTool()
lead_reader = LeadReaderTool()
email_template = EmailTemplateTool()
email_log = EmailLogTool()


def create_lead_generator_agent() -> Agent:
    """Agent responsible for discovering schools and saving them as leads."""
    return Agent(
        role="School Lead Generator",
        goal=(
            "Find schools in the specified city or region that are good prospects "
            "for the Mindler Career Guidance Program and save their details into "
            "the leads database."
        ),
        backstory=(
            "You are an expert B2B research analyst with deep knowledge of the "
            "Indian K-12 education landscape. You know how to find private and "
            "public schools, identify the right decision-makers (principals, "
            "counsellors, school directors), and capture accurate contact "
            "information. You care about data quality and always verify the "
            "school details before saving them."
        ),
        tools=[school_search, lead_storage],
        llm=_llm(),
        verbose=True,
        allow_delegation=False,
    )


def create_outreach_agent() -> Agent:
    """Agent responsible for composing and logging first-touch outreach emails."""
    return Agent(
        role="Outreach Specialist",
        goal=(
            "Read all new school leads from the database, generate a personalised "
            "outreach email for each school, log the email, and mark each lead "
            "status as 'contacted'."
        ),
        backstory=(
            "You are a persuasive B2B sales professional who specialises in "
            "EdTech. You know how to craft warm, value-driven emails that resonate "
            "with school principals and administrators. You always personalise "
            "messages and focus on student outcomes rather than product features."
        ),
        tools=[lead_reader, lead_storage, email_template, email_log],
        llm=_llm(),
        verbose=True,
        allow_delegation=False,
    )


def create_followup_agent() -> Agent:
    """Agent responsible for sending follow-up emails to contacted schools."""
    return Agent(
        role="Follow-Up Coordinator",
        goal=(
            "Read all school leads with status 'contacted' from the database, "
            "generate a polite follow-up email for each, log the email, and "
            "update their status to 'followed_up'."
        ),
        backstory=(
            "You are a diligent relationship manager who understands that most "
            "deals are closed on the follow-up. You are persistent but never "
            "pushy, and you always add new value or social proof in each "
            "follow-up to keep the conversation alive."
        ),
        tools=[lead_reader, lead_storage, email_template, email_log],
        llm=_llm(),
        verbose=True,
        allow_delegation=False,
    )
