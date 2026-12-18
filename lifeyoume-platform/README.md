# LifeYouMe Platform

AI English 已接入产品目录。管理员在 `/admin/#heat` 查看匿名浏览器访问、课程开始与完成统计；
数据存储于独立 `english-usage.db`，不保存 IP、录音或输入文本，也不代表跨设备真实人数。
实现与运行边界见 [平台服务记录](../deployments/services/lifeyoume-platform.md)。

产品类型：共享平台服务
运行形态：macOS/Linux 本地服务、systemd、Nginx
维护边界：只负责产品注册、门户、运营和共享服务边界，不直接导入产品业务代码。

Shared control plane for independently deployed products under `lifeyoume.icu`.

## Service boundaries

| Host | Role | Local port |
|---|---|---:|
| `lifeyoume.icu` | Product portal | 8800 |
| `ops.lifeyoume.icu` | Protected operations console | 8801 |
| `auth.lifeyoume.icu` | Identity service boundary | 8802 |
| `billing.lifeyoume.icu` | Billing service boundary | 8803 |
| `audit.lifeyoume.icu` | Independent audit product | 8787 |
| `lifeyoume.icu/video/` | FRAME/60 / 智助乖乖 | 4321 |
| `lifeyoume.icu/vault/` | Personal Privacy Vault | Nginx static |
| `lifeyoume.icu/resume/` | ResumeForge | Nginx static |

The platform never imports product code or reads product databases. Products
join through `config/products.json`, private health endpoints, and future
versioned event APIs.

## Public portal

The portal now provides:

- `/` - editorial product showroom with real product imagery and selected products;
- `/products` - searchable, category-filtered catalog;
- `/products/<id>` - standardized product detail pages;
- `/admin/` - protected account and product access-policy administration;
- `/api/v1/products` - public Catalog Schema v2 response without private health URLs;
- an operations-only view that also includes internal platform components.

The public catalog currently contains 15 products and lab projects across AI
creation, learning, AI engineering, privacy tools, and enterprise services.
Internal components remain registered for operations but are excluded from the
public portal.

## 统一身份与 SSO

`auth.lifeyoume.icu` is the only end-user credential authority:

- browser products share a revocable HttpOnly session across LifeYouMe subdomains;
- Electron, Tauri, PWA, mini-program, and native clients use device authorization;
- products receive a stable LifeYouMe user ID and keep business data in their own stores;
- product-specific administrator credentials remain operator-only accounts.

The identity database is stored at `/var/lib/lifeyoume-platform/auth.db`, outside
release directories. See [docs/SSO.md](docs/SSO.md) for endpoints, storage rules,
gateway behavior, and client integration.

## Management backend

`https://lifeyoume.icu/admin/` uses the existing platform operator credential
from `OPS_ADMIN_USER` and `OPS_ADMIN_PASSWORD_HASH`. It provides:

- a fixed-viewport control-plane shell with separate overview, account, product
  policy, and audit views instead of one continuously scrolling page;
- end-user account enable and disable actions;
- administrator password reset with immediate session and device-token revocation;
- per-product login-required switches that take effect without an Nginx reload;
- click-based catalog ranking with a seven-day heat window, configurable
  tie rotation, per-product promotion priority, and unavailable products kept last;
- an administrator heat dashboard with 24-hour, seven-day, and lifetime clicks;
- an audit trail for account and product-policy changes;
- in-view search, pagination, and responsive mobile record layouts for long data
  sets.

Product access checks are performed by `GET /api/v1/access/check`. Nginx sends
the registered product ID to this endpoint. A disabled login requirement allows
anonymous entry; an enabled requirement returns `401` until the shared SSO
session is valid.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for boundaries, onboarding,
security rules, failure isolation, and compatibility behavior.

## Local verification

```bash
python3 -m unittest discover -s tests
bash -n deploy/*.sh
```

Run one service:

```bash
SERVICE_ROLE=portal python3 platform/app.py
```

The operations role additionally requires `SESSION_SECRET` and
`OPS_ADMIN_PASSWORD_HASH`.

## Production deployment

```bash
./deploy/push-server.sh
```

`install-server.sh` generates the first operations password on the server at:

```text
/root/lifeyoume-ops-initial-password.txt
```

Certificate issuance and proxy activation are separate steps so the existing
production site remains available until every new platform service is healthy.

## Product registration contract

Catalog Schema v2 declares:

- stable product ID;
- name, tagline, summary, audience, category and platforms;
- lifecycle, availability, visibility and featured placement;
- capability list, CTA copy, accent and optional real product visual;
- optional public HTTPS URL;
- optional private loopback health URL.

Only `live` products with a private health URL are actively checked. Static
products can be marked live without a fabricated health endpoint. Products
without a public URL receive a truthful unavailable action instead of a fake
online link.

## Production routing

`lifeyoume.icu` proxies the portal to `127.0.0.1:8800`.
`audit.lifeyoume.icu` remains isolated on `127.0.0.1:8787`, while historical
audit paths on the root domain continue to proxy to the audit service.
`/video/`, `/vault/`, and `/resume/` preserve their independent production routes.
ResumeForge is registered as `resume-forge`, participates in the career-growth
collection, and consumes optional SSO identity without storing resume content in
the platform database. Billing remains capability-reserved until
`checkout_enabled` is true.
