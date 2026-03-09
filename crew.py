"""
Crew orchestration for the SchoolLeads system.

Assembles the three agents and their tasks into a CrewAI Crew and kicks off
the full lead-generation → outreach → follow-up pipeline.
"""

from crewai import Crew, Process

from agents import (
    create_followup_agent,
    create_lead_generator_agent,
    create_outreach_agent,
)
from tasks import (
    create_followup_task,
    create_lead_generation_task,
    create_outreach_task,
)


def build_crew(city: str) -> Crew:
    """
    Build and return a CrewAI Crew for the given city.

    The crew runs sequentially:
      1. Lead Generator – finds schools in *city* and saves them.
      2. Outreach Agent – sends first-touch emails to all new leads.
      3. Follow-Up Agent – follows up with all previously contacted leads.
    """
    lead_gen_agent = create_lead_generator_agent()
    outreach_agent = create_outreach_agent()
    followup_agent = create_followup_agent()

    lead_gen_task = create_lead_generation_task(city=city, agent=lead_gen_agent)
    outreach_task = create_outreach_task(agent=outreach_agent)
    followup_task = create_followup_task(agent=followup_agent)

    # outreach depends on lead generation; follow-up depends on outreach
    outreach_task.context = [lead_gen_task]
    followup_task.context = [outreach_task]

    return Crew(
        agents=[lead_gen_agent, outreach_agent, followup_agent],
        tasks=[lead_gen_task, outreach_task, followup_task],
        process=Process.sequential,
        verbose=True,
    )
