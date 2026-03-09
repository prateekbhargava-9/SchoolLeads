"""
Entry point for the SchoolLeads agent system.

Usage:
    python main.py                    # runs for Bangalore (default)
    python main.py --city "Mumbai"
    python main.py --city "Delhi" --mode leads      # only generate leads
    python main.py --city "Delhi" --mode outreach   # only do outreach on new leads
    python main.py --mode followup                  # only follow up contacted leads
    python main.py --list                           # print current leads database
"""

import argparse
import os
import sys

from dotenv import load_dotenv

load_dotenv()


def _check_api_key() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        print(
            "ERROR: OPENAI_API_KEY is not set.\n"
            "Copy .env.example to .env and add your OpenAI API key.",
            file=sys.stderr,
        )
        sys.exit(1)


def _print_leads() -> None:
    """Print the current leads database in a readable table."""
    import csv

    leads_path = os.path.join(os.path.dirname(__file__), "leads_data.csv")
    if not os.path.exists(leads_path):
        print("No leads found. Run the agent first to generate leads.")
        return

    with open(leads_path, newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("Leads database is empty.")
        return

    try:
        from tabulate import tabulate

        print(
            tabulate(
                [
                    [
                        r["school_name"],
                        r["location"],
                        r["contact_person"],
                        r["email"],
                        r["status"],
                    ]
                    for r in rows
                ],
                headers=["School", "Location", "Contact", "Email", "Status"],
                tablefmt="rounded_outline",
            )
        )
    except ImportError:
        for row in rows:
            print(
                f"{row['school_name']} | {row['location']} | "
                f"{row['contact_person']} | {row['email']} | {row['status']}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SchoolLeads – AI-powered school lead generation, outreach & follow-up"
    )
    parser.add_argument(
        "--city",
        default="Bangalore",
        help="City or region to search for schools (default: Bangalore)",
    )
    parser.add_argument(
        "--mode",
        choices=["full", "leads", "outreach", "followup"],
        default="full",
        help=(
            "Which part of the pipeline to run: "
            "'full' (default), 'leads', 'outreach', or 'followup'"
        ),
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Print the current leads database and exit",
    )
    args = parser.parse_args()

    if args.list:
        _print_leads()
        return

    _check_api_key()

    # Import here so missing API key is caught first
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

    mode = args.mode

    if mode == "full":
        from crew import build_crew

        crew = build_crew(city=args.city)
        result = crew.kickoff()
        print("\n" + "=" * 60)
        print("PIPELINE COMPLETE")
        print("=" * 60)
        print(result)

    elif mode == "leads":
        from crewai import Crew, Process

        agent = create_lead_generator_agent()
        task = create_lead_generation_task(city=args.city, agent=agent)
        crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=True)
        result = crew.kickoff()
        print("\n" + "=" * 60)
        print("LEAD GENERATION COMPLETE")
        print("=" * 60)
        print(result)

    elif mode == "outreach":
        from crewai import Crew, Process

        agent = create_outreach_agent()
        task = create_outreach_task(agent=agent)
        crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=True)
        result = crew.kickoff()
        print("\n" + "=" * 60)
        print("OUTREACH COMPLETE")
        print("=" * 60)
        print(result)

    elif mode == "followup":
        from crewai import Crew, Process

        agent = create_followup_agent()
        task = create_followup_task(agent=agent)
        crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=True)
        result = crew.kickoff()
        print("\n" + "=" * 60)
        print("FOLLOW-UP COMPLETE")
        print("=" * 60)
        print(result)

    _print_leads()


if __name__ == "__main__":
    main()
