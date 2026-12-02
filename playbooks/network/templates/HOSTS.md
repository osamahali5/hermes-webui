# Network inventory & flow matrix

## Endpoints

| Host / Service | Zone        | Address     | Purpose            |
|----------------|-------------|-------------|--------------------|
| edge-lb        | public      | 10.0.0.10   | TLS termination    |
| app-1          | private     | 10.0.10.11  | application        |
| db-primary     | data        | 10.0.20.5   | database           |
| bastion        | management  | 10.0.30.2   | admin access       |

## CIDR plan

| Subnet         | CIDR          | Zone       | Notes            |
|----------------|---------------|------------|------------------|
| public-a       | 10.0.0.0/24   | public     | load balancers   |
| private-a      | 10.0.10.0/24  | private    | app tier         |
| data-a         | 10.0.20.0/24  | data       | databases        |
| management-a   | 10.0.30.0/24  | management | bastion, admin   |

## Flow matrix (default deny)

| From        | To         | Port   | Allowed | Reason                     |
|-------------|------------|--------|---------|----------------------------|
| public      | private    | 443    | yes     | ingress via LB             |
| private     | data       | 5432   | yes     | app → db                   |
| management  | any        | 22     | yes     | admin, MFA + audit         |
| private     | public     | any    | no      | egress via NAT only        |
| data        | any        | any    | no      | no egress from data tier   |
