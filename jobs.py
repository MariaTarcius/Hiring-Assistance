from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

import requests


@dataclass
class JobOpening:
    id: str
    title: str
    location: str
    tech_tags: List[str]
    seniority: str
    employment_type: str
    summary: str
    company_name: str
    apply_url: str  # Real link to apply (career page or job posting)


JOBS: List[JobOpening] = [
    JobOpening(
        id="TS-ENG-001",
        title="Python Backend Engineer",
        location="Bangalore, India",
        tech_tags=["python", "django", "rest", "postgresql", "docker"],
        seniority="Mid",
        employment_type="Full-time",
        summary="Work on scalable backend services and REST APIs for a SaaS analytics platform.",
        company_name="Freshworks",
        apply_url="https://www.freshworks.com/company/careers/",
    ),
    JobOpening(
        id="TS-ENG-002",
        title="Full-Stack Engineer (React / Node)",
        location="Remote",
        tech_tags=["javascript", "typescript", "react", "node", "express", "mongodb"],
        seniority="Mid",
        employment_type="Full-time",
        summary="End-to-end feature ownership across a modern TypeScript-based web stack.",
        company_name="GitLab",
        apply_url="https://about.gitlab.com/jobs/apply/",
    ),
    JobOpening(
        id="TS-ENG-003",
        title="Data Engineer",
        location="Chennai, India",
        tech_tags=["python", "pyspark", "airflow", "sql", "aws"],
        seniority="Senior",
        employment_type="Full-time",
        summary="Design and operate reliable data pipelines and analytics infrastructure on the cloud.",
        company_name="Zoho",
        apply_url="https://www.zoho.com/careers/job-openings/",
    ),
    JobOpening(
        id="TS-ENG-004",
        title="Machine Learning Engineer",
        location="Hyderabad, India",
        tech_tags=["python", "pytorch", "tensorflow", "mlops", "docker", "kubernetes"],
        seniority="Mid",
        employment_type="Full-time",
        summary="Build and productionize ML models for recommendation and personalization systems.",
        company_name="Microsoft",
        apply_url="https://careers.microsoft.com/professionals/us/en/search-results",
    ),
    JobOpening(
        id="TS-ENG-005",
        title="DevOps Engineer",
        location="Remote",
        tech_tags=["aws", "azure", "gcp", "terraform", "kubernetes", "ci/cd"],
        seniority="Mid",
        employment_type="Full-time",
        summary="Own cloud infrastructure, CI/CD, and reliability for multiple product teams.",
        company_name="HashiCorp",
        apply_url="https://www.hashicorp.com/careers",
    ),
    JobOpening(
        id="TS-ENG-006",
        title="Frontend Engineer (React)",
        location="Mumbai, India",
        tech_tags=["react", "javascript", "typescript", "html", "css"],
        seniority="Junior",
        employment_type="Full-time",
        summary="Create beautiful, accessible user interfaces for a consumer web product.",
        company_name="Flipkart",
        apply_url="https://www.flipkartcareers.com/#!/joblist",
    ),
    JobOpening(
        id="TS-ENG-007",
        title="Backend Developer (Python)",
        location="Remote",
        tech_tags=["python", "django", "flask", "postgresql", "redis"],
        seniority="Junior",
        employment_type="Full-time",
        summary="Build and maintain APIs and services for a fast-growing startup.",
        company_name="Razorpay",
        apply_url="https://razorpay.com/jobs/",
    ),
    JobOpening(
        id="TS-ENG-008",
        title="Software Engineer (Full Stack)",
        location="Bangalore, India",
        tech_tags=["react", "node", "javascript", "mongodb", "aws"],
        seniority="Mid",
        employment_type="Full-time",
        summary="Work on product features end-to-end for a B2B SaaS platform.",
        company_name="Postman",
        apply_url="https://www.postman.com/careers/",
    ),
    # Fresher & startup roles (variety for all candidate levels)
    JobOpening(
        id="TS-ENG-009",
        title="Fresher Software Developer",
        location="Chennai, India",
        tech_tags=["python", "javascript", "sql", "html", "css"],
        seniority="Junior",
        employment_type="Full-time",
        summary="Entry-level role for fresh graduates; mentorship and growth in a product startup.",
        company_name="Chargebee",
        apply_url="https://www.chargebee.com/careers/",
    ),
    JobOpening(
        id="TS-ENG-010",
        title="Junior Full Stack Developer",
        location="Remote",
        tech_tags=["react", "node", "javascript", "mongodb"],
        seniority="Junior",
        employment_type="Full-time",
        summary="Fresher-friendly role at an early-stage startup; build features end-to-end.",
        company_name="Dunzo",
        apply_url="https://www.dunzo.com/careers",
    ),
    JobOpening(
        id="TS-ENG-011",
        title="Backend Engineer (Fresher)",
        location="Bangalore, India",
        tech_tags=["python", "django", "postgresql", "redis"],
        seniority="Junior",
        employment_type="Full-time",
        summary="Startup role for new grads; work on APIs and services with a small team.",
        company_name="Slice",
        apply_url="https://slice.it/careers",
    ),
    JobOpening(
        id="TS-ENG-012",
        title="Frontend Developer (React)",
        location="Hyderabad, India",
        tech_tags=["react", "javascript", "typescript", "css"],
        seniority="Junior",
        employment_type="Full-time",
        summary="Entry-level frontend role at a product company; build UI components.",
        company_name="Darwinbox",
        apply_url="https://darwinbox.com/careers",
    ),
    JobOpening(
        id="TS-ENG-013",
        title="Software Engineer",
        location="Remote",
        tech_tags=["python", "react", "aws", "docker"],
        seniority="Mid",
        employment_type="Full-time",
        summary="Full-stack role at a growth-stage startup; own features and ship to production.",
        company_name="CleverTap",
        apply_url="https://clevertap.com/careers/",
    ),
]


def _infer_seniority_from_title(title: str) -> str:
    t = title.lower()
    if "senior" in t or "lead" in t or "principal" in t or "staff" in t:
        return "Senior"
    if "junior" in t or "fresher" in t or "entry" in t or "intern" in t:
        return "Junior"
    return "Mid"


def fetch_realtime_jobs_from_api(limit: int = 12, category: str = "software-dev") -> List[JobOpening]:
    """
    Fetch real-time remote job listings from Remotive public API.
    Returns list of JobOpening; on failure returns empty list (caller can use static list).
    """
    out: List[JobOpening] = []
    try:
        url = "https://remotive.com/api/remote-jobs"
        params = {"limit": limit}
        if category:
            params["category"] = category
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        jobs = data.get("jobs") or []
        for j in jobs:
            title = (j.get("title") or "Software Engineer").strip()
            company = (j.get("company_name") or "Company").strip()
            apply_url = (j.get("url") or "").strip()
            if not apply_url:
                continue
            loc = (j.get("candidate_required_location") or "Remote").strip() or "Remote"
            tags = list(j.get("tags") or [])
            if not tags and "description" in j:
                desc = (j.get("description") or "").lower()
                for tech in ["python", "javascript", "react", "node", "java", "go", "aws", "sql"]:
                    if tech in desc:
                        tags.append(tech)
            job_type = (j.get("job_type") or "full-time").replace("_", " ").title()
            summary = (j.get("description") or "")[:300].strip()
            if summary:
                summary = re.sub(r"\s+", " ", summary)
            out.append(
                JobOpening(
                    id=f"REM-{j.get('id', len(out))}",
                    title=title,
                    location=loc,
                    tech_tags=tags[:10],
                    seniority=_infer_seniority_from_title(title),
                    employment_type=job_type,
                    summary=summary or "Remote role — see link for details.",
                    company_name=company,
                    apply_url=apply_url,
                )
            )
    except Exception:
        pass
    return out


def _normalize(text: str) -> str:
    return (text or "").strip().lower()


def get_matching_jobs(
    candidate_location: str,
    candidate_tech_stack: str,
    desired_positions: str,
    limit: int = 8,
    jobs_list: Optional[List[JobOpening]] = None,
) -> List[JobOpening]:
    """
    Retrieval over job openings (real-time + static). Scores by location, tech stack, and desired role.
    """
    loc = _normalize(candidate_location)
    stack = _normalize(candidate_tech_stack)
    desired = _normalize(desired_positions)
    pool = jobs_list if jobs_list is not None else JOBS

    matches: List[tuple[int, JobOpening]] = []

    for job in pool:
        score = 0

        # Location match: same city/country or remote is flexible
        job_loc = _normalize(job.location)
        if loc and (loc in job_loc or job_loc in loc):
            score += 3
        elif "remote" in job_loc:
            score += 1

        # Tech stack overlap
        for tag in job.tech_tags:
            if tag in stack:
                score += 2

        # Desired position / title keywords
        title_norm = _normalize(job.title)
        if desired:
            if any(word in title_norm for word in desired.split()):
                score += 2

        if score > 0:
            matches.append((score, job))

    # Sort by score descending and take top N
    matches.sort(key=lambda x: x[0], reverse=True)
    return [job for _, job in matches[:limit]]


def build_jobs_prompt_block(
    candidate_location: str,
    candidate_tech_stack: str,
    desired_positions: str,
    include_realtime: bool = True,
) -> str:
    """
    Build a text block with relevant openings: real-time (Remotive API) + static (fresher/startup/big tech).
    RAG: retrieval from both live API and curated list so all candidates (fresher, experienced, any position) get variety.
    """
    # Fetch real-time remote jobs (mix of startups and companies)
    realtime_jobs: List[JobOpening] = []
    if include_realtime:
        realtime_jobs = fetch_realtime_jobs_from_api(limit=10, category="software-dev")
    combined = realtime_jobs + JOBS
    jobs = get_matching_jobs(
        candidate_location, candidate_tech_stack, desired_positions, limit=10, jobs_list=combined
    )
    if not jobs:
        jobs = (realtime_jobs + JOBS)[:8]

    lines: List[str] = []
    lines.append("Current job openings (mix of real-time listings and curated roles for freshers, experienced, and startups):")
    for job in jobs:
        tech_summary = ", ".join(job.tech_tags) if job.tech_tags else "See description"
        source = " (Source: Remotive)" if job.id.startswith("REM-") else ""
        lines.append(
            f"- ID: {job.id} | Company: {job.company_name} | Title: {job.title} | Location: {job.location} | "
            f"Level: {job.seniority} | Type: {job.employment_type}{source}"
        )
        lines.append(f"  Tech: {tech_summary}")
        lines.append(f"  Summary: {job.summary}")
        lines.append(f"  Apply here: {job.apply_url}")

    return "\n".join(lines)

