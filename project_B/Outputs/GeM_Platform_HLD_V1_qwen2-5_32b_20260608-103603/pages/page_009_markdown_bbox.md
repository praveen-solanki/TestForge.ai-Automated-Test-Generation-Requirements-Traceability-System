## Page 9

Azure AD recognizes the enterprise SSO session and issues ID Token (identity) and Access Token (role claims, use-case entitlements such as SmartTranslate\_User, BasicChatbot\_Admin). If expired, redirects to corporate login.



### Token Decode & API Request

MSAL.js decodes JWT, extracts roles[]. SPA calls GET /api/usecases?roles=...&env=Prod through Browser \(\rightarrow\) Front Door (WAF) \(\rightarrow\) APIM (JWT validation, rate limiting) \(\rightarrow\) App Service.



### Catalog Query & Cache Hydration

Backend queries UseCaseCatalog (PGSQL) matching roles against configured\_roles. Returns accessible and locked sets. Free use cases always accessible. Results cached in Redis (SETEX catalog:{userId} 600).



### Session Creation

POST /api/session creates server-side session in Redis: { tokenRef, accessibleIds[], ttl }. Flushed on logout or 30-min idle timeout.



### Dynamic UI Rendering

Accessible tiles: interactive elements. Locked tiles: greyed-out with guidance popup (description, unlock steps, contact card, pre-filled email). Clicking accessible tile validates session via Redis before launching workspace.



## 9 Interface Design



### 9.1 User Interface

React SPA hosted on Azure Static Web Apps.



**Key characteristics:**

- \(\bullet\) SSO login via MSAL.js with Azure AD; silent token acquisition

- \(\bullet\) Role-aware landing page with dynamic tile rendering

- \(\bullet\) Admin view: accessible tiles + consumption cost dashboard link

- \(\bullet\) User view: accessible tiles; locked tiles with guidance popups

- \(\bullet\) Responsive,minimal click count

- \(\bullet\) Dynamic UI generation from access token claims (minimal hardcoding)



### 9.2 Component Interface



**API Gateway (Azure API Management):**

- \(\bullet\) Deployed in VNet; inbound policies: validate-jwt, rate-limit-by-key, cors, set-header

- \(\bullet\) Path-based versioning (/v1/, /v2/); per-BU subscription keys for chargeback

- \(\bullet\) Throttling: 100 req/min per user, 1000 req/min per BU

- \(\bullet\) Application Insights integration for request tracing



**API Endpoints:**



**Authentication:**

- \(\bullet\) GET /api/v1/auth/guide -- Public integration guide (tenant, client IDs, flows)

- \(\bullet\) POST /api/v1/auth/login -- Validate Bearer token; return user context (delegated + app-only)

- \(\bullet\) GET /api/v1/auth/me -- Authenticated user profile from JWT



**LLM:**
