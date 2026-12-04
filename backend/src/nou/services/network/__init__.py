"""Network domain services: routers, enrollment, commands and tunnels.

The router agent talks to this package through :mod:`nou.services.network.agent_protocol`;
everything else here exists to keep the command log honest.

Specification: Chapter 7 and Chapter 12.
"""

from __future__ import annotations

from nou.services.network import agent_protocol, tunnel
from nou.services.network.command_queue import (
    acknowledge as acknowledge_command,
)
from nou.services.network.command_queue import (
    as_agent_commands,
)
from nou.services.network.command_queue import (
    for_router as commands_for_router,
)
from nou.services.network.command_queue import (
    get as get_command,
)
from nou.services.network.command_queue import (
    queue as queue_command,
)
from nou.services.network.dispatcher import dispatch_one
from nou.services.network.dispatcher import run as dispatch_commands
from nou.services.network.enrollment import issue_token, redeem
from nou.services.network.enrollment import pending as pending_tokens
from nou.services.network.expiry_scanner import counts as command_counts
from nou.services.network.expiry_scanner import scan as expire_commands
from nou.services.network.retry_scheduler import requeue as requeue_commands
from nou.services.network.router_registry import (
    get as get_router,
)
from nou.services.network.router_registry import (
    health_history,
    heartbeat,
    list_routers,
    mark_stale_offline,
)
from nou.services.network.router_registry import (
    register as register_router,
)
from nou.services.network.router_registry import (
    set_status as set_router_status,
)
from nou.services.network.site_zone import (
    assign_router,
    coverage,
    create_site,
    create_zone,
    list_sites,
    list_zones,
)
from nou.services.network.walled_garden import (
    add as add_walled_host,
)
from nou.services.network.walled_garden import (
    as_agent_payload as walled_garden_payload,
)
from nou.services.network.walled_garden import (
    list_entries as list_walled_garden,
)
from nou.services.network.walled_garden import (
    remove as remove_walled_host,
)
from nou.services.network.walled_garden import (
    replace as replace_walled_garden,
)

__all__ = [
    "acknowledge_command",
    "add_walled_host",
    "agent_protocol",
    "as_agent_commands",
    "assign_router",
    "command_counts",
    "commands_for_router",
    "coverage",
    "create_site",
    "create_zone",
    "dispatch_commands",
    "dispatch_one",
    "expire_commands",
    "get_command",
    "get_router",
    "health_history",
    "heartbeat",
    "issue_token",
    "list_routers",
    "list_sites",
    "list_walled_garden",
    "list_zones",
    "mark_stale_offline",
    "pending_tokens",
    "queue_command",
    "redeem",
    "register_router",
    "remove_walled_host",
    "replace_walled_garden",
    "requeue_commands",
    "set_router_status",
    "tunnel",
    "walled_garden_payload",
]
