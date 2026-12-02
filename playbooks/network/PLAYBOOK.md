---
title: Network
tags: [network, topology, dns, firewall]
---

# Network Playbook

Design, document, and secure a network — from a single VPC to a multi-region
overlay. Diagrams and a zero-trust access model are part of the deliverable, not
an afterthought.

## Design steps

1. **Inventory endpoints.** Every host, service, and client. Group by trust
   level (public, private, data, management).
2. **Carve subnets by trust, not by convenience.** Different trust levels never
   share a broadcast domain.
3. **Plan address space.** Leave room to grow; document the CIDR plan so nobody
   re-invents it.
4. **Define flows, then rules.** Write down which zone talks to which, on which
   port, before writing a single firewall rule.
5. **DNS is part of the design.** Internal vs external resolution, TTLs, and
   who owns each zone.
6. **Draw it.** A topology diagram (see `templates/topology.excalidraw.json`).

## Zero-trust access

- **No implicit trust from the network.** Being on the LAN grants nothing.
- **Identity-based access.** Access is a function of who you are and the device
  posture — not which subnet you're on.
- **Default deny.** Every rule is an explicit allow; everything else is dropped
  and logged.
- **Encrypt in transit.** TLS between services; an overlay (WireGuard) for
  host-to-host.
- **Least privilege.** A service reaches only what it needs, nothing more.

## Documentation

- **Network diagram** — zones, subnets, flows, ingress/egress points.
- **CIDR plan** — every subnet, its purpose, its size.
- **Flow matrix** — source zone → dest zone → port → allowed/denied.
- **DNS zone map** — records, owners, TTLs.

## Definition of done

- [ ] Topology diagram committed alongside the config
- [ ] CIDR plan documented and non-overlapping
- [ ] Default-deny confirmed; every allow rule has a stated reason
- [ ] DNS records documented with owners
- [ ] Management plane isolated from data plane
- [ ] No overlapping subnets across environments

## Templates

- `templates/topology.excalidraw.json` — a starter topology diagram.
- `templates/HOSTS.md` — the endpoint + flow inventory.
