"""Issue management commands."""

import json

import click

from tissue.cli.completion import complete_issue_ids, complete_labels, complete_milestones
from tissue.models.issue import Comment, Issue
from tissue.storage.config import ConfigStorage
from tissue.storage.issue import IssueStorage
from tissue.storage.template import TemplateStorage
from tissue.utils.display import console, create_issues_table, display_issue_detail
from tissue.utils.editor import open_editor


def complete_template_names(
    ctx: click.Context, param: click.Parameter, incomplete: str
) -> list[click.shell_completion.CompletionItem]:
    """Shell completion for template names."""
    try:
        storage = TemplateStorage()
        names = storage.list_names()
        return [
            click.shell_completion.CompletionItem(name)
            for name in names
            if name.startswith(incomplete)
        ]
    except FileNotFoundError:
        return []


def _validate_labels(labels: tuple[str, ...]) -> None:
    """Validate that labels exist.

    Args:
        labels: Tuple of label names to validate

    Raises:
        click.Abort: If any labels don't exist
    """
    if not labels:
        return

    from tissue.storage.label import LabelStorage

    label_storage = LabelStorage()
    existing_labels = {lbl.name for lbl in label_storage.load_all()}
    invalid_labels = [lbl for lbl in labels if lbl not in existing_labels]

    if invalid_labels:
        console.print(f"[red]Error:[/red] Labels not found: {', '.join(invalid_labels)}")
        console.print("[dim]Create labels first with 'tissue label create'[/dim]")
        raise click.Abort()


def _validate_milestone(milestone: str | None) -> None:
    """Validate that a milestone exists.

    Args:
        milestone: Milestone name to validate (empty string is allowed for clearing)

    Raises:
        click.Abort: If milestone doesn't exist
    """
    if not milestone or milestone == "":
        return

    from tissue.storage.milestone import MilestoneStorage

    milestone_storage = MilestoneStorage()
    if not milestone_storage.exists(milestone):
        console.print(f"[red]Error:[/red] Milestone '{milestone}' not found")
        console.print("[dim]Create milestone first with 'tissue milestone create'[/dim]")
        raise click.Abort()


@click.group(name="issue")
def issue_group() -> None:
    """Manage issues."""
    pass


@issue_group.command(name="create")
@click.option("--title", help="Issue title")
@click.option("--body", help="Issue body")
@click.option("--label", multiple=True, shell_complete=complete_labels, help="Add label")
@click.option("--milestone", shell_complete=complete_milestones, help="Set milestone")
@click.option("--assignee", multiple=True, help="Add assignee")
@click.option("--template", "-t", shell_complete=complete_template_names, help="Use template")
def create(
    title: str | None,
    body: str | None,
    label: tuple[str],
    milestone: str | None,
    assignee: tuple[str],
    template: str | None,
) -> None:
    """Create a new issue."""
    config_storage = ConfigStorage()
    config = config_storage.load()

    # Load template if specified
    template_obj = None
    if template:
        template_storage = TemplateStorage()
        template_obj = template_storage.load(template)
        if not template_obj:
            console.print(f"[red]Error:[/red] Template '{template}' not found")
            console.print("[dim]List templates with 'tissue template list'[/dim]")
            raise click.Abort()

    # Merge template values with user-provided values
    # User-provided values take precedence
    final_labels: list[str] = list(label)
    final_assignees: list[str] = list(assignee)

    if template_obj:
        # Labels: combine template labels with user-provided labels
        for lbl in template_obj.labels:
            if lbl not in final_labels:
                final_labels.insert(0, lbl)

        # Assignees: combine template assignees with user-provided assignees
        for asg in template_obj.assignees:
            if asg not in final_assignees:
                final_assignees.insert(0, asg)

        # Milestone: user-provided takes precedence
        if milestone is None and template_obj.milestone:
            milestone = template_obj.milestone

    # Validate inputs
    _validate_labels(tuple(final_labels))
    _validate_milestone(milestone)

    # Get title - prompt if not provided
    if title is None:
        prefix = template_obj.title_prefix if template_obj else ""
        title = click.prompt("Issue title", default=prefix if prefix else None)
        if not title:
            console.print("[red]Error:[/red] Title is required")
            raise click.Abort()

    # Apply title prefix if using template
    if template_obj and template_obj.title_prefix and not title.startswith(template_obj.title_prefix):
        title = template_obj.title_prefix + title

    # Get body from editor if not provided
    if body is None:
        initial_content = template_obj.body if template_obj else "# Issue description\n\n"
        body = open_editor(initial_content=initial_content, extension=".md")
        if body is None:
            console.print("[yellow]No description provided[/yellow]")
            body = ""

    # Generate hash-based ID
    issue_id = Issue.generate_id(title=title, author=config.author, body=body)

    # Create issue
    issue = Issue(
        id=issue_id,
        title=title,
        body=body,
        author=config.author,
        labels=final_labels,
        milestone=milestone,
        assignees=final_assignees,
    )

    # Save issue (no need to update config anymore)
    issue_storage = IssueStorage()
    issue_storage.save(issue)

    # Import for display
    from tissue.utils.hash import short_hash

    console.print(f"[green]✓[/green] Created issue #{short_hash(issue.id)}: {issue.title}")


@issue_group.command(name="list")
@click.option(
    "--status",
    type=click.Choice(["open", "closed", "all"]),
    default="open",
    help="Filter by status",
)
@click.option("--label", multiple=True, shell_complete=complete_labels, help="Filter by label")
@click.option("--milestone", shell_complete=complete_milestones, help="Filter by milestone")
@click.option("--assignee", help="Filter by assignee")
@click.option("--blocked", is_flag=True, help="Show only blocked issues")
@click.option("--unblocked", is_flag=True, help="Show only unblocked issues")
@click.option(
    "--sort", type=click.Choice(["id", "created", "updated"]), default="id", help="Sort order"
)
@click.option("--reverse", is_flag=True, help="Reverse sort order")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def list_cmd(
    status: str,
    label: tuple[str],
    milestone: str | None,
    assignee: str | None,
    blocked: bool,
    unblocked: bool,
    sort: str,
    reverse: bool,
    output_json: bool,
) -> None:
    """List issues."""
    issue_storage = IssueStorage()

    # Determine blocked filter
    blocked_filter: bool | None = None
    if blocked:
        blocked_filter = True
    elif unblocked:
        blocked_filter = False

    # Filter issues
    filter_status = None if status == "all" else status
    issues = issue_storage.filter_issues(
        status=filter_status,
        labels=list(label) if label else None,
        milestone=milestone,
        assignee=assignee,
        blocked=blocked_filter,
    )

    # Sort issues
    issues = issue_storage.sort_issues(issues, sort_by=sort, reverse=reverse)

    if not issues:
        if output_json:
            print("[]")
        else:
            console.print("[dim]No issues found[/dim]")
        return

    if output_json:
        # Output as JSON array
        issues_data = [issue.model_dump(mode="json") for issue in issues]
        print(json.dumps(issues_data, indent=2, default=str))
    else:
        # Display table
        table = create_issues_table(issues)
        console.print(table)
        console.print(f"\n[dim]Total: {len(issues)} issue(s)[/dim]")


@issue_group.command(name="view")
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def view(issue_id: str, output_json: bool) -> None:
    """View an issue (accepts short or full hash)."""
    issue_storage = IssueStorage()

    issue = issue_storage.load(issue_id)
    if not issue:
        console.print(f"[red]Error:[/red] Issue #{issue_id} not found")
        raise click.Abort()

    if output_json:
        print(json.dumps(issue.model_dump(mode="json"), indent=2, default=str))
    else:
        # Fetch blocking/blocked issues for display
        blocking_issues = issue_storage.get_blocking_issues(issue.id)
        blocked_issues = issue_storage.get_blocked_issues(issue.id)
        display_issue_detail(
            issue, blocking_issues=blocking_issues, blocked_issues=blocked_issues
        )


@issue_group.command(name="show", hidden=True)
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
@click.pass_context
def show(ctx: click.Context, issue_id: str, output_json: bool) -> None:
    """Alias for 'view' command."""
    ctx.invoke(view, issue_id=issue_id, output_json=output_json)


def _apply_issue_updates(
    issue: Issue,
    title: str | None,
    body: str | None,
    add_label: tuple[str],
    remove_label: tuple[str],
    milestone: str | None,
    add_assignee: tuple[str],
    remove_assignee: tuple[str],
) -> None:
    """Apply updates to an issue.

    Args:
        issue: Issue to update
        title: New title (if provided)
        body: New body (if provided)
        add_label: Labels to add
        remove_label: Labels to remove
        milestone: New milestone (if provided, empty string clears it)
        add_assignee: Assignees to add
        remove_assignee: Assignees to remove
    """
    if title:
        issue.title = title

    if body is not None:
        issue.body = body

    for label in add_label:
        issue.add_label(label)

    for label in remove_label:
        issue.remove_label(label)

    if milestone is not None:
        issue.milestone = milestone if milestone else None

    for assignee in add_assignee:
        issue.add_assignee(assignee)

    for assignee in remove_assignee:
        issue.remove_assignee(assignee)


@issue_group.command(name="edit")
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--title", help="Update title")
@click.option("--body", help="Update body")
@click.option("--add-label", multiple=True, shell_complete=complete_labels, help="Add label")
@click.option("--remove-label", multiple=True, shell_complete=complete_labels, help="Remove label")
@click.option("--milestone", shell_complete=complete_milestones, help="Set milestone (use empty string to clear)")
@click.option("--add-assignee", multiple=True, help="Add assignee")
@click.option("--remove-assignee", multiple=True, help="Remove assignee")
@click.option("--blocked-by", multiple=True, shell_complete=complete_issue_ids, help="Add blocking issue")
@click.option("--blocks", multiple=True, shell_complete=complete_issue_ids, help="Add issue that this blocks")
@click.option("--remove-blocked-by", multiple=True, shell_complete=complete_issue_ids, help="Remove blocking issue")
@click.option("--remove-blocks", multiple=True, shell_complete=complete_issue_ids, help="Remove blocked issue")
def edit(
    issue_id: str,
    title: str | None,
    body: str | None,
    add_label: tuple[str],
    remove_label: tuple[str],
    milestone: str | None,
    add_assignee: tuple[str],
    remove_assignee: tuple[str],
    blocked_by: tuple[str, ...],
    blocks: tuple[str, ...],
    remove_blocked_by: tuple[str, ...],
    remove_blocks: tuple[str, ...],
) -> None:
    """Edit an issue (accepts short or full hash)."""
    issue_storage = IssueStorage()

    issue = issue_storage.load(issue_id)
    if not issue:
        console.print(f"[red]Error:[/red] Issue #{issue_id} not found")
        raise click.Abort()

    # Validate inputs
    _validate_labels(add_label)
    _validate_milestone(milestone)

    # Apply updates
    _apply_issue_updates(
        issue, title, body, add_label, remove_label, milestone, add_assignee, remove_assignee
    )

    # Save basic changes first
    issue_storage.save(issue)

    from tissue.utils.hash import short_hash

    # Handle dependency additions
    for blocker_id in blocked_by:
        success, msg = issue_storage.add_dependency(issue.id, blocker_id)
        if not success:
            console.print(f"[yellow]Warning:[/yellow] {msg}")
        else:
            console.print(f"[dim]Added blocker #{short_hash(blocker_id)}[/dim]")

    for blocked_id in blocks:
        success, msg = issue_storage.add_dependency(blocked_id, issue.id)
        if not success:
            console.print(f"[yellow]Warning:[/yellow] {msg}")
        else:
            console.print(f"[dim]Now blocking #{short_hash(blocked_id)}[/dim]")

    # Handle dependency removals
    for blocker_id in remove_blocked_by:
        success, msg = issue_storage.remove_dependency(issue.id, blocker_id)
        if not success:
            console.print(f"[yellow]Warning:[/yellow] {msg}")
        else:
            console.print(f"[dim]Removed blocker #{short_hash(blocker_id)}[/dim]")

    for blocked_id in remove_blocks:
        success, msg = issue_storage.remove_dependency(blocked_id, issue.id)
        if not success:
            console.print(f"[yellow]Warning:[/yellow] {msg}")
        else:
            console.print(f"[dim]No longer blocking #{short_hash(blocked_id)}[/dim]")

    console.print(f"[green]✓[/green] Updated issue #{short_hash(issue.id)}")


@issue_group.command(name="close")
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--comment", help="Add closing comment")
@click.option("--force", "-f", is_flag=True, help="Close even if this issue blocks other open issues")
def close(issue_id: str, comment: str | None, force: bool) -> None:
    """Close an issue (accepts short or full hash)."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    issue_storage = IssueStorage()

    issue = issue_storage.load(issue_id)
    if not issue:
        console.print(f"[red]Error:[/red] Issue #{issue_id} not found")
        raise click.Abort()

    from tissue.utils.hash import short_hash

    if issue.status == "closed":
        console.print(f"[yellow]Warning:[/yellow] Issue #{short_hash(issue.id)} is already closed")
        return

    # Check if this issue blocks other open issues
    open_blocked = issue_storage.get_open_blocked(issue.id)
    if open_blocked and not force:
        console.print(
            f"[yellow]Warning:[/yellow] Issue #{short_hash(issue.id)} blocks "
            f"{len(open_blocked)} open issue(s):"
        )
        for blocked in open_blocked:
            console.print(f"  • #{short_hash(blocked.id)}: {blocked.title}")
        console.print("\n[dim]Use --force to close anyway[/dim]")
        raise click.Abort()

    # Add comment if provided
    if comment:
        comment_id = Comment.generate_id(author=config.author, body=comment)
        new_comment = Comment(
            id=comment_id,
            author=config.author,
            body=comment,
        )
        issue.add_comment(new_comment)

    issue.close()
    issue_storage.save(issue)
    console.print(f"[green]✓[/green] Closed issue #{short_hash(issue.id)}")
    if open_blocked:
        console.print(f"[dim]Note: {len(open_blocked)} issue(s) were blocked by this issue[/dim]")


@issue_group.command(name="reopen")
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
def reopen(issue_id: str) -> None:
    """Reopen a closed issue (accepts short or full hash)."""
    issue_storage = IssueStorage()

    issue = issue_storage.load(issue_id)
    if not issue:
        console.print(f"[red]Error:[/red] Issue #{issue_id} not found")
        raise click.Abort()

    from tissue.utils.hash import short_hash

    if issue.status == "open":
        console.print(f"[yellow]Warning:[/yellow] Issue #{short_hash(issue.id)} is already open")
        return

    issue.reopen()
    issue_storage.save(issue)
    console.print(f"[green]✓[/green] Reopened issue #{short_hash(issue.id)}")


@issue_group.command(name="comment")
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--body", help="Comment text")
def add_comment(issue_id: str, body: str | None) -> None:
    """Add a comment to an issue (accepts short or full hash)."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    issue_storage = IssueStorage()

    issue = issue_storage.load(issue_id)
    if not issue:
        console.print(f"[red]Error:[/red] Issue #{issue_id} not found")
        raise click.Abort()

    # Get comment body from editor if not provided
    if body is None:
        body = open_editor(initial_content="# Add comment\n\n", extension=".md")
        if body is None:
            console.print("[yellow]No comment provided[/yellow]")
            return

    # Create and add comment
    comment_id = Comment.generate_id(author=config.author, body=body)
    comment = Comment(
        id=comment_id,
        author=config.author,
        body=body,
    )
    issue.add_comment(comment)

    # Save
    issue_storage.save(issue)

    from tissue.utils.hash import short_hash
    console.print(f"[green]✓[/green] Added comment to issue #{short_hash(issue.id)}")
