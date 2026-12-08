## 1. Recommended Tech Stack & Project Structure

### Backend (Python)

* **Web Framework:** **FastAPI** (high performance, automatic Swagger API docs for frontend testing, built-in Pydantic validation).
* **Database & ORM:** **PostgreSQL** (or SQLite for local prototyping) with **SQLAlchemy** and **Alembic** for schema migrations.
* **Authentication:** JWT (JSON Web Tokens) via `PyJWT` / `passlib` (or Firebase Auth if you want quick mobile integration).
* **Financial Math & Data:** `NumPy`, `Pandas`, `SciPy` (for IRR/SIP/inflation math and volatility calculations).
* **Market Data Ingestion:** `requests` / `httpx` connecting to **MFapi.in** (for Indian Mutual Fund AMFI NAVs, as noted in your Level 2 DFD) and `yfinance` (for benchmark equity/debt indices).


* **AI / RL Engine:** `Stable-Baselines3` (for **PPO**), `Gymnasium` (custom portfolio environment), `PyTorch`.

### Frontend (Flutter)

* **State Management:** **Riverpod** or **Bloc** (cleanly separates API calls from UI state).
* **Networking:** **Dio** (with interceptors for attaching JWT auth tokens and handling errors).
* **Data Visualization:** **fl_chart** (for asset allocation pie/donut charts, SIP growth projection curves, and 60/40 benchmark comparisons).
* **Local Storage:** `flutter_secure_storage` (for tokens) and `shared_preferences`.

### Monorepo / Folder Layout

```text
financial-goal-planner/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI route handlers (auth, goals, risk, recommend)
│   │   ├── core/           # Config, security, JWT, DB connection
│   │   ├── models/         # SQLAlchemy DB tables (User, Goal, RiskProfile, Portfolio)
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # Business logic (FinancialCalc, Feasibility, RiskEngine)
│   │   └── ml_engine/      # Gymnasium env, PPO training script, inference wrapper
│   ├── tests/
│   └── requirements.txt
└── mobile_app/             # Flutter project
    ├── lib/
    │   ├── core/           # Theme, API client (Dio), constants
    │   ├── features/       # auth, dashboard, goal_creation, risk_quiz, allocation
    │   └── shared/         # Reusable chart widgets, cards
    └── pubspec.yaml

```

---

## 2. Database Schema Design (Data Store D1)

Before writing endpoints, establish the core tables corresponding to **D1 (Users, portfolios)** in your DFDs:

* **`users`**: `id`, `name`, `email`, `password_hash`, `monthly_income`, `monthly_expenses`, `existing_savings`, `created_at`.
* **`risk_profiles`**: `id`, `user_id`, `tolerance_score` (from quiz), `capacity_score` (from income/savings/horizon), `risk_class` (*Conservative, Moderate, Balanced, Growth, Aggressive*), `updated_at`.
* **`goals`**: `id`, `user_id`, `goal_type` (*Retirement, Education, Vehicle, Custom*), `target_amount_today`, `inflation_rate`, `future_target_amount`, `target_date`, `horizon_months`, `required_monthly_sip`, `is_feasible` (boolean), `feasibility_score`, `current_saved_amount`.
* **`allocations`**: `id`, `goal_id`, `equity_pct`, `debt_pct`, `mutual_fund_pct`, `expected_return`, `benchmark_60_40_comparison`, `generated_at`.

---

## 3. Module-by-Module Implementation Plan (Aligned to Team Roles)

Your Phase 1 report divides ownership clearly across the four team members. Work can proceed in parallel once API contracts (JSON request/response formats) are agreed upon:

### A. Financial Calculation & Feasibility Module (Aswin P)

* **Backend Service (`services/financial_calc.py`):**
1. **Inflation Adjustment (Process 2.1):** Compute $FV = PV \times (1 + i)^n$.


2. **Market Data Processor (Process 2.2):** Fetch historical NAVs from `MFapi.in`, compute annualized rolling returns and standard deviation ($\sigma$).


3. **SIP Calculator (Process 2.3):** Calculate required monthly SIP using the future value of an annuity formula:

$$\text{SIP} = \frac{FV - P_{existing}(1+r)^n}{\frac{(1+r)^n - 1}{r} \times (1+r)}$$



*(where $r$ is expected monthly return and $n$ is months remaining)*.
4. **Safety & Feasibility Check (Process 2.5):** Compare `required_monthly_sip` against `available_monthly_surplus` (`income - expenses - existing_EMIs`). Return a status (*Feasible*, *Stretch*, *Unfeasible*) plus actionable fallback suggestions (e.g., *"Extend horizon by 14 months"* or *"Reduce target by 12%"*).





### B. Risk Profiling Module (Haleema S)

* **Backend Service (`services/risk_engine.py`):**
1. **Risk Tolerance (Process 1.2):** Score a 7–10 question psychometric questionnaire (attitude toward market drawdowns, investment experience).


2. **Risk Capacity (Process 1.3):** Rule-based scoring using objective metrics: savings-to-income ratio, emergency fund coverage, and goal horizon.


3. **Risk Classification (Process 1.4):** Combine Tolerance and Capacity (using a weighted matrix or conservative `min(tolerance, capacity)` cap so a high-tolerance user with low financial capacity isn't over-exposed) to assign one of 5 risk profiles.





### C. AI Recommendation & Dynamic Allocation Engine (Amarthya Regimon Joseph)

* **Offline Training (`ml_engine/train_ppo.py`):**
1. **Custom Gymnasium Environment:** State space = `[normalized_returns, rolling_volatility, current_weights, remaining_horizon_ratio, risk_profile_encoding]`. Action space = continuous weights across `[Equity, Mutual Funds, Debt]` normalized via Softmax.
2. **Regret & Future-Looking Reward (Process 3.2):** During training only, compute the forward-looking window Sharpe ratio of an Oracle optimal allocation vs. the agent's chosen allocation, penalizing negative Sharpe regret plus a transaction-cost scheduler (as detailed in your base paper).


3. **Synthetic Data Augmentation:** Apply Circular Block Bootstrapping on historical Indian index/AMFI NAV series to generate diverse market regimes.


4. Save the trained policy weights (`.zip` model file).


* **Online Inference & Horizon Glide-Path (`services/recommender.py`):**
1. Load the trained PPO model for fast inference (`model.predict(obs)`).
2. **Dynamic Allocation / Rebalancing (Process 3.5):** Apply a horizon-aware glide-path constraint—as `remaining_months` drops below 24–36 months, progressively cap maximum equity exposure and shift weight toward Debt/Liquid instruments to protect capital near the goal deadline.


3. **Benchmark Comparison (Process 3.4):** Compute simulated performance against a static `60/40` portfolio for display on the app.





### D. Mobile Application & Dashboard (Athira Raj)

* **Flutter App Screens (`lib/features/`):**
1. **Onboarding & Auth:** Login/Register + initial financial profile setup (monthly income, expenses, current savings).


2. **Interactive Risk Quiz:** Step-by-step questionnaire screen with progress bar displaying the resulting Risk Class badge.


3. **Goal Creation Wizard:** Input goal category, current cost, target year, and expected inflation; displays real-time Feasibility badge (*Feasible / Needs Adjustment*).


4. **Main Dashboard & Visualization:**
* Summary cards: Inflation-adjusted target, Required Monthly SIP, Progress bar.


* **Donut Chart:** Recommended Equity / Mutual Fund / Debt split.


* **Line Chart:** Projected wealth growth curve vs. 60/40 benchmark.


* **Rebalancing Alert Banner:** Notifies the user when remaining time horizon triggers a shift toward safer assets.







---

## 4. Phased Implementation Roadmap (12-Week Execution Schedule)

| Phase / Weeks | Milestone | Key Deliverables |
| --- | --- | --- |
| **Phase 1: Weeks 1–2** | **Setup & API Contracts** | Initialize Git repo, FastAPI skeleton, PostgreSQL DB models, Swagger API spec, and Flutter base navigation/theme. |
| **Phase 2: Weeks 3–5** | **Core Math & Risk Backend** | Implement inflation/SIP math, MFapi NAV fetcher, Feasibility calculator, Risk profiling endpoints, and unit tests (`pytest`). |
| **Phase 3: Weeks 4–7** | **PPO Model Training** | Build Gymnasium portfolio env, implement circular block bootstrap + regret reward, train PPO agent, and export model weights. |
| **Phase 4: Weeks 5–8** | **Flutter UI & Integration** | Build Auth, Risk Quiz, Goal Wizard, and Dashboard screens; connect Flutter (`Dio`) to FastAPI endpoints. |
| **Phase 5: Weeks 9–10** | **AI Integration & Glide-Path** | Wire PPO inference + horizon-based dynamic rebalancing into `/api/recommend` and render allocation/benchmark charts in Flutter. |
| **Phase 6: Weeks 11–12** | **Testing & Deployment** | End-to-end integration testing, backtest evaluation (Sharpe, Max Drawdown vs. 60/40), deploy backend (Render/Railway/AWS), and build Android APK. |

---

## 5. Immediate Next Steps to Kick Off This Week

1. **Lock the JSON API Contract:** Write a shared `api_contract.md` defining exact JSON payloads for `/auth/register`, `/risk/evaluate`, `/goals/calculate-feasibility`, and `/goals/{id}/recommend` so Flutter and Python teams never block each other.
2. **Build a Mock Backend First:** Have the Python team return dummy JSON responses for those 4 endpoints on Day 2 so the Flutter UI can be built and tested against live HTTP calls immediately while the math and PPO model are being developed.