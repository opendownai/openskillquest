#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import time
import requests
from typing import Dict, List, Optional
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from datetime import datetime

console = Console()
SAVE_FILE = "openskillquest.json"
CACHE_FILE = "quests_cache.json"
CACHE_TTL = 3600
API_URL = "https://opendown.ai/api/top-skills"

FALLBACK_SKILLS = [
    {
        "name": "tavily-web-search",
        "desc": "AI-optimized web search",
        "downloads": 71800,
        "stars": 320,
        "install_cmd": "npx clawhub@latest install tavily-web-search",
        "category": "Search",
    },
    {
        "name": "self-improving-agent",
        "desc": "Captures learnings for agent improvement",
        "downloads": 81100,
        "stars": 958,
        "install_cmd": "npx clawhub@latest install self-improving-agent",
        "category": "Productivity",
    },
    {
        "name": "github",
        "desc": "Interact with GitHub",
        "downloads": 58800,
        "stars": 198,
        "install_cmd": "npx clawhub@latest install github",
        "category": "Developer",
    },
    {
        "name": "ontology",
        "desc": "Typed knowledge graph for structured agent memory",
        "downloads": 91200,
        "stars": 224,
        "install_cmd": "npx clawhub@latest install ontology",
        "category": "AI/ML",
    },
    {
        "name": "gog",
        "desc": "Google Workspace CLI for Gmail, Calendar, Drive",
        "downloads": 75500,
        "stars": 593,
        "install_cmd": "npx clawhub@latest install gog",
        "category": "Productivity",
    },
    {
        "name": "find-skills",
        "desc": "Discover and install agent skills",
        "downloads": 66600,
        "stars": 283,
        "install_cmd": "npx clawhub@latest install find-skills",
        "category": "Developer",
    },
    {
        "name": "summarize",
        "desc": "Summarize URLs or files",
        "downloads": 62800,
        "stars": 295,
        "install_cmd": "npx clawhub@latest install summarize",
        "category": "Utility",
    },
    {
        "name": "agent-browser",
        "desc": "Headless browser automation CLI",
        "downloads": 58600,
        "stars": 304,
        "install_cmd": "npx clawhub@latest install agent-browser",
        "category": "Automation",
    },
]

RARITY_COLORS = {
    "Common": "white",
    "Uncommon": "green",
    "Rare": "cyan",
    "Epic": "magenta",
    "Legendary": "yellow",
}


def calc_exp(downloads: int, stars: int) -> int:
    return max(10, downloads // 1000 + stars // 100)


def calc_rarity(downloads: int, stars: int) -> str:
    score = downloads // 1000 + stars // 50
    if score >= 500:
        return "Legendary"
    elif score >= 200:
        return "Epic"
    elif score >= 100:
        return "Rare"
    elif score >= 50:
        return "Uncommon"
    return "Common"


def load_save():
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE) as f:
            return json.load(f)
    return {
        "level": 1,
        "exp": 0,
        "max_exp": 500,
        "installed": [],
        "daily_quests": 0,
        "last_daily": "",
        "achievements": [],
    }


def save_game(save):
    with open(SAVE_FILE, "w") as f:
        json.dump(save, f, indent=2)


def check_daily(save):
    today = datetime.now().strftime("%Y-%m-%d")
    if save.get("last_daily") != today:
        save["daily_quests"] = 0
        save["last_daily"] = today
    return save


def add_exp(save, exp):
    save["exp"] += exp
    while save["exp"] >= save["max_exp"]:
        save["exp"] -= save["max_exp"]
        save["level"] += 1
        save["max_exp"] = int(save["max_exp"] * 1.5)
        console.print(
            f"\n[bold green]🎉 LEVEL UP! You are now level {save['level']}![/bold green]\n"
        )


def get_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE) as f:
                data = json.load(f)
            if time.time() - data.get("timestamp", 0) < CACHE_TTL:
                return data.get("skills", [])
        except:
            pass
    return None


def save_cache(skills):
    with open(CACHE_FILE, "w") as f:
        json.dump({"timestamp": time.time(), "skills": skills}, f, indent=2)


def fetch_skills() -> List[Dict]:
    cache = get_cache()
    if cache:
        return cache

    try:
        console.print("[dim]Fetching latest skills from opendown.ai...[/dim]")
        resp = requests.get(API_URL, timeout=10)
        resp.raise_for_status()
        skills = resp.json()
        skills = [
            s
            for s in skills
            if s.get("slug") and not s.get("slug", "").startswith("__")
        ]
        save_cache(skills)
        console.print(f"[green]✓ Loaded {len(skills)} skills from API[/green]")
        return skills
    except Exception as e:
        console.print(f"[yellow]⚠ API fetch failed: {e}[/yellow]")
        console.print("[yellow]Using cached/fallback data[/yellow]")
        return FALLBACK_SKILLS


def get_skill_by_name(name: str, skills: List[Dict]) -> Optional[Dict]:
    for skill in skills:
        if skill.get("name") == name or skill.get("slug") == name:
            return skill
    for skill in FALLBACK_SKILLS:
        if skill["name"] == name:
            return skill
    return None


@click.group()
def cli():
    pass


@cli.command()
def status():
    save = load_save()
    save = check_daily(save)
    skills = fetch_skills()

    level = save["level"]
    exp = save["exp"]
    max_exp = save["max_exp"]
    installed = save.get("installed", [])

    console.print(
        Panel.fit(
            f"[bold]Level {level}[/bold]\n"
            f"EXP: {exp}/{max_exp}\n"
            f"Daily Quests Completed: {save['daily_quests']}/3\n"
            f"Skills Installed: {len(installed)}",
            title="🗡️ OpenSkillQuest Status",
            border_style="blue",
        )
    )

    if installed:
        table = Table(title="Your Build", show_header=True)
        table.add_column("Skill", style="cyan")
        table.add_column("EXP", style="green")

        total_build_exp = 0
        for skill_name in installed:
            skill = get_skill_by_name(skill_name, skills)
            if skill:
                exp_val = calc_exp(skill.get("downloads", 0), skill.get("stars", 0))
                table.add_row(skill_name, str(exp_val))
                total_build_exp += exp_val

        console.print(table)
        console.print(f"\n[bold]Total Build EXP: {total_build_exp}[/bold]")


@cli.command()
def quests():
    skills = fetch_skills()
    save = load_save()
    installed = save.get("installed", [])

    table = Table(title="Available Quests (from opendown.ai)", show_header=True)
    table.add_column("Skill", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("EXP", style="green")
    table.add_column("Rarity", style="yellow")
    table.add_column("Status", style="magenta")

    for skill in skills:
        status = (
            "✅ Installed"
            if skill.get("name") in installed or skill.get("slug") in installed
            else "📜 Available"
        )
        downloads = skill.get("downloads", 0)
        stars = skill.get("stars", 0)
        exp_val = calc_exp(downloads, stars)
        rarity = calc_rarity(downloads, stars)
        rarity_color = RARITY_COLORS.get(rarity, "white")

        table.add_row(
            skill.get("name") or skill.get("slug", "unknown"),
            skill.get("desc", "")[:40],
            str(exp_val),
            f"[{rarity_color}]{rarity}[/{rarity_color}]",
            status,
        )

    console.print(table)


@cli.command()
@click.argument("name")
def quest(name):
    skills = fetch_skills()
    save = load_save()
    save = check_daily(save)
    installed = save.get("installed", [])

    skill = get_skill_by_name(name, skills)
    if not skill:
        console.print(f"[red]Skill '{name}' not found![/red]")
        console.print("[yellow]Available skills:[/yellow]")
        for s in skills[:10]:
            console.print(f"  - {s.get('name') or s.get('slug')}")
        return

    skill_name = skill.get("name") or skill.get("slug")
    if skill_name in installed:
        console.print(f"[yellow]You already have {skill_name} installed![/yellow]")
        return

    downloads = skill.get("downloads", 0)
    stars = skill.get("stars", 0)
    exp_val = calc_exp(downloads, stars)
    rarity = calc_rarity(downloads, stars)
    install_cmd = skill.get("install_cmd", f"npx clawhub@latest install {skill_name}")
    desc = skill.get("desc", "")

    console.print(f"\n[bold]Quest: Install {skill_name}[/bold]")
    console.print(f"Description: {desc}")
    console.print(
        f"Rarity: [{RARITY_COLORS.get(rarity, 'white')}]{rarity}[/{RARITY_COLORS.get(rarity, 'white')}]"
    )
    console.print(f"Downloads: {downloads:,} | Stars: {stars}")
    console.print(f"EXP Reward: {exp_val}")

    if not Confirm.ask("\n🚀 Accept this quest and install?"):
        console.print("[yellow]Quest cancelled.[/yellow]")
        return

    console.print(f"\n[cyan]Running: {install_cmd}[/cyan]\n")

    try:
        result = subprocess.run(
            install_cmd.split(), capture_output=True, text=True, timeout=120
        )

        if result.returncode == 0:
            installed.append(skill_name)
            save["installed"] = installed

            daily_limit = 3
            if save["daily_quests"] < daily_limit:
                save["daily_quests"] += 1
                daily_bonus = 20
                add_exp(save, exp_val + daily_bonus)
                console.print(
                    f"\n[green]✅ Installed! +{exp_val} EXP (+{daily_bonus} daily bonus)[/green]"
                )
            else:
                add_exp(save, exp_val)
                console.print(f"\n[green]✅ Installed! +{exp_val} EXP[/green]")

            save_game(save)
            console.print(f"\n[bold cyan]🎉 Quest Complete![/bold cyan]")
        else:
            console.print(f"[red]Installation failed![/red]")
            console.print(result.stderr)
    except subprocess.TimeoutExpired:
        console.print("[red]Installation timed out![/red]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@cli.command()
def refresh():
    if os.path.exists(CACHE_FILE):
        os.remove(CACHE_FILE)
    console.print(
        "[green]Cache cleared. Next quests command will fetch fresh data.[/green]"
    )
    skills = fetch_skills()
    console.print(f"[green]Loaded {len(skills)} skills from API[/green]")


@cli.command()
def share():
    save = load_save()
    skills = fetch_skills()
    installed = save.get("installed", [])

    if not installed:
        console.print("[yellow]You haven't installed any skills yet![/yellow]")
        console.print(
            "[yellow]Use 'python quest.py quests' to see available quests.[/yellow]"
        )
        return

    build_str = " | ".join(installed)
    share_text = f"""
🎮 My OpenSkillQuest Build
━━━━━━━━━━━━━━━━━━━━━━━━━
Level {save["level"]} | Total EXP: {save["exp"]}/{save["max_exp"]}
Skills: {build_str}
━━━━━━━━━━━━━━━━━━━━━━━━━
#OpenSkillQuest #ClawHub #RPG
    """.strip()

    console.print(
        Panel.fit(share_text, title="📤 Share Your Build", border_style="green")
    )

    console.print("\n[cyan]Copy the text above to share on Discord![/cyan]")
    console.print(
        "[dim]To paste on Discord: Ctrl+V (Cmd+V on Mac) in any text channel[/dim]"
    )


if __name__ == "__main__":
    cli()
