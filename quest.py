#!/usr/bin/env python3
import json
import os
import subprocess
import sys
from typing import Dict
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from datetime import datetime

console = Console()
SAVE_FILE = "openskillquest.json"

SKILLS = [
    {
        "name": "tavily-web-search",
        "desc": "AI-optimized web search",
        "exp": 100,
        "rarity": "Common",
        "install_cmd": "npx clawhub@latest install tavily-web-search",
    },
    {
        "name": "self-improving-agent",
        "desc": "Captures learnings for agent improvement",
        "exp": 150,
        "rarity": "Rare",
        "install_cmd": "npx clawhub@latest install self-improving-agent",
    },
    {
        "name": "github",
        "desc": "Interact with GitHub",
        "exp": 80,
        "rarity": "Common",
        "install_cmd": "npx clawhub@latest install github",
    },
    {
        "name": "brave-search",
        "desc": "Web search via Brave API",
        "exp": 90,
        "rarity": "Common",
        "install_cmd": "npx clawhub@latest install brave-search",
    },
    {
        "name": "code-interpreter",
        "desc": "Execute and analyze Python code",
        "exp": 200,
        "rarity": "Epic",
        "install_cmd": "npx clawhub@latest install code-interpreter",
    },
    {
        "name": "memory-vectorstore",
        "desc": "Persistent vector memory for agents",
        "exp": 180,
        "rarity": "Rare",
        "install_cmd": "npx clawhub@latest install memory-vectorstore",
    },
    {
        "name": "slack-notify",
        "desc": "Send notifications to Slack",
        "exp": 70,
        "rarity": "Common",
        "install_cmd": "npx clawhub@latest install slack-notify",
    },
    {
        "name": "git-assistant",
        "desc": "AI-powered git operations",
        "exp": 120,
        "rarity": "Uncommon",
        "install_cmd": "npx clawhub@latest install git-assistant",
    },
]

RARITY_COLORS = {
    "Common": "white",
    "Uncommon": "green",
    "Rare": "cyan",
    "Epic": "magenta",
    "Legendary": "yellow",
}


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


def get_skill_by_name(name: str):
    for skill in SKILLS:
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
            skill = get_skill_by_name(skill_name)
            if skill:
                table.add_row(skill_name, str(skill["exp"]))
                total_build_exp += skill["exp"]

        console.print(table)
        console.print(f"\n[bold]Total Build EXP: {total_build_exp}[/bold]")


@cli.command()
def quests():
    save = load_save()
    installed = save.get("installed", [])

    table = Table(title="Available Quests", show_header=True)
    table.add_column("Skill", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("EXP", style="green")
    table.add_column("Rarity", style="yellow")
    table.add_column("Status", style="magenta")

    for skill in SKILLS:
        status = "✅ Installed" if skill["name"] in installed else "📜 Available"
        rarity_color = RARITY_COLORS.get(skill["rarity"], "white")
        table.add_row(
            skill["name"],
            skill["desc"],
            str(skill["exp"]),
            f"[{rarity_color}]{skill['rarity']}[/{rarity_color}]",
            status,
        )

    console.print(table)


@cli.command()
@click.argument("name")
def quest(name):
    save = load_save()
    save = check_daily(save)
    installed = save.get("installed", [])

    skill = get_skill_by_name(name)
    if not skill:
        console.print(f"[red]Skill '{name}' not found![/red]")
        console.print("[yellow]Available skills:[/yellow]")
        for s in SKILLS:
            console.print(f"  - {s['name']}")
        return

    if skill["name"] in installed:
        console.print(f"[yellow]You already have {name} installed![/yellow]")
        return

    console.print(f"\n[bold]Quest: Install {skill['name']}[/bold]")
    console.print(f"Description: {skill['desc']}")
    console.print(
        f"Rarity: [{RARITY_COLORS.get(skill['rarity'], 'white')}]{skill['rarity']}[/{RARITY_COLORS.get(skill['rarity'], 'white')}]"
    )
    console.print(f"EXP Reward: {skill['exp']}")

    if not Confirm.ask("\n🚀 Accept this quest and install?"):
        console.print("[yellow]Quest cancelled.[/yellow]")
        return

    console.print(f"\n[cyan]Running: {skill['install_cmd']}[/cyan]\n")

    try:
        result = subprocess.run(
            skill["install_cmd"].split(), capture_output=True, text=True, timeout=120
        )

        if result.returncode == 0:
            installed.append(skill["name"])
            save["installed"] = installed

            daily_limit = 3
            if save["daily_quests"] < daily_limit:
                save["daily_quests"] += 1
                daily_bonus = 20
                add_exp(save, skill["exp"] + daily_bonus)
                console.print(
                    f"\n[green]✅ Installed! +{skill['exp']} EXP (+{daily_bonus} daily bonus)[/green]"
                )
            else:
                add_exp(save, skill["exp"])
                console.print(f"\n[green]✅ Installed! +{skill['exp']} EXP[/green]")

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
def share():
    save = load_save()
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
